#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书爬虫系统
XiaoHongShu Crawler System

主要功能：
1. 通过Playwright模拟浏览器登录小红书
2. 搜索笔记关键字
3. 采集评论数据
4. 数据存储到MySQL
5. 支持代理IP轮换
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow


def main():
    """主函数"""
    print("=" * 50)
    print("小红书爬虫系统 v1.0")
    print("=" * 50)

    # 检查依赖
    try:
        import playwright
        print("[OK] Playwright 已安装")
    except ImportError:
        print("[ERROR] 请先安装 Playwright: pip install playwright")
        print("[ERROR] 并运行: playwright install chromium")
        sys.exit(1)

    try:
        import pymysql
        print("[OK] PyMySQL 已安装")
    except ImportError:
        print("[ERROR] 请先安装 PyMySQL: pip install pymysql")
        sys.exit(1)

    try:
        import PIL
        print("[OK] Pillow 已安装")
    except ImportError:
        print("[ERROR] 请先安装 Pillow: pip install Pillow")
        sys.exit(1)

    # 检查数据库连接
    try:
        from database.mysql import db
        db.fetchone("SELECT 1")
        print("[OK] 数据库连接成功")
    except Exception as e:
        print(f"[WARNING] 数据库连接失败: {e}")
        print("[INFO] 请确保MySQL已启动并配置正确")

    # 启动GUI
    print("\n启动图形界面...")
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
