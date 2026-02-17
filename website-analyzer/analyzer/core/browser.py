"""
浏览器控制模块
基于 Playwright 实现浏览器自动化和网络拦截
"""

import asyncio
import json
from typing import Dict, List, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Request, Response


class NetworkRequest:
    """网络请求数据结构"""
    def __init__(self, request: Request):
        self.method = request.method
        self.url = request.url
        self.headers = dict(request.headers)
        self.resource_type = request.resource_type
        self.post_data = request.post_data
        self.time = asyncio.get_event_loop().time()

    def to_dict(self):
        return {
            'method': self.method,
            'url': self.url,
            'headers': self.headers,
            'resource_type': self.resource_type,
            'post_data': self.post_data,
            'time': self.time
        }


class NetworkResponse:
    """网络响应数据结构"""
    def __init__(self, response: Response):
        self.method = response.request.method
        self.url = response.url
        self.status = response.status
        self.headers = dict(response.headers)
        self.content_type = response.headers.get('content-type', '')
        self.time = asyncio.get_event_loop().time()

    def to_dict(self):
        return {
            'method': self.method,
            'url': self.url,
            'status': self.status,
            'headers': self.headers,
            'content_type': self.content_type,
            'time': self.time
        }


class BrowserManager:
    """
    浏览器管理器
    负责启动浏览器、页面操作、网络拦截和SPA支持
    """

    # Chrome 路径 (基于 web-scraper 配置)
    CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

    # 默认 User-Agent
    USER_AGENT = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    # 默认视口
    VIEWPORT = {'width': 1920, 'height': 1080}

    def __init__(self, headless: bool = False, verbose: bool = False):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.headless = headless
        self.verbose = verbose
        self.requests: List[NetworkRequest] = []
        self.responses: List[NetworkResponse] = []
        self._request_handler = None
        self._response_handler = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

    def _log(self, message: str):
        """日志输出"""
        if self.verbose:
            print(f"  [Browser] {message}")

    async def start(self):
        """启动浏览器"""
        self._log("启动 Chromium 浏览器...")

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            executable_path=self.CHROME_PATH,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu'
            ]
        )

        self.context = await self.browser.new_context(
            viewport=self.VIEWPORT,
            user_agent=self.USER_AGENT,
            locale='zh-CN',
            timezone_id='Asia/Shanghai',
            extra_http_headers={
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br'
            }
        )

        self.page = await self.context.new_page()

        # 设置网络拦截
        self.page.on('request', self._on_request)
        self.page.on('response', self._on_response)

        self._log("浏览器启动成功")

    async def close(self):
        """关闭浏览器"""
        self._log("关闭浏览器...")

        if self.page:
            await self.page.close()
            self.page = None

        if self.context:
            await self.context.close()
            self.context = None

        if self.browser:
            await self.browser.close()
            self.browser = None

        if hasattr(self, 'playwright'):
            await self.playwright.stop()

        self._log("浏览器已关闭")

    async def _on_request(self, request: Request):
        """网络请求拦截回调"""
        self.requests.append(NetworkRequest(request))

    async def _on_response(self, response: Response):
        """网络响应拦截回调"""
        self.responses.append(NetworkResponse(response))

    async def navigate(self, url: str, wait_until: str = 'domcontentloaded', timeout: int = 30000):
        """
        导航到指定URL

        Args:
            url: 目标URL
            wait_until: 等待策略 ('domcontentloaded', 'load', 'networkidle')
            timeout: 超时时间 (毫秒)
        """
        self._log(f"正在访问: {url}")
        await self.page.goto(url, wait_until=wait_until, timeout=timeout)
        self._log(f"页面加载完成: {self.page.url}")

    async def wait_for_spa(self, timeout: int = 30000):
        """
        等待 SPA 页面完全渲染

        Args:
            timeout: 超时时间 (毫秒)
        """
        self._log("等待 SPA 渲染...")

        # 等待网络空闲
        try:
            await self.page.wait_for_load_state('networkidle', timeout=timeout)
            self._log("网络空闲状态")
        except Exception as e:
            self._log(f"等待网络空闲超时: {e}")

        # 尝试检测 React
        try:
            await self.page.wait_for_function(
                """
                () => {
                    // 检查 React
                    if (window.React && window.document.querySelector('[data-reactroot]')) {
                        return true;
                    }
                    // 检查 Vue
                    if (window.Vue && document.querySelector('[data-v-]')) {
                        return true;
                    }
                    // 检查 Angular
                    if (window.ng && document.querySelector('[ng-app]')) {
                        return true;
                    }
                    // 检查通用 SPA 指标
                    const scripts = document.querySelectorAll('script');
                    for (let script of scripts) {
                        if (script.innerText.includes('__NUXT__') ||
                            script.innerText.includes('__NEXT__') ||
                            script.innerText.includes('__REDUX_STATE__')) {
                            return true;
                        }
                    }
                    return false;
                }
                """,
                timeout=timeout
            )
            self._log("检测到 SPA 框架")
        except Exception as e:
            self._log(f"检测 SPA 框架超时: {e}")

    async def scroll(self, delay: float = 1.0):
        """
        滚动页面以触发懒加载

        Args:
            delay: 滚动间隔 (秒)
        """
        self._log("滚动页面...")

        # 滚动到底部
        await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        await asyncio.sleep(delay)

        # 回到顶部
        await self.page.evaluate('window.scrollTo(0, 0)')
        await asyncio.sleep(delay)

        self._log("页面滚动完成")

    async def wait(self, delay: float):
        """
        等待指定时间

        Args:
            delay: 等待时间 (秒)
        """
        await asyncio.sleep(delay)
        self._log(f"等待 {delay} 秒")

    async def get_page_content(self) -> str:
        """
        获取页面完整 HTML 内容

        Returns:
            HTML 内容字符串
        """
        content = await self.page.content()
        self._log(f"获取页面内容: {len(content)} 字符")
        return content

    async def get_page_title(self) -> str:
        """
        获取页面标题

        Returns:
            页面标题
        """
        title = await self.page.title()
        self._log(f"页面标题: {title}")
        return title

    async def get_dom_structure(self) -> str:
        """
        获取 DOM 结构 (简化版)

        Returns:
            DOM 结构字符串
        """
        dom = await self.page.evaluate("""
            () => {
                // 获取主要结构元素
                const elements = document.querySelectorAll('header, nav, main, article, section, aside, footer, div[class*="container"], div[class*="content"]');
                let structure = [];
                for (let elem of elements) {
                    if (elem.id) {
                        structure.push(elem.tagName + '#' + elem.id);
                    } else if (elem.className) {
                        structure.push(elem.tagName + '.' + elem.className.toString().split(' ')[0]);
                    } else {
                        structure.push(elem.tagName);
                    }
                }
                return structure.join(' > ');
            }
        """)
        self._log(f"DOM 结构: {dom}")
        return dom

    def get_network_requests(self) -> List[NetworkRequest]:
        """
        获取所有网络请求

        Returns:
            网络请求列表
        """
        return self.requests

    def get_network_responses(self) -> List[NetworkResponse]:
        """
        获取所有网络响应

        Returns:
            网络响应列表
        """
        return self.responses

    def export_network_data(self) -> Dict:
        """
        导出网络数据

        Returns:
            包含请求和响应的字典
        """
        return {
            'requests': [req.to_dict() for req in self.requests],
            'responses': [res.to_dict() for res in self.responses]
        }

    def save_network_data(self, filepath: str):
        """
        保存网络数据到文件

        Args:
            filepath: 保存路径
        """
        data = self.export_network_data()
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self._log(f"网络数据已保存: {filepath}")


# 使用示例
async def example_usage():
    """使用示例"""
    async with BrowserManager(headless=False, verbose=True) as browser:
        # 导航到页面
        await browser.navigate('https://example.com')

        # 等待 SPA 渲染
        await browser.wait_for_spa()

        # 滚动页面
        await browser.scroll()

        # 等待
        await browser.wait(2)

        # 获取内容
        title = await browser.get_page_title()
        content = await browser.get_page_content()

        # 导出网络数据
        network_data = browser.export_network_data()
        print(f"捕获到 {len(network_data['requests'])} 个请求")

        # 保存网络数据
        browser.save_network_data('./network_data.json')


if __name__ == "__main__":
    asyncio.run(example_usage())
