#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书爬虫系统 - 桌面应用版本
支持命令行和桌面应用两种模式
"""

import sys
import os
import argparse

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check_dependencies():
    """检查依赖"""
    try:
        import playwright
        print("[OK] Playwright 已安装")
    except ImportError:
        print("[ERROR] 请先安装 Playwright")
        return False

    try:
        import pymysql
        print("[OK] PyMySQL 已安装")
    except ImportError:
        print("[ERROR] 请先安装 PyMySQL")
        return False

    try:
        import PIL
        print("[OK] Pillow 已安装")
    except ImportError:
        print("[ERROR] 请先安装 Pillow")
        return False

    return True


def check_database():
    """检查数据库连接"""
    try:
        from database.mysql import db
        db.fetchone("SELECT 1")
        print("[OK] 数据库连接成功")
        return True
    except Exception as e:
        print(f"[WARNING] 数据库连接失败: {e}")
        return False


def run_desktop():
    """运行桌面应用"""
    print("启动桌面应用...")
    from ui.main_window import main as desktop_main
    desktop_main()


def run_cli(args):
    """运行命令行模式"""
    from core.browser import Browser
    from core.login import Login
    from core.search import Search
    from core.crawler import Crawler
    from core.proxy import ProxyManager

    print("\n" + "=" * 50)
    print("小红书爬虫系统 - 命令行模式")
    print("=" * 50)
    print(f"笔记关键字: {args.keyword}")
    print(f"评论关键字: {args.comment_keyword or '无'}")
    print(f"采集数量: {args.count}")
    print(f"使用代理: {'是' if args.proxy else '否'}")
    print("=" * 50)

    # 启动浏览器
    print("\n正在启动浏览器...")
    proxy = None
    if args.proxy:
        proxy_manager = ProxyManager()
        proxy = proxy_manager.get_proxy()
        if proxy:
            print(f"使用代理: {proxy}")

    browser = Browser(proxy=proxy, headless=False)
    browser.start()

    # 登录
    print("\n请扫码登录...")
    login = Login(browser)
    success = login.login()

    if not success:
        print("登录失败")
        browser.close()
        return

    print("登录成功!")

    # 搜索采集
    print(f"\n开始搜索: {args.keyword}")
    search = Search(browser)
    crawler = Crawler(browser)

    notes = search.search(args.keyword, max_notes=args.count)
    print(f"找到 {len(notes)} 条笔记")

    for i, note in enumerate(notes):
        print(f"采集第 {i+1}/{len(notes)} 条: {note.get('title', 'Unknown')}")
        note_info = crawler.crawl_note(note['note_id'], note.get('note_url'), args.comment_keyword)
        crawler.save_note_to_db(note_info)

        if note_info.get('comments'):
            crawler.save_comments_to_db(note_info['comments'])

    print("\n采集完成!")
    browser.close()


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='小红书爬虫系统')
    parser.add_argument('--gui', action='store_true', help='使用桌面应用模式')
    parser.add_argument('-k', '--keyword', type=str, help='笔记关键字')
    parser.add_argument('-c', '--comment-keyword', type=str, default='', help='评论关键字')
    parser.add_argument('-n', '--count', type=int, default=20, help='采集数量')
    parser.add_argument('-p', '--proxy', action='store_true', help='使用代理')

    args = parser.parse_args()

    print("=" * 50)
    print("小红书爬虫系统 v1.0")
    print("=" * 50)

    # 检查依赖
    if not check_dependencies():
        sys.exit(1)

    # 检查数据库
    check_database()

    # 根据参数决定运行模式
    if args.gui or (not args.keyword):
        # 桌面应用模式
        run_desktop()
    else:
        # 命令行模式
        run_cli(args)


if __name__ == "__main__":
    main()
