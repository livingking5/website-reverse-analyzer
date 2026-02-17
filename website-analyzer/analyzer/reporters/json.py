"""
JSON 报告生成器
生成结构化的 JSON 格式数据
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class JSONReporter:
    """JSON 报告生成器"""

    def __init__(self, output_dir: str, verbose: bool = False):
        self.output_dir = Path(output_dir)
        self.verbose = verbose

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"  [JSONReporter] {message}")

    def generate_report(
        self,
        target_url: str,
        tech_stack: Optional[Dict] = None,
        api_endpoints: Optional[List[Dict]] = None,
        resources: Optional[Dict] = None,
        network_data: Optional[Dict] = None,
        components: Optional[List[Dict]] = None
    ) -> str:
        """
        生成 JSON 报告

        Args:
            target_url: 目标 URL
            tech_stack: 技术栈信息
            api_endpoints: API 端点列表
            resources: 资源统计
            network_data: 网络数据
            components: 组件信息

        Returns:
            报告文件路径
        """
        self._log("生成 JSON 报告...")

        # 构建报告数据
        report_data = {
            'metadata': {
                'target_url': target_url,
                'analysis_time': datetime.now().isoformat(),
                'generated_at': datetime.now().isoformat(),
                'tool': 'Website Frontend Analyzer',
                'version': '1.0.0'
            }
        }

        # 添加技术栈信息
        if tech_stack:
            report_data['tech_stack'] = tech_stack

        # 添加 API 端点
        if api_endpoints:
            report_data['api_endpoints'] = api_endpoints
            report_data['api_summary'] = self._summarize_api_endpoints(api_endpoints)

        # 添加资源统计
        if resources:
            report_data['resources'] = resources

        # 添加网络数据
        if network_data:
            report_data['network_analysis'] = self._analyze_network(network_data)

        # 添加组件信息
        if components:
            report_data['components'] = components

        # 保存文件
        json_path = self.output_dir / 'data.json'
        self.output_dir.mkdir(parents=True, exist_ok=True)

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)

        self._log(f"JSON 报告已保存: {json_path}")
        return str(json_path)

    def _summarize_api_endpoints(self, api_endpoints: List[Dict]) -> Dict:
        """
        总结 API 端点

        Args:
            api_endpoints: API 端点列表

        Returns:
            总结数据
        """
        summary = {
            'total': len(api_endpoints),
            'by_method': {},
            'by_source': {},
            'unique_urls': set(),
            'graphql_count': 0
        }

        for endpoint in api_endpoints:
            # 统计方法
            method = endpoint.get('method', 'GET')
            summary['by_method'][method] = summary['by_method'].get(method, 0) + 1

            # 统计来源
            source = endpoint.get('source', 'unknown')
            summary['by_source'][source] = summary['by_source'].get(source, 0) + 1

            # 统计 URL
            url = endpoint.get('url', '')
            summary['unique_urls'].add(url)

            # 统计 GraphQL
            if 'graphql' in url.lower():
                summary['graphql_count'] += 1

        # 转换 set 为 list (JSON 序列化)
        summary['unique_urls'] = list(summary['unique_urls'])
        summary['unique_count'] = len(summary['unique_urls'])

        return summary

    def _analyze_network(self, network_data: Dict) -> Dict:
        """
        分析网络数据

        Args:
            network_data: 网络数据

        Returns:
            分析结果
        """
        analysis = {}

        # 分析响应
        responses = network_data.get('responses', [])
        if responses:
            analysis['responses'] = {
                'total': len(responses),
                'status_codes': self._count_by(responses, 'status'),
                'content_types': self._count_content_types(responses),
                'size_stats': self._calculate_size_stats(responses)
            }

        # 分析请求
        requests = network_data.get('requests', [])
        if requests:
            analysis['requests'] = {
                'total': len(requests),
                'methods': self._count_by(requests, 'method'),
                'resource_types': self._count_by(requests, 'resource_type')
            }

        # 性能指标
        if responses:
            analysis['performance'] = self._calculate_performance(responses)

        return analysis

    def _count_by(self, items: List[Dict], key: str) -> Dict:
        """
        按指定键统计

        Args:
            items: 项目列表
            key: 统计键

        Returns:
            统计结果
        """
        counts = {}
        for item in items:
            value = item.get(key, 'unknown')
            counts[value] = counts.get(value, 0) + 1
        return counts

    def _count_content_types(self, responses: List[Dict]) -> Dict:
        """
        统计内容类型

        Args:
            responses: 响应列表

        Returns:
            内容类型统计
        """
        counts = {}
        for response in responses:
            headers = response.get('headers', {})
            content_type = headers.get('content-type', 'unknown')
            # 只取主类型
            content_type = content_type.split(';')[0].strip()
            counts[content_type] = counts.get(content_type, 0) + 1
        return counts

    def _calculate_size_stats(self, responses: List[Dict]) -> Dict:
        """
        计算大小统计

        Args:
            responses: 响应列表

        Returns:
            大小统计
        """
        if not responses:
            return {}

        sizes = []
        for response in responses:
            headers = response.get('headers', {})
            content_length = headers.get('content-length')
            if content_length:
                try:
                    sizes.append(int(content_length))
                except ValueError:
                    pass

        if not sizes:
            return {}

        return {
            'count': len(sizes),
            'total': sum(sizes),
            'average': sum(sizes) / len(sizes),
            'min': min(sizes),
            'max': max(sizes)
        }

    def _calculate_performance(self, responses: List[Dict]) -> Dict:
        """
        计算性能指标

        Args:
            responses: 响应列表

        Returns:
            性能数据
        """
        # 统计成功和失败
        success_count = sum(1 for r in responses if 200 <= r.get('status', 0) < 300)
        error_count = len(responses) - success_count

        # 统计重定向
        redirect_count = sum(1 for r in responses if 300 <= r.get('status', 0) < 400)

        return {
            'success_rate': (success_count / len(responses)) * 100 if responses else 0,
            'error_count': error_count,
            'redirect_count': redirect_count,
            'total_requests': len(responses)
        }

    def export_network_data(self, network_data: Dict, filepath: Optional[str] = None) -> str:
        """
        导出原始网络数据

        Args:
            network_data: 网络数据
            filepath: 保存路径

        Returns:
            文件路径
        """
        if filepath is None:
            filepath = self.output_dir / 'network_data.json'

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(network_data, f, ensure_ascii=False, indent=2)

        self._log(f"网络数据已导出: {filepath}")
        return str(filepath)

    def export_resource_list(self, resources: List[Dict], filepath: Optional[str] = None) -> str:
        """
        导出资源列表

        Args:
            resources: 资源列表
            filepath: 保存路径

        Returns:
            文件路径
        """
        if filepath is None:
            filepath = self.output_dir / 'resources.json'

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(resources, f, ensure_ascii=False, indent=2)

        self._log(f"资源列表已导出: {filepath}")
        return str(filepath)

    def export_api_list(self, api_endpoints: List[Dict], filepath: Optional[str] = None) -> str:
        """
        导出 API 端点列表

        Args:
            api_endpoints: API 端点列表
            filepath: 保存路径

        Returns:
            文件路径
        """
        if filepath is None:
            filepath = self.output_dir / 'api_endpoints.json'

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(api_endpoints, f, ensure_ascii=False, indent=2)

        self._log(f"API 端点列表已导出: {filepath}")
        return str(filepath)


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
        'network_data': {
            'responses': [
                {'status': 200, 'headers': {'content-type': 'text/html', 'content-length': '1024'}},
                {'status': 200, 'headers': {'content-type': 'text/css', 'content-length': '2048'}}
            ]
        }
    }

    reporter = JSONReporter('./test_output', verbose=True)
    json_path = reporter.generate_report(**test_data)
    print(f"\nJSON 报告已生成: {json_path}")
