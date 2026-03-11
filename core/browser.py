import asyncio
import random
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Browser, Page, BrowserContext
from config.settings import (
    PAGE_LOAD_TIMEOUT, HEADLESS, USER_DATA_DIR,
    XHS_BASE_URL, SCROLL_DELAY
)


class Browser:
    """浏览器控制类"""

    def __init__(self, proxy: str = None, headless: bool = HEADLESS):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.proxy = proxy
        self.headless = headless

    def start(self):
        """启动浏览器"""
        self.playwright = sync_playwright().start()

        # 构建启动参数
        launch_options = {
            'headless': self.headless,
            'args': [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        }

        # 如果有代理配置
        if self.proxy:
            launch_options['proxy'] = {
                'server': f'http://{self.proxy}' if not self.proxy.startswith('http') else self.proxy
            }

        self.browser = self.playwright.chromium.launch(**launch_options)

        # 创建浏览器上下文
        context_options = {
            'viewport': {'width': 1920, 'height': 1080},
            'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'locale': 'zh-CN',
            'timezone_id': 'Asia/Shanghai',
        }

        self.context = self.browser.new_context(**context_options)
        self.page = self.context.new_page()

        # 设置超时
        self.page.set_default_timeout(PAGE_LOAD_TIMEOUT)

        # 注入反检测脚本
        self._inject_stealth_scripts()

        return self

    def _inject_stealth_scripts(self):
        """注入反检测脚本"""
        self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['zh-CN', 'zh', 'en']
            });
            window.navigator.chrome = {
                runtime: {}
            };
        """)

    def goto(self, url: str, wait_until: str = 'networkidle'):
        """访问页面"""
        self.page.goto(url, wait_until=wait_until)
        return self

    def wait_for_selector(self, selector: str, timeout: int = None):
        """等待元素出现"""
        self.page.wait_for_selector(selector, timeout=timeout or PAGE_LOAD_TIMEOUT)
        return self

    def click(self, selector: str):
        """点击元素"""
        self.page.click(selector)
        return self

    def fill(self, selector: str, value: str):
        """填写输入框"""
        self.page.fill(selector, value)
        return self

    def type(self, selector: str, text: str, delay: int = 100):
        """模拟输入"""
        self.page.type(selector, text, delay=delay)
        return self

    def scroll_down(self, distance: int = None):
        """滚动页面"""
        if distance is None:
            distance = random.randint(300, 800)
        self.page.evaluate(f'window.scrollBy(0, {distance})')
        time.sleep(random.uniform(0.5, SCROLL_DELAY))
        return self

    def scroll_to_bottom(self, max_scrolls: int = 10):
        """滚动到页面底部"""
        for i in range(max_scrolls):
            self.scroll_down()
            # 检查是否到达底部
            is_bottom = self.page.evaluate('(window.innerHeight + window.scrollY) >= document.body.offsetHeight')
            if is_bottom:
                break
        return self

    def get_cookies(self) -> list:
        """获取Cookies"""
        return self.context.cookies()

    def set_cookies(self, cookies: list):
        """设置Cookies"""
        self.context.add_cookies(cookies)

    def save_cookies(self, path: str):
        """保存Cookies到文件"""
        cookies = self.get_cookies()
        import json
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f)

    def load_cookies(self, path: str):
        """从文件加载Cookies"""
        import json
        with open(path, 'r', encoding='utf-8') as f:
            cookies = json.load(f)
        self.set_cookies(cookies)

    def screenshot(self, path: str):
        """截图"""
        self.page.screenshot(path=path)
        return self

    def get_page_html(self) -> str:
        """获取页面HTML"""
        return self.page.content()

    def evaluate(self, script: str):
        """执行JavaScript"""
        return self.page.evaluate(script)

    def close(self):
        """关闭浏览器"""
        if self.page:
            self.page.close()
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class BrowserPool:
    """浏览器池管理"""

    def __init__(self, size: int = 1):
        self.size = size
        self.browsers = []

    def get_browser(self, proxy: str = None) -> Browser:
        """获取一个浏览器实例"""
        browser = Browser(proxy=proxy)
        browser.start()
        return browser

    def release_browser(self, browser: Browser):
        """释放浏览器实例"""
        browser.close()

    def close_all(self):
        """关闭所有浏览器"""
        for browser in self.browsers:
            browser.close()
        self.browsers.clear()
