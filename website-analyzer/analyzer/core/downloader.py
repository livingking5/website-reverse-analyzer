"""
资源下载器
负责下载网站的静态资源：HTML、CSS、JS、图片、字体等
"""

import asyncio
import hashlib
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse, urljoin, urlunparse
import requests
from bs4 import BeautifulSoup


class ResourceInfo:
    """资源信息数据结构"""
    def __init__(self, url: str, resource_type: str, content: Optional[bytes] = None, local_path: Optional[str] = None):
        self.url = url
        self.resource_type = resource_type
        self.content = content
        self.local_path = local_path
        self.hash = self._calculate_hash()
        self.filename = self._generate_filename()

    def _calculate_hash(self) -> str:
        """计算内容哈希"""
        if self.content:
            return hashlib.md5(self.content).hexdigest()[:8]
        return hashlib.md5(self.url.encode()).hexdigest()[:8]

    def _generate_filename(self) -> str:
        """生成文件名"""
        parsed = urlparse(self.url)
        path = parsed.path

        # 提取文件名和扩展名
        filename = os.path.basename(path) or 'index'
        ext = os.path.splitext(filename)[1]

        # 如果没有扩展名，根据类型添加
        if not ext and self.resource_type:
            type_to_ext = {
                'document': '.html',
                'stylesheet': '.css',
                'script': '.js',
                'image': '.png',  # 默认图片扩展名
                'font': '.woff'
            }
            ext = type_to_ext.get(self.resource_type, '')

        # 清理文件名
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        if len(filename) > 100:
            filename = filename[:100]

        return f"{self.hash}_{filename}{ext}"

    def to_dict(self):
        return {
            'url': self.url,
            'resource_type': self.resource_type,
            'hash': self.hash,
            'filename': self.filename,
            'size': len(self.content) if self.content else 0,
            'local_path': self.local_path
        }


class ResourceDownloader:
    """
    资源下载器
    从网络请求中提取资源URL并下载到本地
    """

    # 静态资源类型
    RESOURCE_TYPES = {
        'document': ['html', 'htm'],
        'stylesheet': ['css'],
        'script': ['js', 'jsx', 'ts', 'tsx'],
        'image': ['png', 'jpg', 'jpeg', 'gif', 'svg', 'webp', 'ico'],
        'font': ['woff', 'woff2', 'ttf', 'otf', 'eot'],
        'media': ['mp4', 'mp3', 'avi', 'mov'],
        'other': []
    }

    # 需要下载的资源类型
    DOWNLOAD_TYPES = ['document', 'stylesheet', 'script', 'image', 'font']
    USER_AGENT = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    def __init__(self, base_url: str, output_dir: str, verbose: bool = False, allow_external_resources: bool = False):
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.output_dir = Path(output_dir)
        self.verbose = verbose
        self.allow_external_resources = allow_external_resources
        self.downloaded_urls: Set[str] = set()
        self.resource_list: List[ResourceInfo] = []
        self.url_to_local: Dict[str, str] = {}

        # 创建目录结构
        self._create_directories()

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"  [Downloader] {message}")

    def _create_directories(self):
        """创建目录结构"""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        self.subdirs = {
            'document': self.output_dir / 'html',
            'stylesheet': self.output_dir / 'css',
            'script': self.output_dir / 'js',
            'image': self.output_dir / 'images',
            'font': self.output_dir / 'fonts',
            'other': self.output_dir / 'other'
        }

        for subdir in self.subdirs.values():
            subdir.mkdir(exist_ok=True)

        self._log(f"目录结构创建完成: {self.output_dir}")

    def _classify_resource(self, url: str) -> str:
        """
        分类资源类型

        Args:
            url: 资源URL

        Returns:
            资源类型字符串
        """
        parsed = urlparse(url)
        path = parsed.path.lower()

        # 获取文件扩展名
        ext = os.path.splitext(path)[1][1:]  # 去掉点号

        # 分类
        for resource_type, extensions in self.RESOURCE_TYPES.items():
            if ext in extensions:
                return resource_type

        # 根据路径判断
        if '/css/' in path or 'stylesheet' in url:
            return 'stylesheet'
        elif '/js/' in path or 'script' in url:
            return 'script'
        elif '/img/' in path or 'image' in url:
            return 'image'

        return 'other'

    def _to_absolute_url(self, url: str, base_url: Optional[str] = None) -> str:
        """
        转换相对URL为绝对URL

        Args:
            url: 可能为相对或绝对的URL
            base_url: 基础URL

        Returns:
            绝对URL
        """
        if base_url is None:
            base_url = self.base_url

        url = str(url)

        # 已经是绝对URL
        if url.startswith(('http://', 'https://')):
            return url

        # 处理相对路径
        return urljoin(base_url, url)

    def _is_same_domain(self, url: str) -> bool:
        """
        检查URL是否属于同一域名

        Args:
            url: 检查的URL

        Returns:
            是否同域
        """
        parsed = urlparse(url)
        return parsed.netloc == self.base_domain or parsed.netloc == ''

    def _filter_resource_url(self, url: str) -> bool:
        """
        过滤资源URL

        Args:
            url: 资源URL

        Returns:
            是否应该下载
        """
        # 必须是HTTP/HTTPS
        if not url.startswith(('http://', 'https://')):
            return False

        # 必须同域
        if not self.allow_external_resources and not self._is_same_domain(url):
            return False

        # 跳过数据URI
        if url.startswith('data:'):
            return False

        # 跳过特殊协议
        if url.startswith(('javascript:', 'mailto:', 'tel:')):
            return False

        return True

    def _get_resource_type_from_response(self, response: requests.Response) -> str:
        """
        从响应头获取资源类型

        Args:
            response: 响应对象

        Returns:
            资源类型
        """
        content_type = response.headers.get('content-type', '').lower()

        if 'text/html' in content_type:
            return 'document'
        elif 'text/css' in content_type:
            return 'stylesheet'
        elif 'javascript' in content_type or 'application/javascript' in content_type:
            return 'script'
        elif 'image/' in content_type:
            return 'image'
        elif 'font/' in content_type or 'application/font' in content_type:
            return 'font'
        else:
            return 'other'

    def extract_resources_from_network(self, network_data: Dict) -> List[ResourceInfo]:
        """
        从网络数据中提取资源URL

        Args:
            network_data: 网络请求和响应数据

        Returns:
            资源信息列表
        """
        self._log("从网络数据中提取资源...")

        resources = []

        # 处理响应数据
        for response_data in network_data.get('responses', []):
            url = response_data.get('url', '')
            if not self._filter_resource_url(url):
                continue

            # 分类资源类型
            resource_type = self._classify_resource(url)

            # 只处理我们关心的类型
            if resource_type not in self.DOWNLOAD_TYPES:
                continue

            # 避免重复
            if url not in self.downloaded_urls:
                self.downloaded_urls.add(url)
                resource = ResourceInfo(url, resource_type)
                resources.append(resource)
                self._log(f"发现资源: {resource_type} - {url}")

        self._log(f"共发现 {len(resources)} 个资源")
        return resources

    def extract_resources_from_html(self, html_content: str) -> List[ResourceInfo]:
        """
        从 HTML 内容中提取资源URL

        Args:
            html_content: HTML 字符串

        Returns:
            资源信息列表
        """
        self._log("从 HTML 中提取资源...")

        resources = []
        soup = BeautifulSoup(html_content, 'html.parser')

        # CSS 文件
        for link in soup.find_all('link', rel='stylesheet'):
            href_value = link.get('href')
            if href_value:
                url = self._to_absolute_url(str(href_value))
                if self._filter_resource_url(url):
                    resource_type = 'stylesheet'
                    if url not in self.downloaded_urls:
                        self.downloaded_urls.add(url)
                        resource = ResourceInfo(url, resource_type)
                        resources.append(resource)

        # JavaScript 文件
        for script in soup.find_all('script', src=True):
            src_value = script.get('src')
            url = self._to_absolute_url(str(src_value))
            if self._filter_resource_url(url):
                resource_type = 'script'
                if url not in self.downloaded_urls:
                    self.downloaded_urls.add(url)
                    resource = ResourceInfo(url, resource_type)
                    resources.append(resource)

        # 图片
        for img in soup.find_all('img', src=True):
            src_value = img.get('src')
            url = self._to_absolute_url(str(src_value))
            if self._filter_resource_url(url):
                resource_type = 'image'
                if url not in self.downloaded_urls:
                    self.downloaded_urls.add(url)
                    resource = ResourceInfo(url, resource_type)
                    resources.append(resource)

        # 其他资源 (video, audio, source)
        for tag in soup.find_all(['video', 'audio', 'source', 'embed', 'object']):
            src_value = tag.get('src') or tag.get('data')
            if src_value:
                url = self._to_absolute_url(str(src_value))
                if self._filter_resource_url(url):
                    resource_type = self._classify_resource(url)
                    if url not in self.downloaded_urls:
                        self.downloaded_urls.add(url)
                        resource = ResourceInfo(url, resource_type)
                        resources.append(resource)

        self._log(f"从 HTML 中发现 {len(resources)} 个资源")
        return resources

    async def download_resource(self, resource: ResourceInfo, max_retries: int = 3) -> bool:
        """
        下载单个资源

        Args:
            resource: 资源信息
            max_retries: 最大重试次数

        Returns:
            是否下载成功
        """
        for attempt in range(max_retries):
            try:
                self._log(f"下载 {resource.resource_type}: {resource.url} (尝试 {attempt + 1}/{max_retries})")

                response = requests.get(
                    resource.url,
                    timeout=30,
                    headers={'User-Agent': ResourceDownloader.USER_AGENT}
                )
                response.raise_for_status()

                # 确定资源类型
                detected_type = self._get_resource_type_from_response(response)
                if detected_type != 'other':
                    resource.resource_type = detected_type

                resource.content = response.content

                # 保存文件
                save_path = self.subdirs[resource.resource_type] / resource.filename
                with open(save_path, 'wb') as f:
                    f.write(resource.content)

                resource.local_path = str(save_path.relative_to(self.output_dir))
                self.url_to_local[resource.url] = resource.local_path
                self.resource_list.append(resource)
                self._log(f"保存成功: {save_path}")
                return True

            except Exception as e:
                self._log(f"下载失败 (尝试 {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)  # 等待后重试

        self._log(f"下载失败，已达到最大重试次数: {resource.url}")
        return False

    async def download_all(self, resources: List[ResourceInfo], max_concurrent: int = 5, max_depth: int = 2) -> Dict[str, int]:
        """
        批量下载资源

        Args:
            resources: 资源信息列表
            max_concurrent: 最大并发数

        Returns:
            下载结果统计
        """
        self._log(f"开始批量下载 {len(resources)} 个资源...")

        semaphore = asyncio.Semaphore(max_concurrent)
        queue: List[Tuple[ResourceInfo, int]] = [(r, 0) for r in resources]
        success_count = 0
        failed_count = 0

        async def download_with_semaphore(resource: ResourceInfo) -> bool:
            async with semaphore:
                return await self.download_resource(resource)

        while queue:
            batch = queue[:max_concurrent]
            queue = queue[max_concurrent:]
            resources_batch = [item[0] for item in batch]
            depths_batch = [item[1] for item in batch]

            results = await asyncio.gather(*[
                download_with_semaphore(r) for r in resources_batch
            ])

            for resource, depth, ok in zip(resources_batch, depths_batch, results):
                if ok:
                    success_count += 1
                    if resource.resource_type == 'stylesheet' and resource.content and depth < max_depth:
                        css_text = resource.content.decode('utf-8', errors='ignore')
                        nested_resources = self.extract_resources_from_css(css_text, resource.url)
                        for nested in nested_resources:
                            if nested.url not in self.downloaded_urls:
                                self.downloaded_urls.add(nested.url)
                                queue.append((nested, depth + 1))
                else:
                    failed_count += 1

        self._log(f"下载完成: 成功 {success_count}, 失败 {failed_count}")
        return {
            'success': success_count,
            'failed': failed_count,
            'total': success_count + failed_count
        }

    def extract_resources_from_css(self, css_content: str, base_url: str) -> List[ResourceInfo]:
        resources: List[ResourceInfo] = []

        url_patterns = [
            r'url\(\s*([^)]+)\s*\)',
            r'@import\s+["\']([^"\']+)["\']',
            r'@import\s+url\(\s*([^)]+)\s*\)'
        ]

        matches = []
        for pattern in url_patterns:
            matches.extend(re.findall(pattern, css_content, flags=re.IGNORECASE))

        for raw in matches:
            cleaned = raw.strip().strip('"').strip("'")
            if not cleaned or cleaned.startswith('data:'):
                continue
            absolute_url = self._to_absolute_url(cleaned, base_url=base_url)
            if not self._filter_resource_url(absolute_url):
                continue
            resource_type = self._classify_resource(absolute_url)
            if resource_type not in self.DOWNLOAD_TYPES and resource_type != 'media':
                continue
            resources.append(ResourceInfo(absolute_url, resource_type))

        return resources

    def generate_manifest(self, filepath: Optional[str] = None) -> Dict:
        """
        生成资源清单

        Args:
            filepath: 保存路径（可选）

        Returns:
            清单数据
        """
        manifest = {
            'base_url': self.base_url,
            'total_resources': len(self.resource_list),
            'resources': [r.to_dict() for r in self.resource_list],
            'statistics': {
                'by_type': {},
                'total_size': 0
            }
        }

        # 统计各类型数量和大小
        for r in self.resource_list:
            rtype = r.resource_type
            size = len(r.content) if r.content else 0
            if rtype not in manifest['statistics']['by_type']:
                manifest['statistics']['by_type'][rtype] = {'count': 0, 'size': 0}

            manifest['statistics']['by_type'][rtype]['count'] += 1
            manifest['statistics']['by_type'][rtype]['size'] += size
            manifest['statistics']['total_size'] += size

        # 保存到文件
        if filepath is None:
            filepath = str(self.output_dir / 'manifest.json')

        with open(filepath, 'w', encoding='utf-8') as f:
            import json
            json.dump(manifest, f, ensure_ascii=False, indent=2)

        self._log(f"资源清单已保存: {filepath}")
        return manifest

    def _map_url_to_local(self, resource_url: str, base_url: str, from_path: Path) -> Optional[str]:
        absolute_url = self._to_absolute_url(resource_url, base_url=base_url)
        local_path = self.url_to_local.get(absolute_url)
        if not local_path:
            return None
        target_path = self.output_dir / local_path
        relative_path = os.path.relpath(target_path, from_path)
        return relative_path.replace(os.sep, '/')

    def _rewrite_css_fragment(self, css_text: str, base_url: str, from_path: Path) -> str:
        def replace_url(match: re.Match) -> str:
            raw = match.group(1).strip().strip('"').strip("'")
            if not raw or raw.startswith('data:'):
                return match.group(0)
            mapped = self._map_url_to_local(raw, base_url, from_path)
            if not mapped:
                return match.group(0)
            return f"url('{mapped}')"

        def replace_import(match: re.Match) -> str:
            raw = match.group(1).strip().strip('"').strip("'")
            if not raw or raw.startswith('data:'):
                return match.group(0)
            mapped = self._map_url_to_local(raw, base_url, from_path)
            if not mapped:
                return match.group(0)
            return f"@import \"{mapped}\""

        updated = re.sub(r'url\(\s*([^)]+)\s*\)', replace_url, css_text, flags=re.IGNORECASE)
        updated = re.sub(r'@import\s+(?:url\()?["\']?([^"\')]+)["\']?\)?', replace_import, updated, flags=re.IGNORECASE)
        return updated

    def rewrite_css_files(self) -> None:
        for resource in self.resource_list:
            if resource.resource_type != 'stylesheet' or not resource.local_path:
                continue
            css_path = self.output_dir / resource.local_path
            if not css_path.exists():
                continue
            css_text = css_path.read_text(encoding='utf-8', errors='ignore')
            updated = self._rewrite_css_fragment(css_text, resource.url, css_path.parent)
            if updated != css_text:
                css_path.write_text(updated, encoding='utf-8')

    def rewrite_html(self, html_content: str, output_filename: str = 'index.offline.html') -> str:
        soup = BeautifulSoup(html_content, 'html.parser')

        def replace_attr(tag, attr: str):
            value = tag.get(attr)
            if not value:
                return
            if attr == 'srcset':
                entries = []
                for part in str(value).split(','):
                    piece = part.strip()
                    if not piece:
                        continue
                    tokens = piece.split()
                    url_token = tokens[0]
                    mapped = self._map_url_to_local(url_token, self.base_url, self.output_dir)
                    if mapped:
                        tokens[0] = mapped
                    entries.append(' '.join(tokens))
                if entries:
                    tag[attr] = ', '.join(entries)
                return

            mapped = self._map_url_to_local(str(value), self.base_url, self.output_dir)
            if mapped:
                tag[attr] = mapped

        for tag in soup.find_all(['link', 'script', 'img', 'source', 'video', 'audio', 'iframe']):
            for attr in ['href', 'src', 'data', 'poster', 'srcset']:
                if tag.has_attr(attr):
                    replace_attr(tag, attr)

        for tag in soup.find_all(style=True):
            style_text = str(tag.get('style'))
            updated = self._rewrite_css_fragment(style_text, self.base_url, self.output_dir)
            if updated != style_text:
                tag['style'] = updated

        for style_tag in soup.find_all('style'):
            if style_tag.string:
                updated = self._rewrite_css_fragment(style_tag.string, self.base_url, self.output_dir)
                style_tag.clear()
                style_tag.append(updated)

        output_path = self.output_dir / output_filename
        output_path.write_text(str(soup), encoding='utf-8')
        return str(output_path)


# 辅助函数
def convert_paths_to_absolute(html_content: str, base_url: str) -> str:
    """
    转换HTML中的相对路径为绝对路径

    Args:
        html_content: HTML 内容
        base_url: 基础 URL

    Returns:
        转换后的 HTML 内容
    """
    soup = BeautifulSoup(html_content, 'html.parser')

    # 处理 link 标签
    for link in soup.find_all('link', href=True):
        href = str(link['href'])
        if not href.startswith(('http://', 'https://', 'data:')):
            link['href'] = urljoin(base_url, href)

    # 处理 script 标签
    for script in soup.find_all('script', src=True):
        src = str(script['src'])
        if not src.startswith(('http://', 'https://', 'data:')):
            script['src'] = urljoin(base_url, src)

    # 处理 img 标签
    for img in soup.find_all('img', src=True):
        src = str(img['src'])
        if not src.startswith(('http://', 'https://', 'data:')):
            img['src'] = urljoin(base_url, src)

    return str(soup)


if __name__ == "__main__":
    # 测试代码
    import json

    async def test():
        # 模拟网络数据
        network_data = {
            'responses': [
                {'url': 'https://example.com/style.css', 'status': 200},
                {'url': 'https://example.com/script.js', 'status': 200},
                {'url': 'https://example.com/logo.png', 'status': 200},
            ]
        }

        downloader = ResourceDownloader('https://example.com', './test_output', verbose=True)
        resources = downloader.extract_resources_from_network(network_data)
        result = await downloader.download_all(resources)
        print(json.dumps(result, indent=2))

    asyncio.run(test())
