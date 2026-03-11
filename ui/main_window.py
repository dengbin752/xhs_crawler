import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from PIL import Image, ImageTk
import threading
import os
from pathlib import Path
from core.browser import Browser
from core.login import Login
from core.search import Search
from core.crawler import Crawler
from core.proxy import ProxyManager
from models.note import Note
from models.comment import Comment
from config.settings import USER_DATA_DIR


class MainWindow:
    """小红书爬虫系统主界面"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("小红书爬虫系统 v1.0")
        self.root.geometry("900x700")

        self.browser = None
        self.is_logged_in = False
        self.is_running = False

        # 初始化界面
        self._init_ui()

        # 加载状态
        self._load_status()

    def _init_ui(self):
        """初始化界面布局"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # ========== 登录区域 ==========
        login_frame = ttk.LabelFrame(main_frame, text="登录管理", padding="10")
        login_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        self.btn_login = ttk.Button(login_frame, text="二维码登录", command=self._do_login)
        self.btn_login.grid(row=0, column=0, padx=5)

        self.btn_load_cookies = ttk.Button(login_frame, text="加载Cookie", command=self._load_cookies)
        self.btn_load_cookies.grid(row=0, column=1, padx=5)

        self.lbl_login_status = tk.Label(login_frame, text="未登录", fg="red")
        self.lbl_login_status.grid(row=0, column=2, padx=10)

        # ========== 搜索区域 ==========
        search_frame = ttk.LabelFrame(main_frame, text="搜索采集", padding="10")
        search_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        # 关键词输入
        ttk.Label(search_frame, text="笔记关键字:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.entry_keyword = ttk.Entry(search_frame, width=30)
        self.entry_keyword.grid(row=0, column=1, padx=5, pady=3)

        # 评论关键字
        ttk.Label(search_frame, text="评论关键字:").grid(row=1, column=0, sticky=tk.W, padx=5)
        self.entry_comment_keyword = ttk.Entry(search_frame, width=30)
        self.entry_comment_keyword.grid(row=1, column=1, padx=5, pady=3)

        # 采集数量
        ttk.Label(search_frame, text="采集数量:").grid(row=2, column=0, sticky=tk.W, padx=5)
        self.spinbox_count = ttk.Spinbox(search_frame, from_=1, to=100, width=28)
        self.spinbox_count.set(20)
        self.spinbox_count.grid(row=2, column=1, padx=5, pady=3)

        # 代理设置
        ttk.Label(search_frame, text="使用代理:").grid(row=3, column=0, sticky=tk.W, padx=5)
        self.var_use_proxy = tk.BooleanVar(value=False)
        self.chk_use_proxy = ttk.Checkbutton(search_frame, variable=self.var_use_proxy)
        self.chk_use_proxy.grid(row=3, column=1, sticky=tk.W, padx=5, pady=3)

        # 开始按钮
        self.btn_start = ttk.Button(search_frame, text="开始采集", command=self._start_crawl)
        self.btn_start.grid(row=4, column=0, padx=5, pady=10)

        self.btn_stop = ttk.Button(search_frame, text="停止采集", command=self._stop_crawl, state=tk.DISABLED)
        self.btn_stop.grid(row=4, column=1, padx=5, pady=10)

        # ========== 日志区域 ==========
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding="10")
        log_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        self.text_log = scrolledtext.ScrolledText(log_frame, height=15, width=100)
        self.text_log.pack(fill=tk.BOTH, expand=True)

        # ========== 数据统计区域 ==========
        stats_frame = ttk.LabelFrame(main_frame, text="数据统计", padding="10")
        stats_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        self.lbl_note_count = tk.Label(stats_frame, text="笔记数: 0")
        self.lbl_note_count.pack(side=tk.LEFT, padx=20)

        self.lbl_comment_count = tk.Label(stats_frame, text="评论数: 0")
        self.lbl_comment_count.pack(side=tk.LEFT, padx=20)

        ttk.Button(stats_frame, text="刷新统计", command=self._refresh_stats).pack(side=tk.LEFT, padx=20)

        # ========== 二维码显示区域 ==========
        self.qrcode_window = None

        # 配置grid权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)

    def _load_status(self):
        """加载状态信息"""
        self._refresh_stats()

    def _refresh_stats(self):
        """刷新统计数据"""
        try:
            note_count = Note.count()
            comment_count = Comment.count()
            self.lbl_note_count.config(text=f"笔记数: {note_count}")
            self.lbl_comment_count.config(text=f"评论数: {comment_count}")
        except Exception as e:
            self._log(f"刷新统计失败: {e}")

    def _log(self, message: str):
        """添加日志"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.text_log.insert(tk.END, f"[{timestamp}] {message}\n")
        self.text_log.see(tk.END)

    def _do_login(self):
        """执行登录"""
        def login_thread():
            try:
                self._log("正在启动浏览器...")
                proxy = None
                if self.var_use_proxy.get():
                    proxy_manager = ProxyManager()
                    proxy = proxy_manager.get_proxy()
                    if proxy:
                        self._log(f"使用代理: {proxy}")

                self.browser = Browser(proxy=proxy, headless=False)
                self.browser.start()

                self._log("请扫描二维码登录...")
                login = Login(self.browser)

                # 显示二维码
                def show_qrcode(path):
                    self.root.after(0, lambda: self._show_qrcode_window(path))

                success = login.login(callback=show_qrcode)

                if success:
                    self.is_logged_in = True
                    self.root.after(0, lambda: self.lbl_login_status.config(text="已登录", fg="green"))
                    self._log("登录成功!")
                else:
                    self._log("登录失败或超时")
                    self.browser.close()

            except Exception as e:
                self._log(f"登录出错: {e}")
                if self.browser:
                    self.browser.close()

        threading.Thread(target=login_thread, daemon=True).start()

    def _show_qrcode_window(self, qrcode_path: str):
        """显示二维码窗口"""
        if self.qrcode_window:
            self.qrcode_window.destroy()

        self.qrcode_window = tk.Toplevel(self.root)
        self.qrcode_window.title("请扫码登录")
        self.qrcode_window.geometry("300x350")

        try:
            img = Image.open(qrcode_path)
            img = img.resize((250, 250))
            photo = ImageTk.PhotoImage(img)

            label = tk.Label(self.qrcode_window, image=photo)
            label.image = photo
            label.pack(pady=20)

            tk.Label(self.qrcode_window, text="请使用小红书APP扫描二维码登录").pack()
        except Exception as e:
            tk.Label(self.qrcode_window, text=f"无法显示二维码: {e}").pack()

    def _load_cookies(self):
        """加载Cookie"""
        if not self.browser:
            messagebox.showwarning("警告", "请先启动浏览器")
            return

        login = Login(self.browser)
        if login.load_cookies():
            self.is_logged_in = True
            self.lbl_login_status.config(text="已登录", fg="green")
            self._log("Cookie加载成功")
        else:
            self._log("Cookie加载失败")

    def _start_crawl(self):
        """开始采集"""
        if not self.is_logged_in:
            messagebox.showwarning("警告", "请先登录")
            return

        keyword = self.entry_keyword.get().strip()
        if not keyword:
            messagebox.showwarning("警告", "请输入搜索关键字")
            return

        comment_keyword = self.entry_comment_keyword.get().strip()
        try:
            max_count = int(self.spinbox_count.get())
        except ValueError:
            max_count = 20

        self.is_running = True
        self.btn_start.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)

        def crawl_thread():
            try:
                search = Search(self.browser)
                crawler = Crawler(self.browser)

                self._log(f"开始搜索关键字: {keyword}")

                # 搜索笔记
                notes = search.search(keyword, max_count=max_count, progress_callback=None)
                self._log(f"找到 {len(notes)} 条笔记")

                # 采集每条笔记
                for i, note in enumerate(notes):
                    if not self.is_running:
                        break

                    self._log(f"正在采集第 {i+1}/{len(notes)} 条笔记: {note.get('title', 'Unknown')}")

                    # 爬取笔记详情和评论
                    note_info = crawler.crawl_note(
                        note['note_id'],
                        note.get('note_url'),
                        comment_keyword
                    )

                    # 保存到数据库
                    crawler.save_note_to_db(note_info)

                    if note_info.get('comments'):
                        crawler.save_comments_to_db(note_info['comments'])

                    self.root.after(0, self._refresh_stats)

                self._log("采集完成!")

            except Exception as e:
                self._log(f"采集出错: {e}")

            finally:
                self.root.after(0, lambda: self.btn_start.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.btn_stop.config(state=tk.DISABLED))
                self.root.after(0, lambda: self._refresh_stats())

        threading.Thread(target=crawl_thread, daemon=True).start()

    def _stop_crawl(self):
        """停止采集"""
        self.is_running = False
        self._log("正在停止采集...")

    def run(self):
        """运行主界面"""
        self.root.mainloop()


def main():
    """主函数"""
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
