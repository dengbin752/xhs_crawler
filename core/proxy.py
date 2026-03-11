import requests
import time
import random
from typing import Optional
from config.settings import (
    PROXY_API_URL, PROXY_USERNAME, PROXY_PASSWORD, PROXY_FORMAT
)
from database.mysql import db


class ProxyManager:
    """代理IP管理模块"""

    def __init__(self):
        self.current_proxy = None
        self.api_url = PROXY_API_URL
        self.username = PROXY_USERNAME
        self.password = PROXY_PASSWORD

    def get_proxy(self) -> Optional[str]:
        """
        从快代理获取代理IP

        Returns:
            str: 代理地址 (格式: ip:port)
        """
        try:
            # 调用快代理API获取代理
            if self.api_url:
                response = requests.get(self.api_url, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('code') == 0:
                        proxy = data.get('data', {}).get('proxy')
                        if proxy:
                            self.current_proxy = proxy
                            self._save_proxy_to_db(proxy)
                            return proxy

            # 如果没有配置API，使用数据库中的代理
            return self._get_proxy_from_db()

        except Exception as e:
            print(f"Get proxy error: {e}")
            return self._get_proxy_from_db()

    def _format_proxy(self, ip: str, port: int) -> str:
        """格式化代理地址"""
        if self.username and self.password:
            return f"{self.username}:{self.password}@{ip}:{port}"
        return f"{ip}:{port}"

    def _save_proxy_to_db(self, proxy: str):
        """保存代理到数据库"""
        sql = """
        INSERT INTO proxy_pool (proxy, status, created_at)
        VALUES (%s, 'available', NOW())
        ON DUPLICATE KEY UPDATE status = 'available', fail_count = 0
        """
        try:
            db.execute(sql, (proxy,))
        except Exception as e:
            print(f"Save proxy to db error: {e}")

    def _get_proxy_from_db(self) -> Optional[str]:
        """从数据库获取可用代理"""
        sql = """
        SELECT proxy FROM proxy_pool
        WHERE status = 'available'
        AND fail_count < 5
        ORDER BY RAND()
        LIMIT 1
        """
        try:
            result = db.fetchone(sql)
            if result:
                return result['proxy']
        except Exception as e:
            print(f"Get proxy from db error: {e}")
        return None

    def mark_proxy_failed(self, proxy: str):
        """标记代理失败"""
        sql = """
        UPDATE proxy_pool
        SET fail_count = fail_count + 1,
            status = CASE WHEN fail_count >= 5 THEN 'unavailable' ELSE status END
        WHERE proxy = %s
        """
        try:
            db.execute(sql, (proxy,))
        except Exception as e:
            print(f"Mark proxy failed error: {e}")

    def mark_proxy_success(self, proxy: str):
        """标记代理成功"""
        sql = """
        UPDATE proxy_pool
        SET last_used = NOW()
        WHERE proxy = %s
        """
        try:
            db.execute(sql, (proxy,))
        except Exception as e:
            print(f"Mark proxy success error: {e}")

    def get_all_proxies(self) -> list:
        """获取所有代理"""
        sql = "SELECT * FROM proxy_pool ORDER BY created_at DESC"
        try:
            return db.fetchall(sql)
        except Exception as e:
            print(f"Get all proxies error: {e}")
            return []

    def delete_proxy(self, proxy: str) -> int:
        """删除代理"""
        sql = "DELETE FROM proxy_pool WHERE proxy = %s"
        try:
            result = db.execute(sql, (proxy,))
            return result.rowcount
        except Exception as e:
            print(f"Delete proxy error: {e}")
            return 0

    def clear_all_proxies(self) -> int:
        """清空所有代理"""
        sql = "DELETE FROM proxy_pool"
        try:
            result = db.execute(sql)
            return result.rowcount
        except Exception as e:
            print(f"Clear all proxies error: {e}")
            return 0

    def test_proxy(self, proxy: str) -> bool:
        """测试代理连通性"""
        try:
            proxies = {
                'http': f'http://{proxy}',
                'https': f'http://{proxy}'
            }
            response = requests.get('https://www.baidu.com', proxies=proxies, timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"Test proxy error: {e}")
            return False

    def rotate_proxy(self) -> Optional[str]:
        """
        轮换代理IP

        Returns:
            str: 新的代理地址
        """
        # 尝试获取新代理
        new_proxy = self.get_proxy()

        # 如果获取失败，从数据库获取
        if not new_proxy:
            new_proxy = self._get_proxy_from_db()

        if new_proxy:
            self.current_proxy = new_proxy
            self.mark_proxy_success(new_proxy)

        return new_proxy
