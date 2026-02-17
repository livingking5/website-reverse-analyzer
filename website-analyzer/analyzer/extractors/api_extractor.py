"""
API 端点提取模块
从网络请求和 JavaScript 代码中提取 API 端点信息
"""

import re
from typing import Dict, List, Set, Optional
from urllib.parse import urlparse, parse_qs


class APIEndpoint:
    """API 端点数据结构"""
    def __init__(self, method: str, url: str, source: str = 'unknown'):
        self.method = method.upper()
        self.url = url
        self.source = source  # 'network', 'js_static', 'discovered'
        self.headers: Dict[str, str] = {}
        self.parameters: Dict[str, str] = {}
        self.query_params: Dict[str, str] = {}
        self.status_codes: List[int] = []
        self.response_examples: List[str] = []

    def add_header(self, name: str, value: str):
        self.headers[name.lower()] = value

    def add_parameter(self, name: str, value: str):
        self.parameters[name] = value

    def add_query_param(self, name: str, value: str):
        self.query_params[name] = value

    def add_status_code(self, status: int):
        if status not in self.status_codes:
            self.status_codes.append(status)

    def to_dict(self):
        return {
            'method': self.method,
            'url': self.url,
            'source': self.source,
            'headers': self.headers,
            'parameters': self.parameters,
            'query_params': self.query_params,
            'status_codes': self.status_codes,
            'response_examples': self.response_examples
        }

    def __eq__(self, other):
        if isinstance(other, APIEndpoint):
            return self.method == other.method and self.url == other.url
        return False

    def __hash__(self):
        return hash((self.method, self.url))


class APIExtractor:
    """
    API 端点提取器
    从网络请求和 JavaScript 代码中提取 API 端点
    """

    # HTTP 方法
    HTTP_METHODS = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']

    # GraphQL 相关关键词
    GRAPHQL_KEYWORDS = ['graphql', 'mutation', 'query', '__schema', '__type']

    # API 路径模式
    API_PATTERNS = [
        r'/api/v?\d*/\w+',
        r'/v?\d*/\w+',
        r'/rest/v?\d*/\w+',
        r'/graphql',
        r'/graphql/v?\d*',
        r'/services?/\w+',
        r'/data/\w+',
        r'/endpoints?/\w+',
        r'/actions/\w+',
    ]

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.endpoints: Set[APIEndpoint] = set()

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"  [API] {message}")

    def extract_from_network(self, network_data: Dict) -> Set[APIEndpoint]:
        """
        从网络请求中提取 API 端点

        Args:
            network_data: 网络请求数据

        Returns:
            API 端点集合
        """
        endpoints = set()

        self._log("从网络请求中提取 API...")

        for response in network_data.get('responses', []):
            url = response.get('url', '')
            method = response.get('method', 'GET')
            status = response.get('status', 200)
            headers = response.get('headers', {})

            # 跳过非 API 请求
            if not self._is_api_url(url):
                continue

            # 创建端点
            endpoint = APIEndpoint(method, url, source='network')
            endpoint.add_status_code(status)

            # 添加头部
            for name, value in headers.items():
                endpoint.add_header(name, value)

            # 添加查询参数
            parsed_url = urlparse(url)
            query_params = parse_qs(parsed_url.query)
            for name, values in query_params.items():
                if values:
                    endpoint.add_query_param(name, values[0])

            endpoints.add(endpoint)
            self._log(f"  ✓ {method} {url} (状态: {status})")

        self._log(f"共发现 {len(endpoints)} 个 API 端点")
        return endpoints

    def _is_api_url(self, url: str) -> bool:
        """
        判断是否为 API URL

        Args:
            url: 待检查的 URL

        Returns:
            是否为 API URL
        """
        parsed = urlparse(url)

        # 检查路径模式
        for pattern in self.API_PATTERNS:
            if re.search(pattern, parsed.path, re.IGNORECASE):
                return True

        # 检查域名
        api_indicators = ['api', 'rest', 'graphql', 'services']
        for indicator in api_indicators:
            if indicator in parsed.netloc.lower():
                return True

        # 检查查询参数中的关键词
        if 'api' in parsed.query.lower() or 'graphql' in parsed.query.lower():
            return True

        return False

    def extract_from_js(self, js_content: str) -> Set[APIEndpoint]:
        """
        从 JavaScript 代码中提取 API 调用

        Args:
            js_content: JavaScript 代码

        Returns:
            API 端点集合
        """
        endpoints = set()

        self._log("从 JavaScript 代码中提取 API...")

        # 检测 fetch 调用
        fetch_patterns = [
            r'fetch\s*\(\s*["\']([^"\']+)["\']',  # fetch('/api/...')
            r'fetch\s*\(\s*`([^`]+)`',  # fetch(`/api/${id}`)
            r'fetch\s*\(\s*(\w+)',  # fetch(apiUrl)
        ]

        for pattern in fetch_patterns:
            matches = re.finditer(pattern, js_content, re.MULTILINE)
            for match in matches:
                url = match.group(1)
                if self._is_api_url(url):
                    endpoint = APIEndpoint('GET', url, source='js_static')
                    endpoints.add(endpoint)
                    self._log(f"  ✓ fetch: {url}")

        # 检测 axios 调用
        axios_patterns = [
            r'axios\.(get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)["\']',  # axios.get('/api/...')
            r'axios\.(get|post|put|delete|patch)\s*\(\s*`([^`]+)`',  # axios.get(`/api/...`)
            r'axios\s*\(\s*\{\s*method\s*:\s*["\'](\w+)["\']\s*,\s*url\s*:\s*["\']([^"\']+)["\']',  # axios({method: 'GET', url: '...'})
        ]

        for pattern in axios_patterns:
            matches = re.finditer(pattern, js_content, re.MULTILINE)
            for match in matches:
                if 'method' in pattern and 'url' in pattern:
                    method = match.group(1).upper()
                    url = match.group(2)
                else:
                    method = match.group(1).upper()
                    url = match.group(2)

                if self._is_api_url(url):
                    endpoint = APIEndpoint(method, url, source='js_static')
                    endpoints.add(endpoint)
                    self._log(f"  ✓ axios.{method.lower()}: {url}")

        # 检测 XMLHttpRequest 调用
        xhr_pattern = r'xhr\s*\.\s*(open)\s*\(\s*["\'](\w+)["\']\s*,\s*["\']([^"\']+)["\']'
        matches = re.finditer(xhr_pattern, js_content, re.MULTILINE)
        for match in matches:
            method = match.group(2).upper()
            url = match.group(3)
            if self._is_api_url(url):
                endpoint = APIEndpoint(method, url, source='js_static')
                endpoints.add(endpoint)
                self._log(f"  ✓ XMLHttpRequest: {method} {url}")

        # 检测 $.ajax 调用 (jQuery)
        jquery_patterns = [
            r'\$\.ajax\s*\(\s*\{\s*url\s*:\s*["\']([^"\']+)["\']',
            r'\$\.get\s*\(\s*["\']([^"\']+)["\']',
            r'\$\.post\s*\(\s*["\']([^"\']+)["\']',
        ]

        for pattern in jquery_patterns:
            matches = re.finditer(pattern, js_content, re.MULTILINE)
            for match in matches:
                url = match.group(1)
                method = 'POST' if 'post' in pattern else 'GET'
                if self._is_api_url(url):
                    endpoint = APIEndpoint(method, url, source='js_static')
                    endpoints.add(endpoint)
                    self._log(f"  ✓ jQuery.ajax: {method} {url}")

        # 检测 GraphQL
        if self._is_graphql(js_content):
            # 尝试从代码中提取 GraphQL 端点
            graphql_url_patterns = [
                r'endpoint\s*[:=]\s*["\']([^"\']*graphql[^"\']*)["\']',
                r'graphqlEndpoint\s*[:=]\s*["\']([^"\']+)["\']',
                r'fetch\s*\(\s*["\']([^"\']*graphql[^"\']*)["\']',
            ]

            for pattern in graphql_url_patterns:
                matches = re.finditer(pattern, js_content, re.MULTILINE)
                for match in matches:
                    url = match.group(1)
                    endpoint = APIEndpoint('POST', url, source='js_static')
                    endpoints.add(endpoint)
                    self._log(f"  ✓ GraphQL: {url}")

        self._log(f"从 JS 中发现 {len(endpoints)} 个 API 端点")
        return endpoints

    def _is_graphql(self, content: str) -> bool:
        """
        检测是否包含 GraphQL

        Args:
            content: 检查的内容

        Returns:
            是否包含 GraphQL
        """
        content_lower = content.lower()
        for keyword in self.GRAPHQL_KEYWORDS:
            if keyword in content_lower:
                return True
        return False

    def extract_graphql_schema(self, network_data: Dict) -> List[str]:
        """
        从网络请求中提取 GraphQL Schema 信息

        Args:
            network_data: 网络请求数据

        Returns:
            GraphQL Schema 列表
        """
        schemas = []

        for response in network_data.get('responses', []):
            url = response.get('url', '')
            headers = response.get('headers', {})

            # 检查是否是 GraphQL introspection 请求
            if 'graphql' in url.lower():
                content_type = headers.get('content-type', '').lower()
                if 'application/json' in content_type:
                    schemas.append(url)
                    self._log(f"  ✓ GraphQL Schema: {url}")

        return schemas

    def analyze_api_patterns(self, endpoints: Set[APIEndpoint]) -> Dict:
        """
        分析 API 模式

        Args:
            endpoints: API 端点集合

        Returns:
            分析结果
        """
        analysis = {
            'total_endpoints': len(endpoints),
            'by_method': {},
            'by_source': {},
            'base_urls': {},
            'path_patterns': {},
            'common_prefixes': []
        }

        # 统计方法
        for endpoint in endpoints:
            method = endpoint.method
            analysis['by_method'][method] = analysis['by_method'].get(method, 0) + 1

        # 统计来源
        for endpoint in endpoints:
            source = endpoint.source
            analysis['by_source'][source] = analysis['by_source'].get(source, 0) + 1

        # 提取基础 URL
        for endpoint in endpoints:
            parsed = urlparse(endpoint.url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            analysis['base_urls'][base_url] = analysis['base_urls'].get(base_url, 0) + 1

        # 分析路径模式
        for endpoint in endpoints:
            parsed = urlparse(endpoint.url)
            path = parsed.path

            # 简化路径 (替换数字和ID)
            simplified_path = re.sub(r'/\d+', '/{id}', path)
            simplified_path = re.sub(r'/[a-f0-9-]{36}', '/{uuid}', simplified_path)  # UUID
            simplified_path = re.sub(r'/%[0-9A-F]{2}', '/{encoded}', simplified_path)  # 编码

            analysis['path_patterns'][simplified_path] = analysis['path_patterns'].get(simplified_path, 0) + 1

        # 查找常见前缀
        all_paths = list(analysis['path_patterns'].keys())
        if all_paths:
            common_prefix = self._find_common_prefix(all_paths)
            if common_prefix:
                analysis['common_prefixes'].append(common_prefix)

        return analysis

    def _find_common_prefix(self, paths: List[str]) -> Optional[str]:
        """
        查找路径的共同前缀

        Args:
            paths: 路径列表

        Returns:
            共同前缀
        """
        if not paths:
            return None

        min_path = min(paths, key=len)
        max_path = max(paths, key=len)

        for i in range(len(min_path)):
            if min_path[i] != max_path[i]:
                return min_path[:i]

        return min_path

    def extract(self, network_data: Dict = None, js_contents: List[str] = None) -> Dict:
        """
        综合提取 API 端点

        Args:
            network_data: 网络请求数据
            js_contents: JavaScript 代码列表

        Returns:
            包含端点和分析结果的字典
        """
        all_endpoints = set()

        if network_data:
            network_endpoints = self.extract_from_network(network_data)
            all_endpoints.update(network_endpoints)

            # 提取 GraphQL Schema
            graphql_schemas = self.extract_graphql_schema(network_data)
        else:
            graphql_schemas = []

        if js_contents:
            for js_content in js_contents:
                js_endpoints = self.extract_from_js(js_content)
                all_endpoints.update(js_endpoints)

        # 分析模式
        analysis = self.analyze_api_patterns(all_endpoints)

        return {
            'endpoints': [ep.to_dict() for ep in all_endpoints],
            'graphql_schemas': graphql_schemas,
            'analysis': analysis
        }

    def generate_summary(self, result: Dict) -> str:
        """
        生成 API 摘要

        Args:
            result: 提取结果

        Returns:
            摘要字符串
        """
        summary = []
        analysis = result.get('analysis', {})

        summary.append(f"API 端点总数: {analysis.get('total_endpoints', 0)}")

        # 方法统计
        by_method = analysis.get('by_method', {})
        if by_method:
            methods = [f"{method}: {count}" for method, count in by_method.items()]
            summary.append(f"按方法: {', '.join(methods)}")

        # 来源统计
        by_source = analysis.get('by_source', {})
        if by_source:
            sources = [f"{source}: {count}" for source, count in by_source.items()]
            summary.append(f"按来源: {', '.join(sources)}")

        # GraphQL
        graphql = result.get('graphql_schemas', [])
        if graphql:
            summary.append(f"GraphQL Schema: {len(graphql)} 个")

        return '\n'.join(summary)


if __name__ == "__main__":
    # 测试代码
    test_js = """
    // fetch 示例
    fetch('/api/users');
    fetch('/api/users/123');

    // axios 示例
    axios.get('/api/posts');
    axios.post('/api/login', {username: 'user', password: 'pass'});

    // GraphQL 示例
    const query = `
      query {
        user(id: 123) {
          name
        }
      }
    `;
    fetch('/graphql', {method: 'POST', body: JSON.stringify({query})});
    """

    network_data = {
        'responses': [
            {
                'url': 'https://api.example.com/users',
                'method': 'GET',
                'status': 200,
                'headers': {'content-type': 'application/json'}
            },
            {
                'url': 'https://api.example.com/login',
                'method': 'POST',
                'status': 200,
                'headers': {'content-type': 'application/json'}
            }
        ]
    }

    extractor = APIExtractor(verbose=True)
    result = extractor.extract(network_data, [test_js])

    print("\n" + "=" * 60)
    print("API 端点提取结果:")
    print("=" * 60)
    print(extractor.generate_summary(result))
    print("\n详细结果:")
    print(result)
