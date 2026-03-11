from datetime import datetime
from database.mysql import db


class Note:
    """笔记数据模型"""

    table_name = 'notes'

    @staticmethod
    def insert(note_data: dict) -> int:
        """插入笔记数据"""
        sql = """
        INSERT INTO notes (
            note_id, title, content, author_id, author_name,
            likes, collects, comments_count, shares, tags,
            cover_url, note_url, created_at, crawled_at
        ) VALUES (
            %(note_id)s, %(title)s, %(content)s, %(author_id)s, %(author_name)s,
            %(likes)s, %(collects)s, %(comments_count)s, %(shares)s, %(tags)s,
            %(cover_url)s, %(note_url)s, %(created_at)s, %(crawled_at)s
        )
        ON DUPLICATE KEY UPDATE
            title=VALUES(title),
            content=VALUES(content),
            likes=VALUES(likes),
            collects=VALUES(collects),
            comments_count=VALUES(comments_count),
            shares=VALUES(shares)
        """
        note_data['crawled_at'] = datetime.now()
        result = db.execute(sql, note_data)
        return result.lastrowid

    @staticmethod
    def insert_many(notes: list):
        """批量插入笔记数据"""
        if not notes:
            return
        sql = """
        INSERT INTO notes (
            note_id, title, content, author_id, author_name,
            likes, collects, comments_count, shares, tags,
            cover_url, note_url, created_at, crawled_at
        ) VALUES (
            %(note_id)s, %(title)s, %(content)s, %(author_id)s, %(author_name)s,
            %(likes)s, %(collects)s, %(comments_count)s, %(shares)s, %(tags)s,
            %(cover_url)s, %(note_url)s, %(created_at)s, %(crawled_at)s
        )
        ON DUPLICATE KEY UPDATE
            title=VALUES(title),
            content=VALUES(content),
            likes=VALUES(likes),
            collects=VALUES(collects),
            comments_count=VALUES(comments_count),
            shares=VALUES(shares)
        """
        now = datetime.now()
        for note in notes:
            note['crawled_at'] = now
        db.executemany(sql, notes)

    @staticmethod
    def find_by_note_id(note_id: str) -> dict:
        """根据笔记ID查询"""
        sql = "SELECT * FROM notes WHERE note_id = %s"
        return db.fetchone(sql, (note_id,))

    @staticmethod
    def find_all(limit=100, offset=0) -> list:
        """查询所有笔记"""
        sql = "SELECT * FROM notes ORDER BY crawled_at DESC LIMIT %s OFFSET %s"
        return db.fetchall(sql, (limit, offset))

    @staticmethod
    def count() -> int:
        """统计笔记总数"""
        sql = "SELECT COUNT(*) as count FROM notes"
        result = db.fetchone(sql)
        return result['count'] if result else 0

    @staticmethod
    def delete_by_id(note_id: str) -> int:
        """删除笔记"""
        sql = "DELETE FROM notes WHERE note_id = %s"
        result = db.execute(sql, (note_id,))
        return result.rowcount
