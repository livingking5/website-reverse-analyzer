"""
Markdown 报告生成器
生成可读的 Markdown 格式分析报告
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class MarkdownReporter:
    """Markdown 报告生成器"""

    def __init__(self, output_dir: str, verbose: bool = False):
        self.output_dir = Path(output_dir)
        self.verbose = verbose

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"  [MarkdownReporter] {message}")

    def _format_size(self, size_bytes: int) -> str:
        """
        格式化文件大小

        Args:
            size_bytes: 字节大小

        Returns:
            格式化后的大小字符串
        """
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"

    def generate_report(
        self,
        target_url: str,
        tech_stack: Optional[Dict] = None,
        api_endpoints: Optional[List[Dict]] = None,
        resources: Optional[Dict] = None,
        network_data: Optional[Dict] = None,
        title: str = None
    ) -> str:
        """
        生成 Markdown 报告

        Args:
            target_url: 目标 URL
            tech_stack: 技术栈信息
            api_endpoints: API 端点列表
            resources: 资源统计
            network_data: 网络数据
            title: 报告标题

        Returns:
            报告文件路径
        """
        self._log("生成 Markdown 报告...")

        if title is None:
            title = f"网站技术栈分析报告 - {target_url}"

        # 生成报告内容
        content = []
        content.append(f"# {title}\n")
        content.append(f"**生成时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        content.append(f"**目标URL:** {target_url}\n")

        # 基本信息
        content.append("## 📊 基本信息\n")
        content.append(f"- **分析时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        content.append(f"- **目标URL:** {target_url}")

        # 添加额外信息
        if network_data:
            requests_count = len(network_data.get('requests', []))
            responses_count = len(network_data.get('responses', []))
            content.append(f"- **网络请求:** {responses_count} 个响应")

        content.append("")

        # 技术栈
        if tech_stack and tech_stack.get('frontend_frameworks'):
            content.append("## 🔧 技术栈识别\n")

            # 前端框架
            if tech_stack.get('frontend_frameworks'):
                content.append("### 前端框架")
                for framework in tech_stack['frontend_frameworks']:
                    content.append(f"- ✅ **{framework}**")
                content.append("")

            # CSS 框架
            if tech_stack.get('css_frameworks'):
                content.append("### CSS 框架")
                for framework in tech_stack['css_frameworks']:
                    content.append(f"- ✅ **{framework}**")
                content.append("")

            # JavaScript 库
            if tech_stack.get('javascript_libraries'):
                content.append("### JavaScript 库")
                for library in tech_stack['javascript_libraries']:
                    content.append(f"- ✅ **{library}**")
                content.append("")

            # 构建工具
            if tech_stack.get('build_tools'):
                content.append("### 构建工具")
                for tool in tech_stack['build_tools']:
                    content.append(f"- ✅ **{tool}**")
                content.append("")

            # CDN
            if tech_stack.get('cdns'):
                content.append("### CDN")
                for cdn in tech_stack['cdns']:
                    content.append(f"- ✅ **{cdn}**")
                content.append("")

        # API 端点
        if api_endpoints and len(api_endpoints) > 0:
            content.append("## 🌐 API 端点\n")

            # 按方法分组
            by_method = {}
            for endpoint in api_endpoints:
                method = endpoint.get('method', 'GET')
                if method not in by_method:
                    by_method[method] = []
                by_method[method].append(endpoint)

            for method, endpoints in sorted(by_method.items()):
                content.append(f"### {method}\n")
                content.append("| URL | 来源 |")
                content.append("|-----|------|")

                for endpoint in endpoints:
                    url = endpoint.get('url', '')
                    source = endpoint.get('source', 'unknown')
                    # 截断过长的 URL
                    display_url = url if len(url) < 80 else url[:77] + "..."
                    content.append(f"| {display_url} | {source} |")

                content.append("")

            # API 分析
            content.append("### API 分析\n")

            # 统计方法
            methods = list(by_method.keys())
            content.append(f"- **HTTP 方法:** {', '.join(methods)}")
            content.append(f"- **端点总数:** {len(api_endpoints)}")

            # 统计来源
            sources = set(ep.get('source', 'unknown') for ep in api_endpoints)
            content.append(f"- **发现方式:** {', '.join(sources)}")

            content.append("")

        # 资源文件
        if resources and resources.get('statistics'):
            content.append("## 📦 资源文件统计\n")

            stats = resources['statistics']
            by_type = stats.get('by_type', {})

            content.append("| 类型 | 数量 | 大小 |")
            content.append("|------|------|------|")

            type_names = {
                'document': 'HTML',
                'stylesheet': 'CSS',
                'script': 'JavaScript',
                'image': '图片',
                'font': '字体',
                'other': '其他'
            }

            for rtype, data in by_type.items():
                display_type = type_names.get(rtype, rtype)
                count = data.get('count', 0)
                size = self._format_size(data.get('size', 0))
                content.append(f"| {display_type} | {count} | {size} |")

            content.append("")
            content.append(f"**总文件数:** {stats.get('total_resources', 0)}")
            content.append(f"**总大小:** {self._format_size(stats.get('total_size', 0))}")
            content.append("")

        # 网络请求分析
        if network_data:
            content.append("## 📡 网络请求分析\n")

            responses = network_data.get('responses', [])

            # 状态码统计
            status_codes = {}
            for response in responses:
                status = response.get('status', 0)
                status_codes[status] = status_codes.get(status, 0) + 1

            content.append("### 状态码分布\n")
            for status in sorted(status_codes.keys()):
                count = status_codes[status]
                status_text = self._get_status_text(status)
                content.append(f"- **{status} ({status_text}):** {count} 次")

            content.append("")

            # 内容类型统计
            content_types = {}
            for response in responses:
                content_type = response.get('headers', {}).get('content-type', 'unknown')
                content_type = content_type.split(';')[0]  # 去掉参数
                content_types[content_type] = content_types.get(content_type, 0) + 1

            content.append("### 内容类型分布\n")
            for ctype in sorted(content_types.keys()):
                count = content_types[ctype]
                content.append(f"- **{ctype}:** {count} 次")

            content.append("")

        # 组件结构 (如果可用)
        content.append("## 🧩 组件结构\n")
        content.append("> 组件结构分析功能待实现")
        content.append("")

        # 总结
        content.append("## 📝 分析总结\n")

        summary_items = []
        if tech_stack and (tech_stack.get('frontend_frameworks') or tech_stack.get('css_frameworks')):
            summary_items.append("✅ 已成功识别技术栈")

        if api_endpoints and len(api_endpoints) > 0:
            summary_items.append(f"✅ 发现 {len(api_endpoints)} 个 API 端点")

        if resources and resources.get('statistics'):
            total_size = resources['statistics'].get('total_size', 0)
            summary_items.append(f"✅ 下载 {resources['statistics'].get('total_resources', 0)} 个资源文件，总大小 {self._format_size(total_size)}")

        if summary_items:
            for item in summary_items:
                content.append(f"- {item}")
        else:
            content.append("- ⚠️ 未发现明显的技术特征")

        content.append("")
        content.append("---")
        content.append("")
        content.append("*本报告由网站前端逆向工程工具自动生成*")

        # 保存文件
        report_path = self.output_dir / 'report.md'
        self.output_dir.mkdir(parents=True, exist_ok=True)

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))

        self._log(f"报告已保存: {report_path}")
        return str(report_path)

    def _get_status_text(self, status: int) -> str:
        """
        获取状态码描述

        Args:
            status: HTTP 状态码

        Returns:
            状态码描述
        """
        status_texts = {
            200: 'OK',
            201: 'Created',
            204: 'No Content',
            301: 'Moved Permanently',
            302: 'Found',
            304: 'Not Modified',
            400: 'Bad Request',
            401: 'Unauthorized',
            403: 'Forbidden',
            404: 'Not Found',
            405: 'Method Not Allowed',
            500: 'Internal Server Error',
            502: 'Bad Gateway',
            503: 'Service Unavailable'
        }
        return status_texts.get(status, 'Unknown')

    def generate_tree_diagram(self, components: List[str]) -> str:
        """
        生成组件树形图

        Args:
            components: 组件列表

        Returns:
            Mermaid 格式的树形图
        """
        content = []
        content.append("### 组件结构图\n")
        content.append("```mermaid")
        content.append("graph TD")
        content.append("    A[Root]")

        for i, component in enumerate(components):
            letter = chr(65 + i)  # A, B, C, ...
            content.append(f"    {letter}[{component}]")
            content.append(f"    A --> {letter}")

        content.append("```\n")
        return '\n'.join(content)


if __name__ == "__main__":
    # 测试代码
    test_data = {
        'target_url': 'https://example.com',
        'tech_stack': {
            'frontend_frameworks': ['React'],
            'css_frameworks': ['Tailwind CSS'],
            'javascript_libraries': ['axios'],
            'build_tools': ['Vite'],
            'cdns': ['jsDelivr']
        },
        'api_endpoints': [
            {'method': 'GET', 'url': 'https://api.example.com/users', 'source': 'network'},
            {'method': 'POST', 'url': 'https://api.example.com/login', 'source': 'js_static'}
        ],
        'resources': {
            'statistics': {
                'total_resources': 15,
                'total_size': 1024 * 500,  # 500KB
                'by_type': {
                    'document': {'count': 1, 'size': 1024 * 50},
                    'stylesheet': {'count': 3, 'size': 1024 * 100},
                    'script': {'count': 5, 'size': 1024 * 300},
                    'image': {'count': 6, 'size': 1024 * 50}
                }
            }
        },
        'network_data': {
            'responses': [
                {'status': 200, 'headers': {'content-type': 'text/html'}},
                {'status': 200, 'headers': {'content-type': 'text/css'}},
                {'status': 200, 'headers': {'content-type': 'application/javascript'}}
            ]
        }
    }

    reporter = MarkdownReporter('./test_output', verbose=True)
    report_path = reporter.generate_report(**test_data)
    print(f"\n报告已生成: {report_path}")
