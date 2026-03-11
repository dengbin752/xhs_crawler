# 小红书爬虫系统

基于 Playwright 的小红书数据采集工具，支持关键词搜索笔记、评论采集、数据存储及代理 IP 轮换。

## 功能特性

- ✅ 二维码扫码登录
- ✅ 关键词搜索笔记
- ✅ 评论关键字过滤采集
- ✅ MySQL 数据存储
- ✅ 快代理 IP 轮换
- ✅ Tkinter 图形界面

## 环境要求

- macOS (本机环境)
- Python 3.8+
- MySQL 5.7+ (已安装)
- Chromium 浏览器

## 仓库地址

```bash
git clone git@github.com:dengbin752/xhs_crawler.git
cd xhs_crawler
```

## 安装步骤 (macOS)

### 1. 克隆项目

```bash
git clone git@github.com:dengbin752/xhs_crawler.git
cd xhs_crawler
```

### 2. 创建虚拟环境并安装依赖

```bash
# 使用 uv 创建虚拟环境并安装依赖
uv venv
uv sync
```

### 3. 安装 Playwright 浏览器

```bash
# 安装 Chromium 浏览器
playwright install chromium

# 安装系统依赖
playwright install-deps
```

### 4. 配置数据库

由于本地 MySQL 已安装，直接执行建表 SQL：

```bash
# 启动 MySQL (如果未启动)
mysql -u root -p

# 执行建表语句
source database/schema.sql
```

或者在 MySQL 客户端中执行 `database/schema.sql` 文件内容。

### 5. 配置环境变量

```bash
# 复制配置模板
cp .env.example .env

# 编辑 .env 文件
```

编辑 `.env` 文件，配置以下内容：

```env
# 数据库配置
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的MySQL密码
DB_NAME=xhs_crawler

# 代理配置 (可选，如无需代理可留空)
PROXY_API_URL=
PROXY_USERNAME=
PROXY_PASSWORD=

# 爬虫配置
PAGE_LOAD_TIMEOUT=30000
SCROLL_DELAY=2
REQUEST_DELAY=3
MAX_NOTES_PER_SEARCH=50
MAX_COMMENTS_PER_NOTE=100

# 浏览器配置
HEADLESS=false
```

## 运行系统

```bash
uv run main.py
```

## 使用说明

### 1. 登录

1. 点击"二维码登录"按钮
2. 使用小红书 APP 扫描显示的二维码
3. 登录成功后状态显示"已登录"

### 2. 搜索采集

1. 输入"笔记关键字" (必填)
2. 输入"评论关键字" (可选，用于过滤评论)
3. 设置采集数量
4. 可选择是否使用代理
5. 点击"开始采集"

### 3. 数据查看

采集的笔记和评论数据存储在 MySQL 数据库中。

查看数据：

```bash
mysql -u root -p xhs_crawler

# 查看笔记
SELECT * FROM notes LIMIT 10;

# 查看评论
SELECT * FROM comments LIMIT 10;

# 统计数量
SELECT COUNT(*) FROM notes;
SELECT COUNT(*) FROM comments;
```

## 项目结构

```
xhs_crawler/
├── config/              # 配置模块
│   ├── settings.py      # 系统配置
│   └── database.py     # 数据库配置
├── core/                # 核心爬虫模块
│   ├── browser.py       # 浏览器控制
│   ├── login.py         # 登录模块
│   ├── search.py        # 搜索模块
│   ├── crawler.py       # 爬虫采集
│   └── proxy.py         # 代理管理
├── models/              # 数据模型
│   ├── note.py          # 笔记模型
│   └── comment.py       # 评论模型
├── database/            # 数据库模块
│   ├── mysql.py         # MySQL 连接
│   └── schema.sql       # 数据库表结构
├── ui/                  # UI界面
│   └── main_window.py   # Tkinter 主窗口
├── utils/               # 工具模块
│   └── logger.py        # 日志工具
├── main.py              # 入口文件
├── pyproject.toml       # uv 项目配置
├── requirements.txt    # 依赖列表
└── .env.example        # 配置模板
```

## 数据库表说明

### notes (笔记表)

| 字段 | 类型 | 说明 |
|------|------|------|
| note_id | VARCHAR(64) | 笔记唯一ID |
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

### comments (评论表)

| 字段 | 类型 | 说明 |
|------|------|------|
| comment_id | VARCHAR(64) | 评论唯一ID |
| note_id | VARCHAR(64) | 笔记ID |
| user_id | VARCHAR(64) | 用户ID |
| user_name | VARCHAR(100) | 用户昵称 |
| content | TEXT | 评论内容 |
| likes | INT | 评论点赞数 |
| created_at | DATETIME | 评论时间 |
| crawled_at | DATETIME | 采集时间 |

### proxy_pool (代理池表)

| 字段 | 类型 | 说明 |
|------|------|------|
| proxy | VARCHAR(100) | 代理地址 |
| status | VARCHAR(20) | 状态 |
| fail_count | INT | 失败次数 |
| last_used | DATETIME | 最后使用时间 |

## 注意事项

1. **合规使用**: 请遵守小红书网站协议，仅用于学习研究
2. **频率控制**: 合理设置请求间隔，避免对平台造成压力
3. **Cookie 管理**: 定期更新 Cookie，保持登录状态
4. **代理质量**: 定期检测代理可用性，及时清理失效代理

## 常见问题

### Q: 数据库连接失败?
A: 
1. 确认 MySQL 已启动: `mysql.server start`
2. 检查 .env 中的数据库密码是否正确
3. 确保数据库用户有访问权限

### Q: Playwright 启动失败?
A:
```bash
# 重新安装 Playwright
uv remove playwright
uv add playwright

# 重新安装浏览器
playwright install chromium
```

### Q: 登录二维码不显示?
A: 确保已安装 Pillow 库: `uv add Pillow`
