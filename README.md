# 头条矩阵控制中心 (Toutiao Matrix Control Center)

这是一个全栈自动化平台，旨在通过 AI 驱动的流水线实现头条号热点监控、内容生成、合规审计及自动化发布。

## 🌟 核心特性

- **全栈架构**: 
  - **前端 (Next.js 15)**: 提供极简、现代化的管理后台，支持仪表盘监控、实时日志、热点追踪、账号管理等。
  - **后端 (FastAPI)**: 高性能异步 API 服务，驱动核心自动化逻辑。
- **自动化流水线**:
  1. **热点发现**: 实时拉取头条热榜，智能解析热度及趋势。
  2. **内容创作**: 基于 LLM (OpenAI/DeepSeek) 的提示词工程，结合热点素材生成高质量文稿。
  3. **合规审计与风控拦截**: 内置风控字典与多模型交叉验证，实现内容风险拦截及敏感词合规重写。
  4. **自动发布**: 基于 Playwright 的浏览器自动化发布，支持多账号 Session 隔离。
- **监控与运维系统**: 
  - **全链路追踪 (Trace)**: 追踪从热点采集到最终发布的每一次任务状态，异常步骤可追溯。
  - **模型调用日志**: 精确记录 LLM 调用的 Prompt、Response 及 Token 消耗。
  - **反馈与风控大盘**: 集中式展现平台拦截记录及系统监控报表。
- **多账号与数据存储**: 独立的浏览器指纹隔离，并依托 SQLite/JSON 等方式进行轻量级的数据持久化。

## 🏗️ 项目结构

```text
toutiao/
├── backend/            # FastAPI 后端服务
│   ├── src/           # 核心业务逻辑
│   └── run_api.py     # API 启动入口
├── frontend/           # Next.js 前端应用
│   ├── src/app/       # 页面路由
│   └── components/    # UI 组件库
├── output/             # 自动化产出物 (热点、草稿、图片等)
├── scripts/            # 辅助脚本
└── package.json        # 全栈启动配置
```

## 🚀 快速开始

### 1. 环境准备

确保已安装 Python 3.10+ 和 Node.js 18+。

```bash
# 1. 安装全栈依赖 (包含 Python 后端和 Node.js 前端)
npm run install:all

# 2. 安装浏览器执行环境
python -m playwright install chromium

# 3. 配置文件准备
copy .env.example .env
copy accounts.example.json accounts.json
```

### 2. 启动项目

在根目录下运行以下命令，将同时启动后端 API (Port 8000) 和前端 Dashboard (Port 3000):

```bash
npm run dev
```

启动后访问: [http://localhost:3000](http://localhost:3000)

## 编码约定

为避免 Windows 下中文乱码，仓库默认统一使用 UTF-8。

- Windows 启动优先使用 `start_toutiao.bat`
- 日常自检可以运行 `npm run check:encoding`
- 详细约定见 [ENCODING.md](./ENCODING.md)

## 🛠️ 后端 CLI 命令 (高级用法)

如果您偏好使用命令行，可以使用 `toutiao_pipeline` 模块：

- **拉取热点**: `python -m toutiao_pipeline fetch-topics`
- **初始化账号**: `python -m toutiao_pipeline init-account --account acc1`
- **一键运行轮询**: `python -m toutiao_pipeline run-rotating --index 0`

## ⚙️ 关键配置 (.env)

- `OPENAI_API_KEY`: AI 生成所需密钥。
- `HOTLIST_API_URL`: 头条热点接口地址。
- `ARTICLE_SOURCE_ALLOWLIST`: 允许抓取素材的域名白名单。

## 🤝 贡献与反馈

如果您在使用过程中遇到问题，请参考 `LESSONS-2026-04-18.md` 中的开发记录。
