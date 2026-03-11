# 小红书爬虫系统

基于 Playwright 的小红书数据采集工具，支持关键词搜索笔记、评论采集、数据存储及代理 IP 轮换。

## 功能特性

- ✅ 二维码扫码登录
- ✅ 关键词搜索笔记（支持多个关键字）
- ✅ 评论关键字过滤采集（支持多个关键字）
- ✅ MySQL 数据存储
- ✅ 快代理 IP 轮换
- ✅ PyQt5 桌面应用界面

## 仓库地址

```bash
git clone git@github.com:dengbin752/xhs_crawler.git
cd xhs_crawler
```

## 环境要求

- macOS (本机环境)
- Python 3.9+ (系统自带)
- MySQL 5.7+ (已安装)
- Chromium 浏览器

## 安装步骤 (macOS)

### 1. 克隆项目

```bash
git clone git@github.com:dengbin752/xhs_crawler.git
cd xhs_crawler
```

### 2. 安装依赖

使用系统 Python 3.9 安装依赖：

```bash
/usr/bin/python3 -m pip install -r requirements.txt

# 安装 PyQt5
/usr/bin/python3 -m pip install PyQt5

# 安装 Playwright 浏览器
playwright install chromium
```

### 3. 配置数据库

由于本地 MySQL 已安装，直接执行建表 SQL：

```bash
# 启动 MySQL (如果未启动)
mysql.server start

# 登录并执行建表语句
mysql -u root -p < database/schema.sql
```

### 4. 配置环境变量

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

# 代理配置 (可选)
PROXY_API_URL=
PROXY_USERNAME=
PROXY_PASSWORD=
```

## 运行系统

### 桌面应用模式 (推荐)

```bash
/usr/bin/python3 main.py --gui
```

### 命令行模式

```bash
/usr/bin/python3 main.py -k "关键字" -n 10
```

## 桌面应用使用说明

### 界面功能

1. **扫码登录**
   - 点击"扫码登录"按钮
   - Playwright 浏览器会自动打开小红书官网
   - 用小红书 APP 扫码登录
   - 登录成功后会自动保存 Cookie

2. **笔记关键字输入**
   - 支持多个关键字，用逗号分隔
   - 例如：`美食,旅游,美妆`
   - 系统会按顺序依次搜索每个关键字

3. **评论关键字输入**
   - 支持多个关键字，用逗号分隔
   - 例如：`攻略,推荐`
   - 只采集包含这些关键字的评论

4. **开始/停止采集**
   - 点击"开始采集"按钮开始
   - 点击"停止采集"按钮停止

5. **实时统计显示**
   - 当前关键字
   - 笔记数量
   - 页数
   - 评论数量
   - 总计笔记/评论

### 使用步骤

1. 运行程序：`/usr/bin/python3 main.py --gui`
2. 点击"扫码登录"
3. 在打开的浏览器中用小红书 APP 扫码
4. 登录成功后，输入笔记关键字（多个用逗号分隔）
5. 可选：输入评论关键字进行过滤
6. 点击"开始采集"

### 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| --gui | 使用桌面应用模式 | `/usr/bin/python3 main.py --gui` |
| -k | 笔记关键字 | `-k "美食"` |
| -c | 评论关键字 | `-c "攻略"` |
| -n | 采集数量 | `-n 20` |
| -p | 使用代理 | `-p` |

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
│   └── main_window.py   # PyQt5 主窗口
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

## 常见问题

### Q: 桌面应用启动后闪退?
A: 
1. 确保在终端中运行，不要直接在 Finder 中双击
2. 尝试在新的终端窗口中运行：
   ```bash
   cd /Users/Banny/Documents/projects/xhs_crawler
   /usr/bin/python3 main.py --gui
   ```

### Q: 数据库连接失败?
A: 
1. 确认 MySQL 已启动: `mysql.server start`
2. 检查 .env 中的数据库密码是否正确

### Q: Playwright 启动失败?
A:
```bash
# 重新安装 Playwright
/usr/bin/python3 -m pip install --upgrade playwright
playwright install chromium
```

## 注意事项

1. **合规使用**: 请遵守小红书网站协议，仅用于学习研究
2. **频率控制**: 合理设置请求间隔，避免对平台造成压力
3. **Cookie 管理**: 定期更新 Cookie，保持登录状态
4. **代理质量**: 定期检测代理可用性，及时清理失效代理
