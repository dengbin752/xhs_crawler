import time
import json
from pathlib import Path
from core.browser import Browser
from config.settings import XHS_LOGIN_URL, USER_DATA_DIR


class Login:
    """小红书登录模块"""

    def __init__(self, browser: Browser):
        self.browser = browser
        self.page = browser.page
        self.cookies_file = Path(USER_DATA_DIR) / 'cookies.json'

    def login(self, callback=None) -> bool:
        """
        执行登录流程

        Args:
            callback: 用于显示二维码的回调函数，接收二维码图片路径

        Returns:
            bool: 登录是否成功
        """
        self.page.goto(XHS_LOGIN_URL)

        # 等待页面加载完成
        self.page.wait_for_load_state('networkidle')

        # 检查是否已经登录
        if self._check_login_status():
            print("Already logged in")
            return True

        # 点击登录按钮
        try:
            login_btn = self.page.locator('.login-button, .login-btn, [class*="login"]').first
            if login_btn.is_visible():
                login_btn.click()
        except:
            pass

        # 等待二维码出现
        time.sleep(2)

        # 获取二维码
        qrcode_selector = '.qrcode img, .qr-code img, img[class*="qrcode"]'
        try:
            qrcode_element = self.page.query_selector(qrcode_selector)
            if qrcode_element:
                # 保存二维码图片
                qrcode_path = str(Path(USER_DATA_DIR) / 'qrcode.png')
                qrcode_element.screenshot(path=qrcode_path)

                # 调用回调显示二维码
                if callback:
                    callback(qrcode_path)

                # 轮询检查登录状态
                return self._wait_for_login()
        except Exception as e:
            print(f"Failed to get QR code: {e}")

        return False

    def _check_login_status(self) -> bool:
        """检查登录状态"""
        try:
            # 检查是否有用户信息元素
            user_info = self.page.query_selector('.user-info, .avatar, [class*="user"]')
            if user_info and user_info.is_visible():
                return True

            # 检查cookies是否有效
            if self.cookies_file.exists():
                with open(self.cookies_file, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                    if cookies:
                        self.browser.set_cookies(cookies)
                        self.page.goto(XHS_LOGIN_URL)
                        time.sleep(2)
                        return self._check_login_status()

            return False
        except Exception as e:
            print(f"Check login status error: {e}")
            return False

    def _wait_for_login(self, timeout: int = 120) -> bool:
        """等待登录成功"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            time.sleep(2)

            # 检查是否登录成功
            if self._check_login_status():
                # 保存cookies
                self._save_cookies()
                return True

            # 检查是否有验证码
            try:
                verify_code = self.page.query_selector('.verify-code, [class*="verify"]')
                if verify_code and verify_code.is_visible():
                    print("Verification code required")
                    return False
            except:
                pass

        print("Login timeout")
        return False

    def _save_cookies(self):
        """保存登录Cookies"""
        self.cookies_file.parent.mkdir(parents=True, exist_ok=True)
        cookies = self.browser.get_cookies()
        with open(self.cookies_file, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False)

    def load_cookies(self) -> bool:
        """加载已保存的Cookies"""
        if self.cookies_file.exists():
            try:
                with open(self.cookies_file, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                self.browser.set_cookies(cookies)
                return True
            except Exception as e:
                print(f"Failed to load cookies: {e}")
        return False
