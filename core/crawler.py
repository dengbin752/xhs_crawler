import time
import random
import json
from datetime import datetime
from core.browser import Browser
from models.note import Note
from models.comment import Comment
from config.settings import SCROLL_DELAY, MAX_COMMENTS_PER_NOTE


class Crawler:
    """小红书数据爬取模块"""

    def __init__(self, browser: Browser):
        self.browser = browser
        self.page = browser.page

    def crawl_note(self, note_id: str, note_url: str = None,
                   comment_keyword: str = None) -> dict:
        """
        爬取单条笔记详情

        Args:
            note_id: 笔记ID
            note_url: 笔记URL
            comment_keyword: 评论关键字过滤

        Returns:
            dict: 笔记详情
        """
        url = note_url or f'https://www.xiaohongshu.com/explore/{note_id}'
        self.page.goto(url)
        self.page.wait_for_load_state('networkidle')

        # 等待页面加载
        time.sleep(3)

        # 提取笔记信息
        note_info = self._extract_note_info(note_id)

        # 提取评论
        if comment_keyword:
            comments = self._extract_comments_with_filter(note_id, comment_keyword)
        else:
            comments = self._extract_comments(note_id)

        note_info['comments'] = comments

        return note_info

    def _extract_note_info(self, note_id: str) -> dict:
        """提取笔记详细信息"""
        note_info = {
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
            'note_url': '',
            'created_at': None
        }

        try:
            # 获取标题
            title_elem = self.page.query_selector('.title, .note-title, [class*="title"]')
            if title_elem:
                note_info['title'] = title_elem.inner_text().strip()

            # 获取正文内容
            content_elem = self.page.query_selector('.content, .desc, [class*="content"]')
            if content_elem:
                note_info['content'] = content_elem.inner_text().strip()

            # 获取作者信息
            author_elem = self.page.query_selector('.author-name, .user-name, [class*="author-name"]')
            if author_elem:
                note_info['author_name'] = author_elem.inner_text().strip()

            # 获取作者ID
            author_link = self.page.query_selector('a[href*="user"]')
            if author_link:
                href = author_link.get_attribute('href')
                if href:
                    import re
                    match = re.search(r'/user/profile/([a-zA-Z0-9]+)', href)
                    if match:
                        note_info['author_id'] = match.group(1)

            # 获取互动数据
            like_elem = self.page.query_selector('.like, [class*="like"] .count')
            if like_elem:
                like_text = like_elem.inner_text()
                note_info['likes'] = self._parse_number(like_text)

            collect_elem = self.page.query_selector('.collect, [class*="collect"] .count')
            if collect_elem:
                collect_text = collect_elem.inner_text()
                note_info['collects'] = self._parse_number(collect_text)

            comment_elem = self.page.query_selector('.comment, [class*="comment"] .count')
            if comment_elem:
                comment_text = comment_elem.inner_text()
                note_info['comments_count'] = self._parse_number(comment_text)

            share_elem = self.page.query_selector('.share, [class*="share"] .count')
            if share_elem:
                share_text = share_elem.inner_text()
                note_info['shares'] = self._parse_number(share_text)

            # 获取封面图
            cover = self.page.query_selector('.cover, .main-img, [class*="cover"] img')
            if cover:
                note_info['cover_url'] = cover.get_attribute('src') or ''

            # 获取标签
            tag_elems = self.page.query_selector_all('.tag, [class*="tag"]')
            tags = [tag.inner_text().strip() for tag in tag_elems]
            note_info['tags'] = ','.join(tags)

            # 获取笔记URL
            note_info['note_url'] = self.page.url

            # 获取发布时间
            time_elem = self.page.query_selector('.time, [class*="time"]')
            if time_elem:
                note_info['created_at'] = self._parse_datetime(time_elem.inner_text())

        except Exception as e:
            print(f"Extract note info error: {e}")

        return note_info

    def _extract_comments(self, note_id: str, max_comments: int = MAX_COMMENTS_PER_NOTE) -> list:
        """提取评论"""
        comments = []

        try:
            # 点击评论区域展开评论
            comment_area = self.page.query_selector('.comment-btn, [class*="comment"]')
            if comment_area:
                comment_area.click()
                time.sleep(2)

            # 滚动加载评论
            for _ in range(5):
                self.page.evaluate('window.scrollBy(0, 500)')
                time.sleep(1)

            # 提取评论列表
            comment_items = self.page.query_selector_all('.comment-item, .item, [class*="comment-item"]')

            for item in comment_items[:max_comments]:
                try:
                    comment = self._parse_comment_item(item, note_id)
                    if comment:
                        comments.append(comment)
                except Exception as e:
                    print(f"Parse comment error: {e}")
                    continue

        except Exception as e:
            print(f"Extract comments error: {e}")

        return comments

    def _extract_comments_with_filter(self, note_id: str, keyword: str) -> list:
        """提取包含关键字的评论"""
        all_comments = self._extract_comments(note_id)
        if not keyword:
            return all_comments

        # 过滤包含关键字的评论
        filtered = [c for c in all_comments if keyword.lower() in c.get('content', '').lower()]
        return filtered

    def _parse_comment_item(self, item, note_id: str) -> dict:
        """解析评论项"""
        try:
            comment_id = ''
            user_name = ''
            content = ''
            likes = 0

            # 获取评论ID
            comment_id = item.get_attribute('data-id') or str(hash(item.inner_text()))

            # 获取用户名
            user_elem = item.query_selector('.user-name, .name, [class*="user-name"]')
            if user_elem:
                user_name = user_elem.inner_text().strip()

            # 获取评论内容
            content_elem = item.query_selector('.content, .text, [class*="content"]')
            if content_elem:
                content = content_elem.inner_text().strip()

            # 获取点赞数
            like_elem = item.query_selector('.like, .liked-count, [class*="like"]')
            if like_elem:
                like_text = like_elem.inner_text()
                likes = self._parse_number(like_text)

            if content:
                return {
                    'comment_id': comment_id,
                    'note_id': note_id,
                    'user_id': '',
                    'user_name': user_name,
                    'content': content,
                    'likes': likes,
                    'created_at': datetime.now()
                }
        except Exception as e:
            print(f"Parse comment item error: {e}")

        return None

    def _parse_number(self, text: str) -> int:
        """解析数字文本"""
        import re
        text = text.strip()
        # 匹配数字，支持万单位
        match = re.search(r'([\d.]+)(万)?', text)
        if match:
            num = float(match.group(1))
            if match.group(2):
                num *= 10000
            return int(num)
        return 0

    def _parse_datetime(self, text: str) -> datetime:
        """解析时间文本"""
        from datetime import datetime
        import re

        text = text.strip()
        now = datetime.now()

        # 匹配相对时间
        if '分钟' in text:
            match = re.search(r'(\d+)', text)
            if match:
                minutes = int(match.group(1))
                return now.replace(minute=now.minute - minutes)
        elif '小时' in text:
            match = re.search(r'(\d+)', text)
            if match:
                hours = int(match.group(1))
                return now.replace(hour=now.hour - hours)
        elif '天' in text:
            match = re.search(r'(\d+)', text)
            if match:
                days = int(match.group(1))
                from datetime import timedelta
                return now - timedelta(days=days)

        return now

    def save_note_to_db(self, note_info: dict):
        """保存笔记到数据库"""
        try:
            Note.insert(note_info)
            print(f"Saved note: {note_info.get('title', 'Unknown')}")
        except Exception as e:
            print(f"Save note to db error: {e}")

    def save_comments_to_db(self, comments: list):
        """保存评论到数据库"""
        try:
            if comments:
                Comment.insert_many(comments)
                print(f"Saved {len(comments)} comments")
        except Exception as e:
            print(f"Save comments to db error: {e}")
