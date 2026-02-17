"""
技术栈识别模块
检测网站使用的前端框架、CSS 框架、库和工具
"""

import re
from typing import Dict, List, Set, Optional
from urllib.parse import urlparse
from bs4 import BeautifulSoup


class TechStackResult:
    """技术栈检测结果"""
    def __init__(self):
        self.frontend_frameworks: Set[str] = set()
        self.css_frameworks: Set[str] = set()
        self.javascript_libraries: Set[str] = set()
        self.build_tools: Set[str] = set()
        self.cdns: Set[str] = set()
        self.testing_tools: Set[str] = set()
        self.ui_libraries: Set[str] = set()
        self.meta_info: Dict[str, str] = {}
        self.confidence_scores: Dict[str, float] = {}

    def add_framework(self, name: str, confidence: float = 1.0):
        """添加前端框架"""
        self.frontend_frameworks.add(name)
        self.confidence_scores[name] = confidence

    def add_css_framework(self, name: str, confidence: float = 1.0):
        """添加 CSS 框架"""
        self.css_frameworks.add(name)
        self.confidence_scores[name] = confidence

    def add_library(self, name: str, confidence: float = 1.0):
        """添加 JavaScript 库"""
        self.javascript_libraries.add(name)
        self.confidence_scores[name] = confidence

    def add_build_tool(self, name: str, confidence: float = 1.0):
        """添加构建工具"""
        self.build_tools.add(name)
        self.confidence_scores[name] = confidence

    def add_cdn(self, name: str):
        """添加 CDN"""
        self.cdns.add(name)

    def add_testing_tool(self, name: str):
        """添加测试工具"""
        self.testing_tools.add(name)

    def add_ui_library(self, name: str):
        """添加 UI 库"""
        self.ui_libraries.add(name)

    def to_dict(self):
        return {
            'frontend_frameworks': list(self.frontend_frameworks),
            'css_frameworks': list(self.css_frameworks),
            'javascript_libraries': list(self.javascript_libraries),
            'build_tools': list(self.build_tools),
            'cdns': list(self.cdns),
            'testing_tools': list(self.testing_tools),
            'ui_libraries': list(self.ui_libraries),
            'meta_info': self.meta_info,
            'confidence_scores': self.confidence_scores
        }


class TechStackExtractor:
    """
    技术栈提取器
    从 HTML、JS 代码和网络请求中识别技术栈
    """

    # 前端框架检测规则
    FRAMEWORK_RULES = {
        'React': [
            (r'data-reactroot', 0.9),
            (r'__REACT_DEVTOOLS_GLOBAL_HOOK__', 0.8),
            (r'React\.version', 0.7),
            (r'ReactDOM\.render', 0.8),
            (r'__NEXT_DATA__', 0.9),  # Next.js
            (r'__NUXT__', 0.9),  # Nuxt.js
            (r'__GATSBY__', 0.9),  # Gatsby
        ],
        'Vue.js': [
            (r'data-v-[a-f0-9]+', 0.9),
            (r'__VUE_DEVTOOLS_GLOBAL_HOOK__', 0.8),
            (r'Vue\.version', 0.7),
            (r'__VUE_SSR_CONTEXT__', 0.8),  # Nuxt/Vue SSR
        ],
        'Angular': [
            (r'ng-app', 0.9),
            (r'ng-controller', 0.8),
            (r'_ngcontent', 0.9),
            (r'@angular', 0.7),
            (r'Zone\.run', 0.6),
        ],
        'jQuery': [
            (r'\$\.fn\.jquery', 0.9),
            (r'jQuery\.version', 0.8),
            (r'\$\.fn\.ready', 0.7),
            (r'window\.jQuery', 0.8),
            (r'window\.\$', 0.7),
        ],
        'Svelte': [
            (r'svelte:', 0.8),
            (r'svelte-', 0.7),
            (r'Svelte\.version', 0.6),
        ],
        'Ember.js': [
            (r'Ember\.VERSION', 0.9),
            (r'ember-data', 0.8),
            (r'Ember\.Router', 0.7),
        ],
        'Backbone.js': [
            (r'Backbone\.VERSION', 0.9),
            (r'Backbone\.Model', 0.8),
            (r'Backbone\.Collection', 0.7),
        ],
        'Meteor': [
            (r'Meteor\.version', 0.9),
            (r'Meteor\.startup', 0.8),
        ],
        'Alpine.js': [
            (r'x-data', 0.9),
            (r'x-init', 0.8),
            (r'window\.Alpine', 0.7),
        ],
        'Lit': [
            (r'Lit\.(html|css)', 0.9),
            (r'customElements\.define', 0.6),
        ]
    }

    # CSS 框架检测规则
    CSS_FRAMEWORK_RULES = {
        'Tailwind CSS': [
            (r'tailwindcss', 0.9),
            (r'tailwind\.css', 0.8),
            (r'tailwind-\w+', 0.7),  # tailwind 类名
        ],
        'Bootstrap': [
            (r'bootstrap', 0.9),
            (r'btn-primary', 0.8),
            (r'container-fluid', 0.7),
            (r'col-md-\d+', 0.8),
        ],
        'Bulma': [
            (r'is-primary', 0.9),
            (r'is-loading', 0.8),
            (r'columns', 0.7),
        ],
        'Foundation': [
            (r'foundation-', 0.9),
            (r'button-group', 0.7),
        ],
        'Materialize CSS': [
            (r'material-icons', 0.9),
            (r'materialboxed', 0.8),
            (r'waves-effect', 0.7),
        ],
        'Ant Design': [
            (r'ant-', 0.9),
            (r'ant-btn', 0.8),
            (r'ant-table', 0.7),
        ],
        'Semantic UI': [
            (r'ui segment', 0.9),
            (r'ui button', 0.8),
            (r'ui grid', 0.7),
        ],
        'UIKit': [
            (r'uk-button', 0.9),
            (r'uk-grid', 0.8),
            (r'uk-width', 0.7),
        ],
        'Chakra UI': [
            (r'chakra-ui', 0.9),
            (r'@chakra-ui', 0.8),
        ]
    }

    # JavaScript 库检测规则
    LIBRARY_RULES = {
        'Axios': [
            (r'axios', 0.9),
            (r'axios\.version', 0.8),
        ],
        'Lodash': [
            (r'_\.version', 0.9),
            (r'_\.map', 0.8),
            (r'window\._', 0.8),
        ],
        'Moment.js': [
            (r'moment\.version', 0.9),
            (r'moment\.js', 0.8),
        ],
        'Day.js': [
            (r'dayjs', 0.9),
        ],
        'D3.js': [
            (r'D3\.version', 0.9),
            (r'd3-selection', 0.8),
        ],
        'Three.js': [
            (r'THREE\.REVISION', 0.9),
            (r'Three\.js', 0.8),
        ],
        'Chart.js': [
            (r'Chart\.version', 0.9),
            (r'chart\.js', 0.8),
        ],
        'Swiper': [
            (r'Swiper', 0.9),
            (r'swiper-container', 0.8),
        ],
        'Slick': [
            (r'slick-carousel', 0.9),
            (r'\.slick\(', 0.8),
        ],
        'jQuery UI': [
            (r'jquery-ui', 0.9),
            (r'jqueryui', 0.8),
        ],
        'Redux': [
            (r'Redux\.createStore', 0.9),
            (r'@reduxjs/toolkit', 0.8),
        ],
        'MobX': [
            (r'mobx', 0.9),
            (r'makeObservable', 0.8),
        ],
        'Zustand': [
            (r'zustand', 0.9),
        ],
        'Underscore.js': [
            (r'_\.VERSION', 0.9),
            (r'window\._', 0.8),
        ]
    }

    # 构建工具检测规则
    BUILD_TOOL_RULES = {
        'Webpack': [
            (r'webpack', 0.9),
            (r'__webpack', 0.8),
            (r'webpackChunk', 0.8),
        ],
        'Vite': [
            (r'vite', 0.9),
            (r'__vite', 0.8),
            (r'import\.meta\.env', 0.7),
        ],
        'Rollup': [
            (r'rollup', 0.9),
            (r'__rollup', 0.8),
        ],
        'Parcel': [
            (r'parcel', 0.9),
            (r'__parcel', 0.8),
        ],
        'Babel': [
            (r'babel', 0.9),
            (r'@babel', 0.8),
        ],
        'TypeScript': [
            (r'\.ts"\s*$', 0.8),
            (r'\.tsx"\s*$', 0.8),
            (r':\s*\w+(\[\])?', 0.6),  # 类型标注
        ],
        'ESLint': [
            (r'eslint', 0.9),
            (r'@eslint', 0.8),
        ]
    }

    # CDN 检测
    CDN_PATTERNS = {
        'cdn.jsdelivr.net': 'jsDelivr',
        'unpkg.com': 'unpkg',
        'cdnjs.cloudflare.com': 'CloudFlare CDN',
        'code.jquery.com': 'jQuery CDN',
        'fonts.googleapis.com': 'Google Fonts',
        'fonts.gstatic.com': 'Google Fonts Static',
        'maxcdn.bootstrapcdn.com': 'MaxCDN',
        'stackpath.bootstrapcdn.com': 'Bootstrap CDN',
        'ajax.googleapis.com': 'Google AJAX CDN',
    }

    # 测试工具
    TESTING_TOOLS = {
        'Jest': [
            (r'jest', 0.9),
            (r'@jest', 0.8),
        ],
        'Mocha': [
            (r'mocha', 0.9),
        ],
        'Cypress': [
            (r'cypress', 0.9),
            (r'__cypress', 0.8),
        ],
        'Playwright': [
            (r'playwright', 0.9),
        ],
        'Puppeteer': [
            (r'puppeteer', 0.9),
        ],
        'WebdriverIO': [
            (r'webdriverio', 0.9),
        ]
    }

    def __init__(self, verbose: bool = False):
        self.verbose = verbose

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"  [TechStack] {message}")

    def _check_pattern(self, content: str, patterns: List[tuple]) -> float:
        """
        检查内容是否匹配模式

        Args:
            content: 检查的内容
            patterns: 模式列表 [(pattern, weight), ...]

        Returns:
            匹配分数 (0.0 - 1.0)
        """
        score = 0.0
        for pattern, weight in patterns:
            if re.search(pattern, content, re.IGNORECASE):
                score = max(score, weight)
        return score

    def extract_from_html(self, html_content: str) -> TechStackResult:
        """
        从 HTML 中提取技术栈

        Args:
            html_content: HTML 内容

        Returns:
            技术栈结果
        """
        result = TechStackResult()
        soup = BeautifulSoup(html_content, 'html.parser')

        # 获取所有文本内容用于检测
        full_text = html_content
        script_text = ' '.join([
            script.string or ''
            for script in soup.find_all('script')
            if script.string
        ])
        link_text = ' '.join([
            link.get('href', '') or ''
            for link in soup.find_all('link')
        ])

        combined_content = f"{full_text} {script_text} {link_text}"

        self._log("检测前端框架...")
        # 检测前端框架
        for framework, patterns in self.FRAMEWORK_RULES.items():
            score = self._check_pattern(combined_content, patterns)
            if score > 0:
                result.add_framework(framework, score)
                self._log(f"  ✓ 检测到 {framework} (置信度: {score:.2f})")

        self._log("检测 CSS 框架...")
        # 检测 CSS 框架
        for framework, patterns in self.CSS_FRAMEWORK_RULES.items():
            score = self._check_pattern(combined_content, patterns)
            if score > 0:
                result.add_css_framework(framework, score)
                self._log(f"  ✓ 检测到 {framework} (置信度: {score:.2f})")

        self._log("检测 JavaScript 库...")
        # 检测 JavaScript 库
        for library, patterns in self.LIBRARY_RULES.items():
            score = self._check_pattern(combined_content, patterns)
            if score > 0:
                result.add_library(library, score)
                self._log(f"  ✓ 检测到 {library} (置信度: {score:.2f})")

        self._log("检测构建工具...")
        # 检测构建工具
        for tool, patterns in self.BUILD_TOOL_RULES.items():
            score = self._check_pattern(combined_content, patterns)
            if score > 0:
                result.add_build_tool(tool, score)
                self._log(f"  ✓ 检测到 {tool} (置信度: {score:.2f})")

        self._log("检测 CDN...")
        # 检测 CDN
        for url in soup.find_all(['script', 'link', 'img'], src=True):
            src = url.get('src') or url.get('href', '')
            for domain, name in self.CDN_PATTERNS.items():
                if domain in src:
                    result.add_cdn(name)
                    self._log(f"  ✓ 检测到 CDN: {name}")
                    break

        # 检测 meta 信息
        for meta in soup.find_all('meta'):
            name = meta.get('name', '').lower()
            content = meta.get('content', '')
            if name == 'generator':
                result.meta_info['generator'] = content
            elif name == 'keywords':
                result.meta_info['keywords'] = content

        return result

    def extract_from_js(self, js_content: str) -> TechStackResult:
        """
        从 JavaScript 代码中提取技术栈

        Args:
            js_content: JavaScript 代码

        Returns:
            技术栈结果
        """
        result = TechStackResult()

        self._log("从 JS 代码中检测技术栈...")

        # 检测前端框架
        for framework, patterns in self.FRAMEWORK_RULES.items():
            score = self._check_pattern(js_content, patterns)
            if score > 0:
                result.add_framework(framework, score)

        # 检测库
        for library, patterns in self.LIBRARY_RULES.items():
            score = self._check_pattern(js_content, patterns)
            if score > 0:
                result.add_library(library, score)

        # 检测构建工具
        for tool, patterns in self.BUILD_TOOL_RULES.items():
            score = self._check_pattern(js_content, patterns)
            if score > 0:
                result.add_build_tool(tool, score)

        return result

    def extract_from_network(self, network_data: Dict) -> TechStackResult:
        """
        从网络请求中提取技术栈

        Args:
            network_data: 网络请求数据

        Returns:
            技术栈结果
        """
        result = TechStackResult()

        self._log("从网络请求中检测 CDN...")

        # 从 URL 中检测 CDN
        for response in network_data.get('responses', []):
            url = response.get('url', '')
            for domain, name in self.CDN_PATTERNS.items():
                if domain in url:
                    result.add_cdn(name)
                    break

        return result

    def extract(self, html_content: str = None, js_contents: List[str] = None,
                network_data: Dict = None) -> TechStackResult:
        """
        综合提取技术栈

        Args:
            html_content: HTML 内容
            js_contents: JavaScript 代码列表
            network_data: 网络请求数据

        Returns:
            技术栈结果
        """
        result = TechStackResult()

        if html_content:
            html_result = self.extract_from_html(html_content)
            result.frontend_frameworks.update(html_result.frontend_frameworks)
            result.css_frameworks.update(html_result.css_frameworks)
            result.javascript_libraries.update(html_result.javascript_libraries)
            result.build_tools.update(html_result.build_tools)
            result.cdns.update(html_result.cdns)
            result.confidence_scores.update(html_result.confidence_scores)
            result.meta_info.update(html_result.meta_info)

        if js_contents:
            for js_content in js_contents:
                js_result = self.extract_from_js(js_content)
                result.frontend_frameworks.update(js_result.frontend_frameworks)
                result.javascript_libraries.update(js_result.javascript_libraries)
                result.build_tools.update(js_result.build_tools)
                result.confidence_scores.update(js_result.confidence_scores)

        if network_data:
            network_result = self.extract_from_network(network_data)
            result.cdns.update(network_result.cdns)

        return result

    def generate_summary(self, result: TechStackResult) -> str:
        """
        生成技术栈摘要

        Args:
            result: 技术栈结果

        Returns:
            摘要字符串
        """
        summary = []

        if result.frontend_frameworks:
            summary.append(f"前端框架: {', '.join(result.frontend_frameworks)}")

        if result.css_frameworks:
            summary.append(f"CSS 框架: {', '.join(result.css_frameworks)}")

        if result.javascript_libraries:
            summary.append(f"JavaScript 库: {', '.join(result.javascript_libraries)}")

        if result.build_tools:
            summary.append(f"构建工具: {', '.join(result.build_tools)}")

        if result.cdns:
            summary.append(f"CDN: {', '.join(result.cdns)}")

        return '\n'.join(summary)


if __name__ == "__main__":
    # 测试代码
    test_html = """
    <!DOCTYPE html>
    <html data-reactroot>
    <head>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/tailwindcss@2.0.0/dist/tailwind.min.css">
        <script src="https://unpkg.com/axios"></script>
    </head>
    <body>
        <div id="app"></div>
        <script>
            ReactDOM.render(<App />, document.getElementById('app'));
        </script>
    </body>
    </html>
    """

    extractor = TechStackExtractor(verbose=True)
    result = extractor.extract_from_html(test_html)

    print("\n" + "=" * 60)
    print("技术栈检测结果:")
    print("=" * 60)
    print(extractor.generate_summary(result))
    print("\n详细结果:")
    print(result.to_dict())
