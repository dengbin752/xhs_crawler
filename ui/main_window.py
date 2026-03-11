#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书爬虫系统 - 桌面应用
使用 Playwright 浏览器窗口
"""

import sys
import os
import json
import time
import threading
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit,
    QGroupBox, QFormLayout, QCheckBox, QMessageBox, QStatusBar
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QTimer
from PyQt5.QtGui import QFont
import sip

# 修复QTextCursor跨线程问题
sip.setapi('QTextCursor', 2)

# 配置路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import XHS_BASE_URL
from models.note import Note
from models.comment import Comment


class CrawlerSignal(QObject):
    """爬虫信号"""
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(object)
    finished_signal = pyqtSignal()
    error_signal = pyqtSignal(str)
    start_crawl_signal = pyqtSignal()


class XHSCrawlerApp(QMainWindow):
    """小红书爬虫桌面应用"""

    def __init__(self):
        super().__init__()
        self.playwright = None
        self.browser = None
        self.page = None
        self.is_running = False
        self.is_logged_in = False
        self.keyword_queue = []
        self.current_keyword_index = 0
        self.max_count = 20
        self.comment_keywords = []

        # 采集统计
        self.stats = {
            'current_keyword': '',
            'note_count': 0,
            'page_count': 0,
            'comment_count': 0,
            'total_notes': 0,
            'total_comments': 0
        }

        self.signals = CrawlerSignal()
        self.signals.log_signal.connect(self.append_log, Qt.QueuedConnection)
        self.signals.progress_signal.connect(self.update_progress, Qt.QueuedConnection)
        self.signals.finished_signal.connect(self.crawl_finished, Qt.QueuedConnection)
        self.signals.error_signal.connect(self.show_error, Qt.QueuedConnection)
        self.signals.start_crawl_signal.connect(self._do_crawl, Qt.QueuedConnection)

        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle('小红书爬虫系统 v1.0')
        self.setGeometry(100, 100, 1000, 800)

        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # 登录区域
        login_group = QGroupBox('登录管理')
        login_layout = QHBoxLayout()

        self.btn_login = QPushButton('启动浏览器并登录')
        self.btn_login.clicked.connect(self.do_login)
        login_layout.addWidget(self.btn_login)

        self.lbl_login_status = QLabel('未启动')
        self.lbl_login_status.setStyleSheet('color: red; font-weight: bold; font-size: 14px;')
        login_layout.addWidget(self.lbl_login_status)
        login_layout.addStretch()

        login_group.setLayout(login_layout)
        layout.addWidget(login_group)

        # 采集设置
        settings_group = QGroupBox('采集设置')
        settings_layout = QFormLayout()

        self.entry_keywords = QLineEdit()
        self.entry_keywords.setPlaceholderText('多个关键字用逗号分隔，如: 美食,旅游,美妆')
        settings_layout.addRow('笔记关键字:', self.entry_keywords)

        self.entry_comment_keywords = QLineEdit()
        self.entry_comment_keywords.setPlaceholderText('多个关键字用逗号分隔，如: 攻略,推荐')
        settings_layout.addRow('评论关键字:', self.entry_comment_keywords)

        self.spinbox_count = QLineEdit('20')
        settings_layout.addRow('采集数量:', self.spinbox_count)

        self.chk_proxy = QCheckBox('使用代理IP')
        settings_layout.addRow('', self.chk_proxy)

        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)

        # 按钮
        button_layout = QHBoxLayout()

        self.btn_start = QPushButton('开始采集')
        self.btn_start.clicked.connect(self.start_crawl)
        self.btn_start.setEnabled(False)
        self.btn_start.setStyleSheet('background-color: #4CAF50; color: white; padding: 12px; font-size: 14px; font-weight: bold;')
        button_layout.addWidget(self.btn_start)

        self.btn_stop = QPushButton('停止采集')
        self.btn_stop.clicked.connect(self.stop_crawl)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet('background-color: #f44336; color: white; padding: 12px; font-size: 14px;')
        button_layout.addWidget(self.btn_stop)

        layout.addLayout(button_layout)

        # 统计
        stats_group = QGroupBox('采集统计')
        stats_layout = QFormLayout()

        self.lbl_current_keyword = QLabel('等待中...')
        stats_layout.addRow('当前关键字:', self.lbl_current_keyword)

        self.lbl_note_count = QLabel('0')
        stats_layout.addRow('笔记数量:', self.lbl_note_count)

        self.lbl_page_count = QLabel('0')
        stats_layout.addRow('页数:', self.lbl_page_count)

        self.lbl_comment_count = QLabel('0')
        stats_layout.addRow('评论数量:', self.lbl_comment_count)

        self.lbl_total_notes = QLabel('总计笔记: 0')
        self.lbl_total_notes.setStyleSheet('font-weight: bold; color: #1976D2;')
        stats_layout.addRow('', self.lbl_total_notes)

        self.lbl_total_comments = QLabel('总计评论: 0')
        self.lbl_total_comments.setStyleSheet('font-weight: bold; color: #388E3C;')
        stats_layout.addRow('', self.lbl_total_comments)

        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)

        # 日志
        log_group = QGroupBox('运行日志')
        log_layout = QVBoxLayout()

        self.text_log = QTextEdit()
        self.text_log.setReadOnly(True)
        self.text_log.setMaximumHeight(200)
        log_layout.addWidget(self.text_log)

        log_group.setLayout(log_layout)
        layout.addWidget(log_group)

        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage('就绪 - 请先点击"启动浏览器并登录"')

    def append_log(self, message):
        """添加日志"""
        timestamp = time.strftime('%H:%M:%S')
        try:
            self.text_log.append(f'[{timestamp}] {message}')
            self.text_log.verticalScrollBar().setValue(self.text_log.verticalScrollBar().maximum())
        except:
            pass

    def update_progress(self, stats):
        """更新进度"""
        if isinstance(stats, dict):
            self.lbl_current_keyword.setText(stats.get('current_keyword', ''))
            self.lbl_note_count.setText(str(stats.get('note_count', 0)))
            self.lbl_page_count.setText(str(stats.get('page_count', 0)))
            self.lbl_comment_count.setText(str(stats.get('comment_count', 0)))
            self.lbl_total_notes.setText(f'总计笔记: {stats.get("total_notes", 0)}')
            self.lbl_total_comments.setText(f'总计评论: {stats.get("total_comments", 0)}')

    def show_error(self, message):
        """显示错误"""
        QMessageBox.critical(self, '错误', message)

    def crawl_finished(self):
        """采集完成"""
        self.is_running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.status_bar.showMessage('采集完成')

        # 清理采集线程中的Playwright资源（忽略线程相关的错误）
        try:
            if hasattr(self, '_crawl_page'):
                try:
                    del self._crawl_page
                except:
                    pass
            if hasattr(self, '_crawl_context'):
                try:
                    self._crawl_context.close()
                except:
                    pass
                try:
                    del self._crawl_context
                except:
                    pass
            if hasattr(self, '_crawl_browser'):
                try:
                    self._crawl_browser.close()
                except:
                    pass
                try:
                    del self._crawl_browser
                except:
                    pass
            if hasattr(self, '_crawl_playwright'):
                try:
                    self._crawl_playwright.stop()
                except:
                    pass
                try:
                    del self._crawl_playwright
                except:
                    pass
        except Exception as e:
            pass  # 忽略清理错误

        self.append_log('=' * 50)
        self.append_log('采集完成!')
        self.append_log(f'总计采集笔记: {self.stats["total_notes"]}')
        self.append_log(f'总计采集评论: {self.stats["total_comments"]}')
        self.append_log('=' * 50)

    def do_login(self):
        """启动浏览器登录"""
        self.append_log('正在启动浏览器...')
        self.status_bar.showMessage('正在启动浏览器...')

        def login_thread():
            try:
                from playwright.sync_api import sync_playwright

                self.playwright = sync_playwright().start()
                self.browser = self.playwright.chromium.launch(
                    headless=False,
                    args=['--disable-blink-features=AutomationControlled', '--start-maximized']
                )
                self.page = self.browser.new_page(
                    viewport={'width': 1920, 'height': 1080}
                )

                # 注入反检测
                self.page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                """)

                # 访问小红书
                self.page.goto(XHS_BASE_URL)
                self.append_log('请扫码登录...')
                self.status_bar.showMessage('请扫码登录')

                # 显示登录提示 - 3秒后自动消失
                self.page.evaluate("""
                    var existingTip = document.querySelector('.xhs-login-tip');
                    if (existingTip) existingTip.remove();

                    var tip = document.createElement('div');
                    tip.className = 'xhs-login-tip';
                    tip.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.85);color:white;display:flex;justify-content:center;align-items:center;font-size:28px;z-index:999999;flex-direction:column;';
                    tip.innerHTML = '<div style="margin-bottom:20px;">请使用小红书APP扫码登录</div><div style="font-size:18px;color:#aaa;">3秒后蒙版自动消失</div>';
                    document.body.appendChild(tip);

                    // 3秒后自动移除蒙版
                    setTimeout(function() {
                        var el = document.querySelector('.xhs-login-tip');
                        if (el) el.remove();
                    }, 3000);
                """)

                # 等待登录成功 - 使用轮询检测
                login_success = False
                current_url = self.page.url

                # 先等待一下让用户扫码
                for i in range(25):
                    time.sleep(1)
                    current_url = self.page.url
                    if 'user/profile' in current_url or 'home' in current_url:
                        login_success = True
                        break

                # 如果URL还是登录页，检查是否有用户信息
                if not login_success:
                    try:
                        user_info = self.page.evaluate("""
                            document.querySelector('.user-name, .avatar, [class*="user"]') !== null ||
                            document.querySelector('[class*="logged"]') !== null
                        """)
                        if user_info:
                            login_success = True
                    except:
                        pass

                time.sleep(1)

                # 立即移除登录蒙版
                try:
                    self.page.evaluate("""
                        // 移除登录提示蒙版
                        const tips = document.querySelectorAll('.xhs-login-tip');
                        tips.forEach(tip => tip.remove());

                        // 尝试移除其他可能的登录提示
                        const overlays = document.querySelectorAll('[style*="z-index:99999"], [style*="z-index: 99999"]');
                        overlays.forEach(el => {
                            if (el.innerText.includes('扫码') || el.innerText.includes('登录')) {
                                el.remove();
                            }
                        });
                    """)
                except:
                    pass

                if login_success:
                    self.append_log('登录成功!')

                    # 保存cookies
                    cookies = self.page.context.cookies()
                    cookies_file = Path('browser_data/cookies.json')
                    cookies_file.parent.mkdir(parents=True, exist_ok=True)
                    with open(cookies_file, 'w') as f:
                        json.dump(cookies, f)

                    self.is_logged_in = True

                    # 刷新页面到首页
                    self.page.goto('https://www.xiaohongshu.com/')
                    time.sleep(2)

                    # 更新UI状态 - 使用信号
                    self.lbl_login_status.setText('已登录')
                    self.lbl_login_status.setStyleSheet('color: green; font-weight: bold; font-size: 14px;')
                    self.btn_start.setEnabled(True)
                    self.status_bar.showMessage('已登录 - 可以开始采集')
                    self.btn_start.setEnabled(True)
                    self.status_bar.showMessage('已登录 - 可以开始采集')
                else:
                    self.append_log('登录超时，请重试')

            except Exception as e:
                error_msg = f'启动失败: {str(e)}'
                self.append_log(error_msg)
                self.signals.error_signal.emit(error_msg)

        threading.Thread(target=login_thread, daemon=True).start()

    def start_crawl(self):
        """开始采集"""
        keywords = self.entry_keywords.text().strip()
        if not keywords:
            QMessageBox.warning(self, '警告', '请输入笔记关键字')
            return

        if not self.is_logged_in or not self.page:
            QMessageBox.warning(self, '警告', '请先点击"启动浏览器并登录"')
            return

        # 解析关键字
        self.keyword_queue = [k.strip() for k in keywords.split(',') if k.strip()]
        comment_keywords_str = self.entry_comment_keywords.text().strip()
        self.comment_keywords = [k.strip() for k in comment_keywords_str.split(',') if k.strip()] if comment_keywords_str else []

        try:
            self.max_count = int(self.spinbox_count.text())
        except ValueError:
            self.max_count = 20

        self.is_running = True
        self.current_keyword_index = 0
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)

        # 重置统计
        self.stats = {
            'current_keyword': '',
            'note_count': 0,
            'page_count': 0,
            'comment_count': 0,
            'total_notes': 0,
            'total_comments': 0
        }
        self.signals.progress_signal.emit(self.stats)

        # 使用QTimer延迟触发采集，确保在主线程中执行
        QTimer.singleShot(100, self._do_crawl)

    def _do_crawl(self):
        """执行采集任务"""
        # 在独立线程中执行采集
        crawl_thread = threading.Thread(target=self._crawl_worker, daemon=True)
        crawl_thread.start()

    def _crawl_worker(self):
        """采集工作线程 - 创建独立的Playwright实例"""
        try:
            from playwright.sync_api import sync_playwright

            # 创建新的Playwright实例
            pw = sync_playwright().start()
            browser = pw.chromium.launch(
                headless=False,
                args=['--disable-blink-features=AutomationControlled', '--start-maximized']
            )

            # 加载cookies
            cookies_file = Path('browser_data/cookies.json')
            if cookies_file.exists():
                with open(cookies_file, 'r') as f:
                    cookies = json.load(f)
            else:
                cookies = []

            # 创建context并设置cookies
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080}
            )
            if cookies:
                context.add_cookies(cookies)

            page = context.new_page()

            # 注入反检测
            page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            # 保存引用以便其他方法使用
            self._crawl_page = page
            self._crawl_browser = browser
            self._crawl_playwright = pw
            self._crawl_context = context

            self.append_log('开始采集...')

            # 开始采集第一个关键字
            self._crawl_next_keyword_internal(page)

        except Exception as e:
            error_msg = f'采集失败: {str(e)}'
            self.append_log(error_msg)
            self.signals.error_signal.emit(error_msg)
            self.is_running = False
            self.signals.finished_signal.emit()

    def _crawl_next_keyword_internal(self, page):
        """内部方法：采集下一个关键字"""
        if not self.is_running or self.current_keyword_index >= len(self.keyword_queue):
            # 采集完成
            self.append_log('=' * 50)
            self.append_log('采集完成!')
            self.append_log(f'总计采集笔记: {self.stats["total_notes"]}')
            self.append_log(f'总计采集评论: {self.stats["total_comments"]}')
            self.signals.finished_signal.emit()
            return

        keyword = self.keyword_queue[self.current_keyword_index]
        self.stats['current_keyword'] = keyword
        self.stats['note_count'] = 0
        self.stats['page_count'] = 0
        self.stats['comment_count'] = 0
        self.signals.progress_signal.emit(self.stats)

        self.append_log('=' * 50)
        self.append_log(f'开始搜索关键字 [{self.current_keyword_index+1}/{len(self.keyword_queue)}]: {keyword}')
        self.status_bar.showMessage(f'正在搜索: {keyword}')

        # 搜索
        try:
            search_url = f'https://www.xiaohongshu.com/search_result?keyword={keyword}&type=51'
            page.goto(search_url)
            time.sleep(3)

            # 滚动加载
            for scroll_idx in range(10):
                if not self.is_running:
                    break
                self.stats['page_count'] += 1
                self.signals.progress_signal.emit(self.stats)
                page.evaluate('window.scrollBy(0, 800)')
                time.sleep(1.5)

            # 提取笔记 - 使用JavaScript直接获取页面中所有笔记链接
            try:
                # 先滚动页面让更多内容加载
                for _ in range(3):
                    page.evaluate('window.scrollBy(0, 500)')
                    time.sleep(0.5)

                # 获取前5个链接用于调试
                note_links_debug = page.evaluate("""
                    () => {
                        const links = [];
                        // 尝试多种选择器
                        const selectors = [
                            'a[href*="/explore/"]',
                            '.note-item a[href*="explore"]',
                            '.feed-item a[href*="explore"]',
                            '[class*="card"] a[href*="explore"]'
                        ];
                        
                        for (const sel of selectors) {
                            const as = document.querySelectorAll(sel);
                            as.forEach(a => {
                                let href = a.href;
                                // 只获取笔记详情页链接
                                if (href && href.indexOf('/explore/') > -1) {
                                    const noteId = href.split('/explore/')[1].split('?')[0];
                                    if (noteId && noteId.length > 5 && links.indexOf(href) === -1) {
                                        links.push(href);
                                    }
                                }
                            });
                            if (links.length >= 5) break;
                        }
                        return {
                            total: links.length,
                            sample: links.slice(0, 5)
                        };
                    }
                """)
                self.append_log(f'找到 {note_links_debug["total"]} 个笔记链接')
                self.append_log(f'示例链接: {note_links_debug["sample"]}')

                # 获取所有链接
                note_links = page.evaluate("""
                    () => {
                        const links = [];
                        const selectors = [
                            'a[href*="/explore/"]',
                            '.note-item a[href*="explore"]',
                            '.feed-item a[href*="explore"]',
                            '[class*="card"] a[href*="explore"]'
                        ];
                        
                        for (const sel of selectors) {
                            const as = document.querySelectorAll(sel);
                            as.forEach(a => {
                                let href = a.href;
                                if (href && href.indexOf('/explore/') > -1) {
                                    const noteId = href.split('/explore/')[1].split('?')[0];
                                    if (noteId && noteId.length > 5 && links.indexOf(href) === -1) {
                                        links.push(href);
                                    }
                                }
                            });
                        }
                        return links;
                    }
                """)
            except Exception as e:
                note_links = []
                self.append_log(f'提取链接失败: {str(e)[:50]}')

            if len(note_links) == 0:
                self.append_log('未找到任何笔记链接，请检查页面是否正常加载')
                self._move_to_next_keyword_internal(page)
                return

            # 直接使用链接列表采集
            self._crawl_by_links_internal(page, note_links, 0)

        except Exception as e:
            self.append_log(f'搜索失败: {str(e)}')
            self._move_to_next_keyword_internal(page)

    def _crawl_note_internal(self, page, index, notes):
        """内部方法：采集单条笔记"""
        if not self.is_running or index >= len(notes) or index >= self.max_count:
            self._move_to_next_keyword_internal(page)
            return

        self.stats['note_count'] = index + 1
        self.signals.progress_signal.emit(self.stats)

        try:
            # 尝试多种选择器来获取笔记链接
            note_id = None
            title = ''

            # 方法1: 从href属性中提取
            try:
                # 尝试查找包含笔记链接的元素
                link = notes[index].query_selector('a[href*="explore"]')
                if link:
                    href = link.get_attribute('href')
                    if href:
                        import re
                        match = re.search(r'/explore/([a-zA-Z0-9]+)', href)
                        if match:
                            note_id = match.group(1)
            except:
                pass

            # 方法2: 从data-id属性中提取
            if not note_id:
                try:
                    note_id = notes[index].get_attribute('data-id')
                except:
                    pass

            # 方法3: 从元素ID中提取
            if not note_id:
                try:
                    elem_id = notes[index].get_attribute('id')
                    if elem_id:
                        import re
                        match = re.search(r'([a-zA-Z0-9]{10,})', elem_id)
                        if match:
                            note_id = match.group(1)
                except:
                    pass

            # 方法4: 尝试获取整个HTML来解析
            if not note_id:
                try:
                    html = notes[index].inner_html()
                    import re
                    match = re.search(r'/explore/([a-zA-Z0-9]+)', html)
                    if match:
                        note_id = match.group(1)
                except:
                    pass

            if not note_id:
                self.append_log(f'    第 {index+1} 条: 无法获取笔记ID，跳过')
                self._crawl_note_internal(page, index + 1, notes)
                return

            # 获取标题
            try:
                title_elem = notes[index].query_selector('.title, .note-title, .content, [class*="title"]')
                if title_elem:
                    title = title_elem.inner_text().strip()[:50]
            except:
                title = ''

            self.append_log(f'  采集第 {index+1}/{len(notes)} 条: {note_id} - {title}...')

            # 访问笔记
            note_url = f'https://www.xiaohongshu.com/explore/{note_id}'
            page.goto(note_url)
            time.sleep(2)

            # 提取笔记
            note_info = self._extract_note_info_internal(page, note_id)
            comments = self._extract_comments_internal(page, note_id)

            # 过滤评论
            if self.comment_keywords:
                comments = [c for c in comments if any(kw in c.get('content', '') for kw in self.comment_keywords)]

            # 保存
            if note_info:
                try:
                    Note.insert(note_info)
                    self.append_log(f'    笔记已保存')
                except Exception as e:
                    self.append_log(f'    保存笔记失败: {str(e)[:30]}')

            if comments:
                try:
                    Comment.insert_many(comments)
                except Exception as e:
                    self.append_log(f'    保存评论失败: {str(e)[:30]}')

            self.stats['comment_count'] = len(comments)
            self.stats['total_comments'] += len(comments)
            self.stats['total_notes'] += 1
            self.signals.progress_signal.emit(self.stats)

            if comments:
                self.append_log(f'    采集到 {len(comments)} 条评论')

        except Exception as e:
            self.append_log(f'    失败: {str(e)[:80]}')

        self._crawl_note_internal(page, index + 1, notes)

    def _crawl_by_links_internal(self, page, note_links, index):
        """内部方法：通过链接列表采集笔记"""
        if not self.is_running or index >= len(note_links) or index >= self.max_count:
            self._move_to_next_keyword_internal(page)
            return

        self.stats['note_count'] = index + 1
        self.signals.progress_signal.emit(self.stats)

        try:
            href = note_links[index]
            import re
            match = re.search(r'/explore/([a-zA-Z0-9]+)', href)
            if not match:
                self.append_log(f'    第 {index+1} 条: 无法解析链接，跳过')
                self._crawl_by_links_internal(page, note_links, index + 1)
                return

            note_id = match.group(1)
            self.append_log(f'  采集第 {index+1}/{len(note_links)} 条: {note_id}...')

            # 尝试点击链接而不是导航
            try:
                # 先找到对应的链接元素并点击
                clicked = False
                try:
                    # 尝试通过JavaScript点击
                    page.evaluate(f'''
                        () => {{
                            const links = document.querySelectorAll('a[href*="/explore/{note_id}"]');
                            if (links.length > 0) {{
                                links[0].click();
                                return true;
                            }}
                            return false;
                        }}
                    ''')
                    clicked = True
                except:
                    pass

                if not clicked:
                    # 如果点击失败，直接导航
                    page.goto(href, timeout=30000)

                time.sleep(3)

                # 提取笔记
                note_info = None
                comments = []

                try:
                    note_info = self._extract_note_info_internal(page, note_id)
                except Exception as e:
                    self.append_log(f'    提取笔记失败: {str(e)[:30]}')

                try:
                    comments = self._extract_comments_internal(page, note_id)
                except Exception as e:
                    self.append_log(f'    提取评论失败: {str(e)[:30]}')

                if note_info or len(comments) > 0:
                    self.append_log(f'    成功提取数据')

            except Exception as e:
                self.append_log(f'    访问失败: {str(e)[:50]}')

            # 过滤评论
            if self.comment_keywords and comments:
                comments = [c for c in comments if any(kw in c.get('content', '') for kw in self.comment_keywords)]

            # 保存
            if note_info:
                try:
                    Note.insert(note_info)
                    self.append_log(f'    笔记已保存')
                except Exception as e:
                    self.append_log(f'    保存笔记失败: {str(e)[:30]}')

            if comments:
                try:
                    Comment.insert_many(comments)
                except Exception as e:
                    self.append_log(f'    保存评论失败: {str(e)[:30]}')

            self.stats['comment_count'] = len(comments)
            self.stats['total_comments'] += len(comments)
            self.stats['total_notes'] += 1
            self.signals.progress_signal.emit(self.stats)

            if comments:
                self.append_log(f'    采集到 {len(comments)} 条评论')
            elif note_info:
                self.append_log(f'    笔记已保存(无评论)')
            else:
                self.append_log(f'    未能提取任何内容')

        except Exception as e:
            self.append_log(f'    失败: {str(e)[:80]}')

        # 继续采集下一条
        try:
            self._crawl_by_links_internal(page, note_links, index + 1)
        except Exception as e:
            self.append_log(f'    继续采集失败: {str(e)[:50]}')
            self.signals.finished_signal.emit()

    def _extract_note_info_internal(self, page, note_id):
        """内部方法：提取笔记"""
        try:
            info = {
                'note_id': note_id,
                'title': '',
                'content': '',
                'author_id': '',
                'author_name': '',
                'likes': 0,
                'collects': 0,
                'comments_count': 0,
                'shares': 0,
                'tags': '',
                'cover_url': '',
                'note_url': page.url,
                'created_at': None
            }

            try:
                t = page.query_selector('.title, .note-title')
                if t: info['title'] = t.inner_text().strip()
            except: pass

            try:
                c = page.query_selector('.content, .desc')
                if c: info['content'] = c.inner_text().strip()
            except: pass

            try:
                a = page.query_selector('.author-name, .user-name')
                if a: info['author_name'] = a.inner_text().strip()
            except: pass

            return info
        except:
            return None

    def _extract_comments_internal(self, page, note_id):
        """内部方法：提取评论"""
        comments = []
        try:
            try:
                ct = page.query_selector('.comment-tab, [class*="comment"]')
                if ct:
                    ct.click()
                    time.sleep(2)
            except: pass

            for _ in range(3):
                page.evaluate('window.scrollBy(0, 300)')
                time.sleep(1)

            items = page.query_selector_all('.comment-item, .comment-li')

            for item in items:
                try:
                    ce = item.query_selector('.content, .text')
                    if not ce: continue

                    comments.append({
                        'comment_id': str(hash(ce.inner_text()))[:20],
                        'note_id': note_id,
                        'user_id': '',
                        'user_name': '',
                        'content': ce.inner_text().strip(),
                        'likes': 0,
                        'created_at': None
                    })
                except: continue
        except: pass
        return comments

    def _move_to_next_keyword_internal(self, page):
        """内部方法：下一个关键字"""
        self.append_log(f'关键字 "{self.keyword_queue[self.current_keyword_index]}" 完成')
        self.current_keyword_index += 1
        self._crawl_next_keyword_internal(page)

    def crawl_next_keyword(self):
        """采集下一个关键字"""
        if not self.is_running or self.current_keyword_index >= len(self.keyword_queue):
            self.signals.finished_signal.emit()
            return

        keyword = self.keyword_queue[self.current_keyword_index]
        self.stats['current_keyword'] = keyword
        self.stats['note_count'] = 0
        self.stats['page_count'] = 0
        self.stats['comment_count'] = 0
        self.signals.progress_signal.emit(self.stats)

        self.append_log('=' * 50)
        self.append_log(f'开始搜索关键字 [{self.current_keyword_index+1}/{len(self.keyword_queue)}]: {keyword}')
        self.status_bar.showMessage(f'正在搜索: {keyword}')

        # 搜索
        search_url = f'https://www.xiaohongshu.com/search_result?keyword={keyword}&type=51'
        self.page.goto(search_url)
        time.sleep(3)

        # 滚动加载
        for scroll_idx in range(10):
            if not self.is_running:
                break
            self.stats['page_count'] += 1
            self.signals.progress_signal.emit(self.stats)
            self.page.evaluate('window.scrollBy(0, 800)')
            time.sleep(1.5)

        # 提取笔记
        try:
            notes = self.page.query_selector_all('.note-item, .feed-item, [class*="note-card"]')
        except:
            notes = []

        self.append_log(f'找到 {len(notes)} 条笔记')

        # 采集
        self.crawl_note(0, notes)

    def crawl_note(self, index, notes):
        """采集单条笔记"""
        if not self.is_running or index >= len(notes) or index >= self.max_count:
            self.move_to_next_keyword()
            return

        self.stats['note_count'] = index + 1
        self.signals.progress_signal.emit(self.stats)

        try:
            link = notes[index].query_selector('a[href*="xianhongshu.com/explore"]')
            if not link:
                self.crawl_note(index + 1, notes)
                return

            href = link.get_attribute('href')
            if not href:
                self.crawl_note(index + 1, notes)
                return

            import re
            match = re.search(r'/explore/([a-zA-Z0-9]+)', href)
            if not match:
                self.crawl_note(index + 1, notes)
                return

            note_id = match.group(1)

            # 标题
            title_elem = notes[index].query_selector('.title, .note-title')
            title = title_elem.inner_text().strip()[:50] if title_elem else ''

            self.append_log(f'  采集第 {index+1}/{len(notes)} 条: {title}...')

            # 访问笔记
            note_url = f'https://www.xiaohongshu.com/explore/{note_id}'
            self.page.goto(note_url)
            time.sleep(2)

            # 提取笔记
            note_info = self.extract_note_info(note_id)
            comments = self.extract_comments(note_id)

            # 过滤评论
            if self.comment_keywords:
                comments = [c for c in comments if any(kw in c.get('content', '') for kw in self.comment_keywords)]

            # 保存
            if note_info:
                Note.insert(note_info)
            if comments:
                Comment.insert_many(comments)

            self.stats['comment_count'] = len(comments)
            self.stats['total_comments'] += len(comments)
            self.stats['total_notes'] += 1
            self.signals.progress_signal.emit(self.stats)

            if comments:
                self.append_log(f'    采集到 {len(comments)} 条评论')

        except Exception as e:
            self.append_log(f'    失败: {str(e)[:50]}')

        self.crawl_note(index + 1, notes)

    def extract_note_info(self, note_id):
        """提取笔记"""
        try:
            info = {
                'note_id': note_id,
                'title': '',
                'content': '',
                'author_id': '',
                'author_name': '',
                'likes': 0,
                'collects': 0,
                'comments_count': 0,
                'shares': 0,
                'tags': '',
                'cover_url': '',
                'note_url': self.page.url,
                'created_at': None
            }

            try:
                t = self.page.query_selector('.title, .note-title')
                if t: info['title'] = t.inner_text().strip()
            except: pass

            try:
                c = self.page.query_selector('.content, .desc')
                if c: info['content'] = c.inner_text().strip()
            except: pass

            try:
                a = self.page.query_selector('.author-name, .user-name')
                if a: info['author_name'] = a.inner_text().strip()
            except: pass

            return info
        except:
            return None

    def extract_comments(self, note_id):
        """提取评论"""
        comments = []
        try:
            try:
                ct = self.page.query_selector('.comment-tab, [class*="comment"]')
                if ct:
                    ct.click()
                    time.sleep(2)
            except: pass

            for _ in range(3):
                self.page.evaluate('window.scrollBy(0, 300)')
                time.sleep(1)

            items = self.page.query_selector_all('.comment-item, .comment-li')

            for item in items:
                try:
                    ce = item.query_selector('.content, .text')
                    if not ce: continue

                    comments.append({
                        'comment_id': str(hash(ce.inner_text()))[:20],
                        'note_id': note_id,
                        'user_id': '',
                        'user_name': '',
                        'content': ce.inner_text().strip(),
                        'likes': 0,
                        'created_at': None
                    })
                except: continue
        except: pass
        return comments

    def move_to_next_keyword(self):
        """下一个关键字"""
        self.append_log(f'关键字 "{self.keyword_queue[self.current_keyword_index]}" 完成')
        self.current_keyword_index += 1
        self.crawl_next_keyword()

    def stop_crawl(self):
        """停止"""
        self.is_running = False
        self.append_log('正在停止...')
        self.status_bar.showMessage('已停止')

        # 清理采集线程的资源（忽略线程相关的错误）
        try:
            if hasattr(self, '_crawl_page'):
                try:
                    del self._crawl_page
                except:
                    pass
            if hasattr(self, '_crawl_context'):
                try:
                    self._crawl_context.close()
                except:
                    pass
                try:
                    del self._crawl_context
                except:
                    pass
            if hasattr(self, '_crawl_browser'):
                try:
                    self._crawl_browser.close()
                except:
                    pass
                try:
                    del self._crawl_browser
                except:
                    pass
            if hasattr(self, '_crawl_playwright'):
                try:
                    self._crawl_playwright.stop()
                except:
                    pass
                try:
                    del self._crawl_playwright
                except:
                    pass
        except:
            pass

        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)

    def closeEvent(self, event):
        """关闭"""
        if self.is_running:
            reply = QMessageBox.question(self, '确认', '确定退出?', QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.No:
                event.ignore()
                return

        self.is_running = False

        # 清理登录浏览器的资源
        if self.browser:
            try:
                self.browser.close()
            except:
                pass
        if self.playwright:
            try:
                self.playwright.stop()
            except:
                pass

        # 清理采集线程的资源（忽略线程相关的错误）
        try:
            if hasattr(self, '_crawl_page'):
                try:
                    del self._crawl_page
                except:
                    pass
            if hasattr(self, '_crawl_context'):
                try:
                    self._crawl_context.close()
                except:
                    pass
            if hasattr(self, '_crawl_browser'):
                try:
                    self._crawl_browser.close()
                except:
                    pass
            if hasattr(self, '_crawl_playwright'):
                try:
                    self._crawl_playwright.stop()
                except:
                    pass
        except:
            pass

        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('小红书爬虫')
    app.setStyle('Fusion')
    window = XHSCrawlerApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
