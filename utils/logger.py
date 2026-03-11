import logging
import os
from datetime import datetime
from pathlib import Path
from config.settings import LOG_LEVEL, LOG_FILE


class Logger:
    """日志工具类"""

    _instance = None
    _logger = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Logger, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if self._logger is None:
            self._init_logger()

    def _init_logger(self):
        """初始化日志器"""
        self._logger = logging.getLogger('xhs_crawler')
        self._logger.setLevel(getattr(logging, LOG_LEVEL.upper()))

        # 创建日志目录
        log_path = Path(LOG_FILE)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # 文件处理器
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_handler.setLevel(getattr(logging, LOG_LEVEL.upper()))

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, LOG_LEVEL.upper()))

        # 格式化
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        # 添加处理器
        self._logger.addHandler(file_handler)
        self._logger.addHandler(console_handler)

    def debug(self, message: str):
        """调试日志"""
        self._logger.debug(message)

    def info(self, message: str):
        """信息日志"""
        self._logger.info(message)

    def warning(self, message: str):
        """警告日志"""
        self._logger.warning(message)

    def error(self, message: str):
        """错误日志"""
        self._logger.error(message)

    def critical(self, message: str):
        """严重错误日志"""
        self._logger.critical(message)


# 创建全局日志实例
logger = Logger()
