# 头条号热点到发布自动化

这个项目提供一条合规版自动化链路:

1. 拉取头条热榜
2. 过滤候选话题
3. 可选抓取白名单来源文章详情和图片素材
4. 基于热点事实和提示词生成全新草稿
5. 生成富文本 HTML、摘要、标签等发布元数据
6. 通过网页端自动填写头条后台
7. 支持多账号轮询和 Windows 每日定时任务

## 核心技术实现分析 (从代码层面看)

本系统不仅仅是简单的 API 调用，而是通过三层架构实现了高可靠的自动化流水线。

### 1. 数据提取层 (Extract) - `hotlists.py`
- **数据源**: 直接对接头条官方 PC 端热榜接口 (`/hot-event/hot-board/`)。
- **智能解析**: 内置 `_hot_to_int` 逻辑，能自动将“10.5万”、“1.2亿”等中文热度值转换为标准化数字，支持按热度阈值 (`MIN_HOT_VALUE`) 进行硬过滤。
- **热点筛选**: 支持关键词 (`TOPIC_KEYWORDS`) 命中和黑名单 (`TOPIC_BLOCKLIST`) 排除，确保选题符合账号定位。

### 2. 内容生成层 (Transform) - `generator.py`
- **提示词工程**: 采用 Mustache 风格的模板变量渲染 (`{{topic_title}}`, `{{source_text}}` 等)，将热点事实与 AI 提示词深度融合。
- **双模生成**: 
  - **AI 模式**: 兼容 OpenAI 标准接口，支持自定义模型和超时控制。
  - **保底模式 (`fallback`)**: 当 AI 接口响应失败时，代码内置了一套基于字符串模板的硬逻辑生成器，确保在任何情况下都能产出格式规范的文稿。
- **风控校验**: 在存入草稿前，系统会自动扫描文稿内容。若发现乱码比例过高 (`_looks_corrupted_text`)，将直接熔断并抛出异常，防止低质量内容污染发布页。

### 3. 自动化发布层 (Load/Publish) - `publisher.py`
- **环境隔离**: 使用 Playwright 的 `launch_persistent_context`。每个账号拥有独立的 `user_data_dir`（浏览器指纹和 Session 隔离），实现多账号免登录切换，彻底解决登录态互踢问题。
- **编辑器攻坚**: 头条编辑器基于 `ProseMirror` 富文本框架，普通 `fill` 命令无效。本系统采用了**三重写入策略**:
  1. **HTML 注入**: 尝试直接修改编辑器的 `innerHTML`。
  2. **剪贴板模拟**: 模拟真人的 `ClipboardEvent` 进行 HTML 格式内容的粘贴。
  3. **真人录入模拟**: 作为兜底，模拟键盘敲击 (`_type_text_like_human`)，确保编辑器能够捕获到输入事件。
- **状态回执**: 自动监控页面上的“草稿已保存”提示。若遇到系统弹窗或网络卡顿，代码会自动执行 `_dismiss_editor_overlays` 清理遮罩，确保存储动作完成。

## 边界说明

这个项目不包含以下能力:

- 抓取并搬运第三方文章全文、图片后再洗稿发回平台
- 规避 AI 检测、原创检测、版权检测
- 批量绕过平台风控或权限校验

文章详情抓取功能只允许对白名单来源域名生效，你需要在 `.env` 里明确配置 `ARTICLE_SOURCE_ALLOWLIST`。

## 为什么发布器走网页自动化

根据目前公开可查的头条开放文档，开放平台支持的是头条视频发布，不支持头条文章直发，所以这里采用“登录自己的创作者后台后，用浏览器自动填写”的方式。网页结构变化后可能需要微调选择器或发布地址。

## 快速开始

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[publish]
python -m playwright install chromium
copy .env.example .env
copy accounts.example.json accounts.json
```

## 关键配置

`.env` 里常用项:

- `HOTLIST_API_URL` / `HOTLIST_API_KEY`: 热榜源
- `ARTICLE_SOURCE_ALLOWLIST`: 允许抓取正文的来源域名，多个用逗号分隔
- `OPENAI_API_KEY` / `OPENAI_MODEL`: 文稿生成模型
- `PROMPT_TEMPLATE`: 提示词模板
- `TOUTIAO_MODE`: `draft` 或 `publish`
- `TOUTIAO_CATEGORY`: 默认分类
- `TOUTIAO_DEFAULT_TAGS`: 默认标签
- `TOUTIAO_ACCOUNTS_FILE`: 多账号配置文件
- `TOUTIAO_SCHEDULE_STATE`: 轮询账号状态文件

## 多账号配置

把 [accounts.example.json](/D:/item/toutiao/accounts.example.json) 复制为 `accounts.json`，再填上你的 5 个账号。

字段说明:

- `name`: 账号名
- `user_data_dir`: 该账号独立浏览器登录态目录
- `mode`: `draft` 或 `publish`
- `enabled`: 是否启用

## 命令

拉取热点:

```bash
python -m toutiao_pipeline fetch-topics
```

抓取白名单来源文章详情:

```bash
python -m toutiao_pipeline fetch-article --url https://your-domain.com/post/123
python -m toutiao_pipeline fetch-article --topics-file output/topics/topics-xxx.json --index 0
```

生成草稿:

```bash
python -m toutiao_pipeline generate --index 0
python -m toutiao_pipeline generate --index 0 --article-file output/articles/foo/article.json
```

初始化账号登录态:

```bash
python -m toutiao_pipeline init-account --account acc1
```

发布到指定账号:

```bash
python -m toutiao_pipeline publish --account acc1
```

按轮询账号执行整条链路:

```bash
python -m toutiao_pipeline run-rotating --index 0
```

安装 Windows 每日定时任务:

```bash
python -m toutiao_pipeline install-task --task-name ToutiaoPipelineDaily --time 09:00 --index 0
```

## 发布侧当前会自动准备的字段

- 标题
- 正文 Markdown
- 正文富文本 HTML
- 摘要
- 标签
- 分类
- 文内图片和封面候选图片路径

实际填写时，头条页面上当前能找到对应输入框/上传控件的字段会被自动写入。

## 输出结构

```text
output/
  topics/
  articles/
  drafts/
  scheduler/
```

`articles/` 下保存正文提取结果和已下载图片，`drafts/` 下保存 Markdown 与发布元数据 JSON。

## 提示词模板变量

- `{{topic_title}}`
- `{{topic_hot}}`
- `{{topic_url}}`
- `{{topic_cover}}`
- `{{today}}`
- `{{source_title}}`
- `{{source_summary}}`
- `{{source_text}}`
