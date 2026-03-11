import pymysql
from pymysql.cursors import DictCursor
from contextlib import contextmanager
from config.settings import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME


class Database:
    """MySQL数据库连接管理类"""

    def __init__(self):
        self.config = {
            'host': DB_HOST,
            'port': DB_PORT,
            'user': DB_USER,
            'password': DB_PASSWORD,
            'database': DB_NAME,
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }

    def get_connection(self):
        """获取数据库连接"""
        return pymysql.connect(**self.config)

    @contextmanager
    def cursor(self):
        """使用上下文管理器获取游标"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    def execute(self, sql, params=None):
        """执行SQL语句"""
        with self.cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor

    def executemany(self, sql, params_list):
        """批量执行SQL语句"""
        with self.cursor() as cursor:
            cursor.executemany(sql, params_list)
            return cursor

    def fetchone(self, sql, params=None):
        """查询单条记录"""
        with self.cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor.fetchone()

    def fetchall(self, sql, params=None):
        """查询多条记录"""
        with self.cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor.fetchall()

    def create_database(self):
        """创建数据库"""
        config = self.config.copy()
        database = config.pop('database')
        conn = pymysql.connect(**config)
        try:
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database} "
                             f"DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci")
            conn.commit()
        finally:
            conn.close()


# 创建全局数据库实例
db = Database()
