-- =====================================================
-- 小红书爬虫系统数据库设计
-- 创建日期: 2024
-- =====================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS xhs_crawler DEFAULT CHARSET utf8mb4 COLLATE_unicode_ci;

 utf8mb4USE xhs_crawler;

-- =====================================================
-- 笔记表 (notes)
-- 存储采集的笔记基本信息
-- =====================================================
CREATE TABLE IF NOT EXISTS notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    note_id VARCHAR(64) UNIQUE NOT NULL COMMENT '笔记唯一ID',
    title VARCHAR(500) COMMENT '笔记标题',
    content TEXT COMMENT '笔记正文内容',
    author_id VARCHAR(64) COMMENT '作者ID',
    author_name VARCHAR(100) COMMENT '作者昵称',
    likes INT DEFAULT 0 COMMENT '点赞数',
    collects INT DEFAULT 0 COMMENT '收藏数',
    comments_count INT DEFAULT 0 COMMENT '评论数',
    shares INT DEFAULT 0 COMMENT '分享数',
    tags VARCHAR(500) COMMENT '标签，逗号分隔',
    cover_url VARCHAR(500) COMMENT '封面图URL',
    note_url VARCHAR(500) COMMENT '笔记链接',
    created_at DATETIME COMMENT '发布时间',
    crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '采集时间',
    INDEX idx_note_id (note_id),
    INDEX idx_author_id (author_id),
    INDEX idx_crawled_at (crawled_at),
    INDEX idx_title (title(100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='笔记表';


-- =====================================================
-- 评论表 (comments)
-- 存储笔记的评论数据
-- =====================================================
CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    comment_id VARCHAR(64) UNIQUE NOT NULL COMMENT '评论唯一ID',
    note_id VARCHAR(64) NOT NULL COMMENT '所属笔记ID',
    user_id VARCHAR(64) COMMENT '评论用户ID',
    user_name VARCHAR(100) COMMENT '评论用户昵称',
    content TEXT COMMENT '评论内容',
    likes INT DEFAULT 0 COMMENT '评论点赞数',
    created_at DATETIME COMMENT '评论时间',
    crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '采集时间',
    INDEX idx_comment_id (comment_id),
    INDEX idx_note_id (note_id),
    INDEX idx_crawled_at (crawled_at),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评论表';


-- =====================================================
-- 搜索任务表 (search_tasks)
-- 记录搜索任务信息
-- =====================================================
CREATE TABLE IF NOT EXISTS search_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    keyword VARCHAR(100) NOT NULL COMMENT '搜索关键词',
    status VARCHAR(20) DEFAULT 'pending' COMMENT '任务状态: pending/running/completed/failed',
    note_count INT DEFAULT 0 COMMENT '采集笔记数',
    comment_keyword VARCHAR(100) COMMENT '评论关键字过滤',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    completed_at DATETIME COMMENT '完成时间',
    INDEX idx_keyword (keyword),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='搜索任务表';


-- =====================================================
-- 代理池表 (proxy_pool)
-- 存储代理IP信息
-- =====================================================
CREATE TABLE IF NOT EXISTS proxy_pool (
    id INT AUTO_INCREMENT PRIMARY KEY,
    proxy VARCHAR(100) UNIQUE NOT NULL COMMENT '代理地址: ip:port 或 username:password@ip:port',
    status VARCHAR(20) DEFAULT 'available' COMMENT '状态: available/unavailable',
    fail_count INT DEFAULT 0 COMMENT '失败次数',
    last_used DATETIME COMMENT '最后使用时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '添加时间',
    INDEX idx_status (status),
    INDEX idx_fail_count (fail_count)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='代理池表';


-- =====================================================
-- 用户配置表 (user_config)
-- 存储用户登录信息等配置
-- =====================================================
CREATE TABLE IF NOT EXISTS user_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_key VARCHAR(50) UNIQUE NOT NULL COMMENT '配置键',
    config_value TEXT COMMENT '配置值',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_config_key (config_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户配置表';


-- =====================================================
-- 初始化数据
-- =====================================================

-- 插入默认配置
INSERT INTO user_config (config_key, config_value) VALUES
    ('headless', 'false'),
    ('max_notes_per_search', '50'),
    ('max_comments_per_note', '100'),
    ('request_delay', '3')
ON DUPLICATE KEY UPDATE config_value = VALUES(config_value);


-- =====================================================
-- 视图：笔记统计视图
-- =====================================================
CREATE OR REPLACE VIEW note_stats AS
SELECT
    DATE(crawled_at) as crawl_date,
    COUNT(*) as note_count,
    SUM(likes) as total_likes,
    SUM(collects) as total_collects,
    SUM(comments_count) as total_comments
FROM notes
GROUP BY DATE(crawled_at);


-- =====================================================
-- 存储过程：清理过期数据
-- =====================================================
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS clean_old_data(IN days INT)
BEGIN
    DELETE FROM comments WHERE crawled_at < DATE_SUB(NOW(), INTERVAL days DAY);
    DELETE FROM notes WHERE crawled_at < DATE_SUB(NOW(), INTERVAL days DAY);
    DELETE FROM proxy_pool WHERE created_at < DATE_SUB(NOW(), INTERVAL days DAY) AND status = 'unavailable';
END //
DELIMITER ;


-- =====================================================
-- 完成提示
-- =====================================================
SELECT '数据库初始化完成!' as message;
