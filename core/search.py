import time
import random
from core.browser import Browser
from config.settings import XHS_SEARCH_URL, SCROLL_DELAY, MAX_NOTES_PER_SEARCH


class Search:
    """小红书搜索模块"""

    def __init__(self, browser: Browser):
        self.browser = browser
        self.page = browser.page

    def search(self, keyword: str, max_notes: int = MAX_NOTES_PER_SEARCH,
               progress_callback=None) -> list:
        """
        搜索笔记

        Args:
            keyword: 搜索关键词
            max_notes: 最大采集笔记数
            progress_callback: 进度回调函数

        Returns:
            list: 笔记信息列表
        """
        # 构建搜索URL
        search_url = f"{XHS_SEARCH_URL}?keyword={keyword}&type=51"
        self.page.goto(search_url)
        self.page.wait_for_load_state('networkidle')

        # 等待搜索结果加载
        time.sleep(3)

        notes = []
        scroll_count = 0

        while len(notes) < max_notes:
            # 提取当前页面的笔记
            current_notes = self._extract_notes_from_page()
            new_notes = [n for n in current_notes if n['note_id'] not in [x['note_id'] for x in notes]]
            notes.extend(new_notes)

            # 更新进度
            if progress_callback:
                progress_callback(len(notes), max_notes)

            # 如果已经采集够数量，退出循环
            if len(notes) >= max_notes:
                break

            # 滚动加载更多
            scroll_count += 1
            self._scroll_to_load_more()

            # 防止过度滚动
            if scroll_count > 20:
                break

            time.sleep(random.uniform(1, SCROLL_DELAY))

        return notes[:max_notes]

    def _extract_notes_from_page(self) -> list:
        """从当前页面提取笔记信息"""
        notes = []

        try:
            # 小红书搜索结果容器选择器可能需要根据实际情况调整
            note_cards = self.page.query_selector_all('.note-card, .feed-item, [class*="note-item"]')

            for card in note_cards:
                try:
                    note_info = self._parse_note_card(card)
                    if note_info:
                        notes.append(note_info)
                except Exception as e:
                    print(f"Parse note card error: {e}")
                    continue
        except Exception as e:
            print(f"Extract notes error: {e}")

        return notes

    def _parse_note_card(self, card) -> dict:
        """解析笔记卡片"""
        try:
            note_id = ''
            title = ''
            author_name = ''
            cover_url = ''

            # 尝试获取笔记链接
            link = card.query_selector('a[href*="xianhongshu"]')
            if link:
                href = link.get_attribute('href')
                if href:
                    # 从URL中提取note_id
                    import re
                    match = re.search(r'/explore/([a-zA-Z0-9]+)', href)
                    if match:
                        note_id = match.group(1)

            # 获取标题
            title_elem = card.query_selector('.title, .note-title, [class*="title"]')
            if title_elem:
                title = title_elem.inner_text()

            # 获取作者
            author_elem = card.query_selector('.author, .user-name, [class*="author"]')
            if author_elem:
                author_name = author_elem.inner_text()

            # 获取封面图
            cover = card.query_selector('img')
            if cover:
                cover_url = cover.get_attribute('src') or cover.get_attribute('data-src') or ''

            if note_id:
                return {
                    'note_id': note_id,
                    'title': title,
                    'author_name': author_name,
                    'cover_url': cover_url,
                    'note_url': f'https://www.xiaohongshu.com/explore/{note_id}'
                }
        except Exception as e:
            print(f"Parse card error: {e}")

        return None

    def _scroll_to_load_more(self):
        """滚动加载更多"""
        # 随机滚动距离
        distance = random.randint(500, 1500)
        self.page.evaluate(f'window.scrollBy(0, {distance})')

    def get_note_detail_url(self, note_id: str) -> str:
        """获取笔记详情页URL"""
        return f'https://www.xiaohongshu.com/explore/{note_id}'
