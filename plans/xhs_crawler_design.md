# 小红书爬虫系统设计方案

## 1. 项目概述

本系统为小红书(Instagram类)数据采集工具，采用Playwright模拟浏览器实现真人行为伪装，支持关键词搜索笔记、评论采集、数据存储及代理IP轮换。

## 2. 系统架构

```mermaid
flowchart TB
    subgraph Client["客户端层 - Tkinter GUI"]
        UI[图形用户界面]
    end
    
    subgraph Core["核心业务层"]
        Browser[Playwright浏览器控制]
        Login[登录模块]
        Search[搜索模块]
        Crawler[爬虫采集模块]
        Proxy[代理管理模块]
    end
    
    subgraph Data["数据层"]
        DB[(MySQL数据库)]
        Model[数据模型]
    end
    
    UI --> Core
    Core --> Data
    Core --> Browser
    Proxy --> Browser
```

## 3. 模块设计

### 3.1 目录结构
```
xhs_crawler/
├── config/
│   ├── __init__.py
│   ├── settings.py        # 配置文件
│   └── database.py        # 数据库配置
├── core/
│   ├── __init__.py
│   ├── browser.py         # 浏览器控制
│   ├── login.py           # 登录模块
│   ├── search.py          # 搜索模块
│   ├── crawler.py         # 爬虫采集
│   └── proxy.py           # 代理管理
├── models/
│   ├── __init__.py
│   ├── note.py            # 笔记数据模型
│   └── comment.py        # 评论数据模型
├── database/
│   ├── __init__.py
│   └── mysql.py           # MySQL连接
├── ui/
│   ├── __init__.py
│   └── main_window.py     # Tkinter界面
├── utils/
│   ├── __init__.py
│   └── logger.py          # 日志工具
├── main.py                # 入口文件
└── requirements.txt       # 依赖
```

### 3.2 核心功能模块

#### 浏览器控制模块 (browser.py)
- Playwright初始化配置
- 浏览器实例管理
- 页面操作封装
- 人机行为模拟

#### 登录模块 (login.py)
- 二维码生成与显示
- 登录状态检测
- Cookie持久化

#### 搜索模块 (search.py)
- 关键词搜索
- 搜索结果翻页
- 笔记链接提取

#### 爬虫模块 (crawler.py)
- 笔记详情页解析
- 评论数据采集
- 数据清洗存储

#### 代理模块 (proxy.py)
- 快代理API对接
- IP自动轮换
- 代理池管理

## 4. 数据库设计

### 4.1 数据表结构

#### 笔记表 (notes)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| note_id | VARCHAR(64) UNIQUE | 笔记ID |
| title | VARCHAR(500) | 笔记标题 |
| content | TEXT | 笔记内容 |
| author_id | VARCHAR(64) | 作者ID |
| author_name | VARCHAR(100) | 作者昵称 |
| likes | INT | 点赞数 |
| collects | INT | 收藏数 |
| comments_count | INT | 评论数 |
| shares | INT | 分享数 |
| tags | VARCHAR(500) | 标签 |
| cover_url | VARCHAR(500) | 封面图URL |
| note_url | VARCHAR(500) | 笔记链接 |
| created_at | DATETIME | 发布时间 |
| crawled_at | DATETIME | 采集时间 |

#### 评论表 (comments)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| comment_id | VARCHAR(64) UNIQUE | 评论ID |
| note_id | VARCHAR(64) | 笔记ID |
| user_id | VARCHAR(64) | 用户ID |
| user_name | VARCHAR(100) | 用户昵称 |
| content | TEXT | 评论内容 |
| likes | INT | 评论点赞数 |
| created_at | DATETIME | 评论时间 |
| crawled_at | DATETIME | 采集时间 |

#### 搜索任务表 (search_tasks)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| keyword | VARCHAR(100) | 搜索关键词 |
| status | VARCHAR(20) | 任务状态 |
| note_count | INT | 采集笔记数 |
| comment_keyword | VARCHAR(100) | 评论关键字 |
| created_at | DATETIME | 创建时间 |
| completed_at | DATETIME | 完成时间 |

#### 代理池表 (proxy_pool)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| proxy | VARCHAR(100) | 代理地址 |
| status | VARCHAR(20) | 状态(可用/不可用) |
| fail_count | INT | 失败次数 |
| last_used | DATETIME | 最后使用时间 |
| created_at | DATETIME | 添加时间 |

### 4.2 SQL建表语句
```sql
-- 创建数据库
CREATE DATABASE xhs_crawler DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 笔记表
CREATE TABLE notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    note_id VARCHAR(64) UNIQUE NOT NULL,
    title VARCHAR(500),
    content TEXT,
    author_id VARCHAR(64),
    author_name VARCHAR(100),
    likes INT DEFAULT 0,
    collects INT DEFAULT 0,
    comments_count INT DEFAULT 0,
    shares INT DEFAULT 0,
    tags VARCHAR(500),
    cover_url VARCHAR(500),
    note_url VARCHAR(500),
    created_at DATETIME,
    crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_note_id (note_id),
    INDEX idx_author_id (author_id),
    INDEX idx_crawled_at (crawled_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 评论表
CREATE TABLE comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    comment_id VARCHAR(64) UNIQUE NOT NULL,
    note_id VARCHAR(64) NOT NULL,
    user_id VARCHAR(64),
    user_name VARCHAR(100),
    content TEXT,
    likes INT DEFAULT 0,
    created_at DATETIME,
    crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_comment_id (comment_id),
    INDEX idx_note_id (note_id),
    INDEX idx_crawled_at (crawled_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 搜索任务表
CREATE TABLE search_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    keyword VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    note_count INT DEFAULT 0,
    comment_keyword VARCHAR(100),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME,
    INDEX idx_keyword (keyword),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 代理池表
CREATE TABLE proxy_pool (
    id INT AUTO_INCREMENT PRIMARY KEY,
    proxy VARCHAR(100) UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'available',
    fail_count INT DEFAULT 0,
    last_used DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 5. 关键实现逻辑

### 5.1 登录流程
```
1. 打开小红书登录页
2. 获取二维码
3. 在GUI中显示二维码
4. 轮询检查登录状态
5. 登录成功后保存Cookie
6. 写入数据库
```

### 5.2 搜索采集流程
```
1. 输入关键词搜索
2. 滚动加载更多笔记
3. 提取笔记基本信息
4. 点击进入笔记详情
5. 采集评论数据
6. 数据清洗入库
7. 翻页继续采集
```

### 5.3 代理轮换流程
```
1. 调用快代理API获取代理
2. 测试代理连通性
3. 更新浏览器代理设置
4. 记录代理使用情况
5. 失败自动切换下一个
```

## 6. 安装部署步骤

### 6.1 环境要求
- Python 3.8+
- MySQL 5.7+
- 操作系统: Windows/macOS/Linux

### 6.2 安装步骤

#### 步骤1: 安装Python依赖
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 步骤2: 安装Playwright浏览器
```bash
playwright install chromium
playwright install-deps
```

#### 步骤3: 配置数据库
```bash
# 登录MySQL
mysql -u root -p

# 执行建表SQL
source database/schema.sql
```

#### 步骤4: 配置文件
编辑 `config/settings.py`:
```python
# 数据库配置
DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "your_password"
DB_NAME = "xhs_crawler"

# 代理配置
PROXY_API_URL = "http://kuaidaili.com/get/"
PROXY_USERNAME = "your_username"
PROXY_PASSWORD = "your_password"

# 爬虫配置
PAGE_LOAD_TIMEOUT = 30000
SCROLL_DELAY = 2
```

### 6.3 运行系统
```bash
python main.py
```

## 7. 依赖列表 (requirements.txt)
```
playwright>=1.40.0
pymysql>=1.1.0
cryptography>=41.0.0
Pillow>=10.0.0
python-dotenv>=1.0.0
```

## 8. 注意事项

1. **合规使用**: 请遵守小红书网站协议，仅用于学习研究
2. **频率控制**: 合理设置请求间隔，避免对平台造成压力
3. **Cookie管理**: 定期更新Cookie，保持登录状态
4. **代理质量**: 定期检测代理可用性，及时清理失效代理
