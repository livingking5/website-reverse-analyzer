"""
核心分析引擎
整合所有模块，提供统一的分析接口
"""

import asyncio
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .browser import BrowserManager
from .downloader import ResourceDownloader
from ..extractors.tech_stack import TechStackExtractor
from ..extractors.api_extractor import APIExtractor
from ..reporters.markdown import MarkdownReporter
from ..reporters.json import JSONReporter
from ..utils import html_to_markdown


class WebsiteAnalyzer:
    """
    网站分析器
    整合浏览器控制、资源下载、技术栈识别、API提取和报告生成
    """

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.browser_manager: Optional[BrowserManager] = None
        self.tech_stack_extractor = TechStackExtractor(verbose=verbose)
        self.api_extractor = APIExtractor(verbose=verbose)
        self.markdown_reporter: Optional[MarkdownReporter] = None
        self.json_reporter: Optional[JSONReporter] = None

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"[Analyzer] {message}")

    async def analyze(
        self,
        url: str,
        output_dir: str = './output',
        wait_spa: bool = False,
        delay: int = 2,
        timeout: int = 30000,
        download_only: bool = False,
        analyze_only: bool = False,
        allow_external_resources: bool = False,
        mirror: bool = False,
        mirror_depth: int = 2,
        export_md: bool = False
    ) -> Dict:
        """
        分析网站

        Args:
            url: 目标 URL
            output_dir: 输出目录
            wait_spa: 是否等待 SPA 渲染
            delay: 页面加载后等待时间
            timeout: 超时时间
            download_only: 仅下载资源
            analyze_only: 仅生成报告

        Returns:
            分析结果
        """
        self._log(f"开始分析: {url}")

        # 初始化输出目录
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 初始化报告生成器
        self.markdown_reporter = MarkdownReporter(str(output_path), verbose=self.verbose)
        self.json_reporter = JSONReporter(str(output_path), verbose=self.verbose)

        # 结果数据
        results: Dict[str, object] = {
            'target_url': url,
            'start_time': datetime.now().isoformat(),
            'status': 'success'
        }

        # 如果是仅分析模式，需要已有资源
        if analyze_only:
            self._log("仅分析模式，需要已有资源文件")
            return self._analyze_existing_resources(url, output_dir, export_md)

        # 完整分析模式
        try:
            async with BrowserManager(headless=True, verbose=self.verbose) as browser:
                # 导航到页面
                await browser.navigate(url, timeout=timeout)

                # 等待 SPA 渲染
                if wait_spa:
                    await browser.wait_for_spa(timeout=timeout)

                # 等待页面稳定
                await browser.wait(delay)

                # 滚动页面触发懒加载
                await browser.scroll(delay=0.5)

                # 获取页面内容
                html_content = await browser.get_page_content()
                page_title = await browser.get_page_title()

                # 保存 HTML
                html_path = output_path / 'index.html'
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)

                self._log(f"HTML 已保存: {html_path}")

                page_markdown_path = None
                if export_md:
                    markdown_content = html_to_markdown(html_content, title=page_title)
                    page_markdown_path = output_path / 'page.md'
                    with open(page_markdown_path, 'w', encoding='utf-8') as f:
                        f.write(markdown_content)

                # 获取网络数据
                network_data = browser.export_network_data()
                network_path = output_path / 'network_data.json'
                browser.save_network_data(str(network_path))

                # 提取 JavaScript 文件列表
                js_files = await self._extract_js_files(
                    url=url,
                    html_content=html_content,
                    network_data=network_data,
                    allow_external_resources=allow_external_resources
                )

                # 如果是仅下载模式，保存网络数据后返回
                if download_only:
                    results.update({
                        'html_saved': str(html_path),
                        'page_markdown': str(page_markdown_path) if page_markdown_path else None,
                        'network_data_saved': str(network_path),
                        'status': 'completed'
                    })
                    return results

                # 下载资源
                downloader = ResourceDownloader(
                    url,
                    str(output_path),
                    verbose=self.verbose,
                    allow_external_resources=allow_external_resources
                )
                resources_from_network = downloader.extract_resources_from_network(network_data)
                resources_from_html = downloader.extract_resources_from_html(html_content)

                # 合并资源列表
                all_resources = resources_from_network + resources_from_html

                # 下载资源
                download_result = await downloader.download_all(all_resources, max_depth=mirror_depth)
                manifest = downloader.generate_manifest()

                self._log(f"资源下载完成: {download_result}")

                offline_html_path = None
                if mirror:
                    downloader.rewrite_css_files()
                    offline_html_path = downloader.rewrite_html(html_content)

                # 技术栈识别
                tech_stack_result = self.tech_stack_extractor.extract(
                    html_content=html_content,
                    js_contents=js_files,
                    network_data=network_data
                )
                tech_stack_dict = tech_stack_result.to_dict()

                # API 端点提取
                api_result = self.api_extractor.extract(
                    network_data=network_data,
                    js_contents=js_files
                )

                if self.markdown_reporter is None or self.json_reporter is None:
                    raise RuntimeError("报告生成器未初始化")
                markdown_reporter: MarkdownReporter = self.markdown_reporter
                json_reporter: JSONReporter = self.json_reporter

                markdown_path = markdown_reporter.generate_report(
                    target_url=url,
                    tech_stack=tech_stack_dict,
                    api_endpoints=api_result.get('endpoints', []),
                    resources=manifest,
                    network_data=network_data
                )

                json_path = json_reporter.generate_report(
                    target_url=url,
                    tech_stack=tech_stack_dict,
                    api_endpoints=api_result.get('endpoints', []),
                    resources=manifest,
                    network_data=network_data
                )

                # 导出详细数据
                api_list_path = self.json_reporter.export_api_list(
                    api_result.get('endpoints', [])
                )
                network_export_path = self.json_reporter.export_network_data(network_data)

                # 完成
                results.update({
                    'end_time': datetime.now().isoformat(),
                    'status': 'success',
                    'page_title': page_title,
                    'html_file': str(html_path),
                    'report_markdown': markdown_path,
                    'report_json': json_path,
                    'api_list': api_list_path,
                    'network_data': network_export_path,
                    'manifest': str(output_path / 'manifest.json'),
                    'offline_html': offline_html_path,
                    'page_markdown': str(page_markdown_path) if page_markdown_path else None,
                    'tech_stack': tech_stack_dict,
                    'api_summary': api_result.get('analysis', {}),
                    'download_result': download_result,
                    'resource_count': len(all_resources),
                    'downloaded_count': download_result.get('success', 0)
                })

                self._log(f"分析完成: {url}")
                return results

        except Exception as e:
            self._log(f"分析失败: {str(e)}")
            results.update({
                'status': 'error',
                'error': str(e),
                'end_time': datetime.now().isoformat()
            })
            return results

    async def _extract_js_files(
        self,
        url: str,
        html_content: str,
        network_data: Dict,
        allow_external_resources: bool
    ) -> List[str]:
        """
        从网络数据中提取 JavaScript 文件

        Args:
            network_data: 网络数据

        Returns:
            JavaScript 文件内容列表
        """
        self._log("提取 JavaScript 文件...")
        js_urls = set()

        base_domain = urlparse(url).netloc

        for response in network_data.get('responses', []):
            response_url = response.get('url', '')
            content_type = response.get('headers', {}).get('content-type', '').lower()
            if not response_url:
                continue
            if response_url.endswith(('.js', '.jsx', '.ts', '.tsx')) or 'javascript' in content_type:
                js_urls.add(response_url)

        soup = BeautifulSoup(html_content, 'html.parser')
        for script in soup.find_all('script', src=True):
            src_value = script.get('src')
            if not src_value:
                continue
            src = str(src_value)
            full_url = src if src.startswith(('http://', 'https://')) else urljoin(url, src)
            js_urls.add(full_url)

        def is_allowed(js_url: str) -> bool:
            if not js_url.startswith(('http://', 'https://')):
                return False
            if allow_external_resources:
                return True
            return urlparse(js_url).netloc in ['', base_domain]

        filtered_urls = [js_url for js_url in js_urls if is_allowed(js_url)]

        async def fetch_js(js_url: str, semaphore: asyncio.Semaphore) -> Optional[str]:
            async with semaphore:
                try:
                    response = await asyncio.to_thread(
                        requests.get,
                        js_url,
                        timeout=30,
                        headers={'User-Agent': ResourceDownloader.USER_AGENT}
                    )
                    response.raise_for_status()
                    return response.text
                except Exception:
                    return None

        if not filtered_urls:
            return []

        semaphore = asyncio.Semaphore(5)
        results = await asyncio.gather(*[
            fetch_js(js_url, semaphore) for js_url in filtered_urls
        ])

        return [content for content in results if content]

    def _analyze_existing_resources(self, url: str, output_dir: str, export_md: bool) -> Dict:
        """
        分析已有资源

        Args:
            url: 目标 URL
            output_dir: 输出目录

        Returns:
            分析结果
        """
        self._log("分析已有资源...")

        output_path = Path(output_dir)

        if self.markdown_reporter is None or self.json_reporter is None:
            self.markdown_reporter = MarkdownReporter(str(output_path), verbose=self.verbose)
            self.json_reporter = JSONReporter(str(output_path), verbose=self.verbose)

        # 读取 HTML
        html_path = output_path / 'index.html'
        if not html_path.exists():
            raise FileNotFoundError(f"HTML 文件不存在: {html_path}")

        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # 读取网络数据
        network_path = output_path / 'network_data.json'
        if not network_path.exists():
            network_data = {}
        else:
            with open(network_path, 'r', encoding='utf-8') as f:
                import json
                network_data = json.load(f)

        # 技术栈识别
        tech_stack_result = self.tech_stack_extractor.extract(html_content=html_content)
        tech_stack_dict = tech_stack_result.to_dict()

        # API 提取
        api_result = self.api_extractor.extract(network_data=network_data)

        # 生成报告
        markdown_reporter: MarkdownReporter = self.markdown_reporter
        json_reporter: JSONReporter = self.json_reporter
        page_markdown_path = None
        if export_md:
            markdown_content = html_to_markdown(html_content)
            page_markdown_path = output_path / 'page.md'
            with open(page_markdown_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)

        # 生成报告
        markdown_path = markdown_reporter.generate_report(
            target_url=url,
            tech_stack=tech_stack_dict,
            api_endpoints=api_result.get('endpoints', [])
        )

        json_path = json_reporter.generate_report(
            target_url=url,
            tech_stack=tech_stack_dict,
            api_endpoints=api_result.get('endpoints', [])
        )

        return {
            'status': 'success',
            'end_time': datetime.now().isoformat(),
            'report_markdown': markdown_path,
            'report_json': json_path,
            'page_markdown': str(page_markdown_path) if page_markdown_path else None,
            'tech_stack': tech_stack_dict,
            'api_summary': api_result.get('analysis', {})
        }

    async def quick_scan(self, url: str, timeout: int = 30000) -> Dict:
        """
        快速扫描网站基本信息

        Args:
            url: 目标 URL
            timeout: 超时时间

        Returns:
            扫描结果
        """
        self._log(f"快速扫描: {url}")

        try:
            async with BrowserManager(headless=True, verbose=self.verbose) as browser:
                await browser.navigate(url, timeout=timeout)

                # 获取基本信息
                title = await browser.get_page_title()
                content = await browser.get_page_content()
                network_data = browser.export_network_data()

                # 快速技术栈识别
                tech_stack = self.tech_stack_extractor.extract(html_content=content)

                # 快速 API 提取
                api_endpoints = self.api_extractor.extract(network_data=network_data)

                return {
                    'status': 'success',
                    'url': url,
                    'title': title,
                    'content_length': len(content),
                    'tech_stack': tech_stack.to_dict(),
                    'api_count': len(api_endpoints.get('endpoints', []))
                }

        except Exception as e:
            return {
                'status': 'error',
                'url': url,
                'error': str(e)
            }


# 便捷函数
async def analyze_website(
    url: str,
    output_dir: str = './output',
    wait_spa: bool = False,
    delay: int = 2,
    timeout: int = 30000,
    verbose: bool = False
) -> Dict:
    """
    便捷函数：分析网站

    Args:
        url: 目标 URL
        output_dir: 输出目录
        wait_spa: 是否等待 SPA 渲染
        delay: 页面加载后等待时间
        timeout: 超时时间
        verbose: 详细模式

    Returns:
        分析结果
    """
    analyzer = WebsiteAnalyzer(verbose=verbose)
    return await analyzer.analyze(
        url=url,
        output_dir=output_dir,
        wait_spa=wait_spa,
        delay=delay,
        timeout=timeout
    )


if __name__ == "__main__":
    # 测试代码
    async def test():
        result = await analyze_website(
            url='https://example.com',
            output_dir='./test_output',
            verbose=True
        )
        print("\n" + "=" * 60)
        print("分析结果:")
        print("=" * 60)
        print(result)

    asyncio.run(test())
