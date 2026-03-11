import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).parent.parent

# ==================== 数据库配置 ====================
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = int(os.getenv('DB_PORT', 3306))
DB_USER = os.getenv('DB_USER', 'root')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'xhs_crawler')

# ==================== 代理配置 ====================
PROXY_API_URL = os.getenv('PROXY_API_URL', 'http://api.kuaidaili.com/api/get-proxy/')
PROXY_USERNAME = os.getenv('PROXY_USERNAME', '')
PROXY_PASSWORD = os.getenv('PROXY_PASSWORD', '')
PROXY_FORMAT = os.getenv('PROXY_FORMAT', 'username:password@ip:port')

# ==================== 爬虫配置 ====================
PAGE_LOAD_TIMEOUT = int(os.getenv('PAGE_LOAD_TIMEOUT', 30000))
SCROLL_DELAY = int(os.getenv('SCROLL_DELAY', 2))
REQUEST_DELAY = int(os.getenv('REQUEST_DELAY', 3))
MAX_NOTES_PER_SEARCH = int(os.getenv('MAX_NOTES_PER_SEARCH', 50))
MAX_COMMENTS_PER_NOTE = int(os.getenv('MAX_COMMENTS_PER_NOTE', 100))

# ==================== 浏览器配置 ====================
HEADLESS = os.getenv('HEADLESS', 'false').lower() == 'true'
USER_DATA_DIR = os.getenv('USER_DATA_DIR', str(BASE_DIR / 'browser_data'))

# ==================== 小红书配置 ====================
XHS_BASE_URL = 'https://www.xiaohongshu.com'
XHS_LOGIN_URL = 'https://www.xiaohongshu.com/explore'
XHS_SEARCH_URL = 'https://www.xiaohongshu.com/search_result'

# ==================== 日志配置 ====================
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', str(BASE_DIR / 'logs' / 'crawler.log'))
