from datetime import datetime
from database.mysql import db


class Comment:
    """评论数据模型"""

    table_name = 'comments'

    @staticmethod
    def insert(comment_data: dict) -> int:
        """插入评论数据"""
        sql = """
        INSERT INTO comments (
            comment_id, note_id, user_id, user_name,
            content, likes, created_at, crawled_at
        ) VALUES (
            %(comment_id)s, %(note_id)s, %(user_id)s, %(user_name)s,
            %(content)s, %(likes)s, %(created_at)s, %(crawled_at)s
        )
        ON DUPLICATE KEY UPDATE
            content=VALUES(content),
            likes=VALUES(likes)
        """
        comment_data['crawled_at'] = datetime.now()
        result = db.execute(sql, comment_data)
        return result.lastrowid

    @staticmethod
    def insert_many(comments: list):
        """批量插入评论数据"""
        if not comments:
            return
        sql = """
        INSERT INTO comments (
            comment_id, note_id, user_id, user_name,
            content, likes, created_at, crawled_at
        ) VALUES (
            %(comment_id)s, %(note_id)s, %(user_id)s, %(user_name)s,
            %(content)s, %(likes)s, %(created_at)s, %(crawled_at)s
        )
        ON DUPLICATE KEY UPDATE
            content=VALUES(content),
            likes=VALUES(likes)
        """
        now = datetime.now()
        for comment in comments:
            comment['crawled_at'] = now
        db.executemany(sql, comments)

    @staticmethod
    def find_by_note_id(note_id: str) -> list:
        """根据笔记ID查询评论"""
        sql = "SELECT * FROM comments WHERE note_id = %s ORDER BY created_at DESC"
        return db.fetchall(sql, (note_id,))

    @staticmethod
    def find_by_comment_id(comment_id: str) -> dict:
        """根据评论ID查询"""
        sql = "SELECT * FROM comments WHERE comment_id = %s"
        return db.fetchone(sql, (comment_id,))

    @staticmethod
    def find_all(limit=100, offset=0) -> list:
        """查询所有评论"""
        sql = "SELECT * FROM comments ORDER BY crawled_at DESC LIMIT %s OFFSET %s"
        return db.fetchall(sql, (limit, offset))

    @staticmethod
    def count() -> int:
        """统计评论总数"""
        sql = "SELECT COUNT(*) as count FROM comments"
        result = db.fetchone(sql)
        return result['count'] if result else 0

    @staticmethod
    def delete_by_note_id(note_id: str) -> int:
        """删除笔记的所有评论"""
        sql = "DELETE FROM comments WHERE note_id = %s"
        result = db.execute(sql, (note_id,))
        return result.rowcount
