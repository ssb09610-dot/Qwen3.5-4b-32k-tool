# Qwen3.5-4b-32k-tool

这是一个面向 Ollama 和 Open WebUI 的本地工具集，使用自建模型
`qwen3.5:4b-32k`。它不需要付费 API 或在线服务。

当前 MVP 包含两个适合 4B 模型的工具：

1. **CSV 摘要**：统计行数、列名、缺失值和数值范围，不把完整数据发送给模型。
2. **本地文档搜索**：在指定目录内搜索文本，只向模型返回少量匹配片段。

两个工具都使用扁平、简短的参数结构，并会严格检查路径、数字范围、字符长度和文件类型。

## 推荐的第一批功能

| 优先级 | 功能 | 为什么适合 4B 模型 |
| --- | --- | --- |
| 1 | CSV 摘要 | 参数少、输出固定、适合数据分析 |
| 2 | 本地文档搜索 | 不把大规模文档直接塞进上下文 |

模型只负责决定何时调用工具及填写参数；真正的数据读取、文件扫描和数据处理由 Python 工具完成。

## 六个方向的后续规划

| 方向 | 推荐后续功能 | 额外成本或权限 |
| --- | --- | --- |
| 数据分析 | 图表统计、异常检测 | 只需只读数据目录 |
| 自动化 | 文件整理预览、定时提醒 | 需要文件写入权限或定时任务服务 |
| 知识管理 | 本地文档搜索、关键词索引 | 只需只读文档目录 |
| 创意工具 | Mermaid 图表生成、项目脚手架 | 可能需要文件写入权限 |
| 效率工具 | 本地任务数据库 | 需要 SQLite 写入权限 |
| 学习助手 | 从文档生成测验、学习计划 | 只需只读文档或粘贴文本 |

以下功能需要额外集成或授权：

- 日历管理：Google、Microsoft OAuth 或 CalDAV 凭据。
- 邮件整理：IMAP、SMTP 或邮件服务 OAuth。
- 系统监控：主机指标、API 权限或本地代理。
- 云端文件整理：云存储 OAuth 和写入权限。
- 定时提醒：持久运行的调度程序。
- 外部项目部署：构建环境、发布凭据和部署权限。

上述附加能力都不是零成本“一键接入”的功能，应在本地只读 MVP 验证稳定后再开发。

## 项目结构

```text
.
├── open_webui_tools/
│   ├── __init__.py
│   ├── csv_summary.py
│   └── local_document_search.py
├── tests/
│   ├── test_csv_summary.py
│   └── test_local_document_search.py
├── examples/
│   └── sample.csv
├── docs/
│   └── roadmap.md
├── .gitignore
├── LICENSE
├── requirements.txt
└── README.md
```

## 环境要求

- Ollama 中存在 `qwen3.5:4b-32k`
- Open WebUI 已启用 Native function calling
- Python 3.10 或更高版本
- Git 和 GitHub 账户

检查模型：

```bash
ollama list
```

验证：

- `qwen3.5:4b-32k` 出现在输出中。
- Open WebUI 能使用该模型开始聊天。

## 安装并运行

创建虚拟环境并安装依赖：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
```

预期测试结果：

```text
4 passed
```

如果缺少依赖，先重新执行依赖安装命令，不要直接跳过测试。

## 在 Open WebUI 中安装工具

### 1. 准备只读目录

如果 Open WebUI 使用 Docker，可以在 Compose 配置中挂载只读目录：

```yaml
services:
  open-webui:
    volumes:
      - /your/local/data:/data:ro
      - /your/local/documents:/documents:ro
```

开始时务必使用只读挂载：

- `/data` 只放置允许分析的 CSV 文件。
- `/documents` 只放置允许搜索的文本或文档目录。

### 2. 导入 CSV 工具

1. 打开 Open WebUI 的 **Workspace > Tools**。
2. 新建工具。
3. 将 `open_webui_tools/csv_summary.py` 的内容粘贴进去。
4. 在工具的 **Valves** 中设置 `allowed_root` 为 `/data`。
5. 保存并启用工具。

调用参数：

```json
{
  "file_path": "/data/sample.csv",
  "max_rows": 10000
}
```

参数规则：

- `file_path` 必须是绝对路径且位于 `/data` 下。
- `max_rows` 必须是 1 到 100000 的整数。
- 文件必须是 `.csv` 且使用 UTF-8 编码。
- 文件大小不能超过工具配置的最大字节数。

工具返回固定字段：

```text
error
message
row_count
limit_reached
columns
missing_values
numeric_summary
```

### 3. 导入文档搜索工具

1. 再新建一个工具。
2. 将 `open_webui_tools/local_document_search.py` 的内容粘贴进去。
3. 在 **Valves** 中设置 `allowed_root` 为 `/documents`。
4. 保存并启用工具。

调用参数：

```json
{
  "directory": "/documents",
  "query": "quarterly revenue",
  "max_results": 20
}
```

参数规则：

- `directory` 必须是绝对目录且位于 `/documents` 下。
- `query` 必须是 1 到 200 个字符。
- `max_results` 必须是 1 到 100 的整数。
- 支持 `.txt`、`.md`、`.rst`、`.csv`、`.json`、`.yaml` 和 `.yml`。

工具只返回匹配行号、最多 300 字符的片段和文件路径，不返回完整文件。

## Native function calling 设置

打开模型选择器并选择 `qwen3.5:4b-32k`，启用两个工具，然后使用明确的请求：

```text
请对 /data/sample.csv 做摘要。
最多读取 10000 行。
返回列名、缺失值数量和数值列的最小值、最大值及平均值。
```

文档搜索示例：

```text
请在 /documents 中搜索 “quarterly revenue”。
最多返回 20 条匹配结果。
```

工具参数应保持扁平，不要传递嵌套对象、数组或未知字段。

## 错误处理测试

至少测试以下情况：

- 文件不存在。
- 路径位于允许目录之外。
- `max_rows` 是负数、字符串或超过上限。
- `max_results` 是字符串或超过上限。
- 查询为空或超过 200 个字符。
- CSV 不是 UTF-8 编码。
- 文档不是受支持的文本类型。
- 模型发送了未知参数或把字符串放进数字参数。

工具应返回带有 `error` 和 `message` 字段的 JSON，而不是抛出未处理异常。

## 安全规则

- 不要提交 API Key、密码、OAuth 凭据或服务账户 JSON。
- 不要提交个人数据、导出的账单、私密文档或 `.env` 文件。
- 工具只读取允许目录中的文件。
- 两个 MVP 工具都不会移动、删除或覆盖文件。
- Docker 持久化目录应优先使用只读挂载。
- 扩展写入功能前，先使用 dry-run 模式并要求明确确认。

## 安全的 PC 控制工具

可选的 [PC 控制工具](open_webui_tools/pc_control.py)只提供四个操作：

```text
system_status
list_processes
open_url
open_directory
```

工具不接受任意 Shell 命令、不接受 Shell 运算符，也不接受任意可执行文件名。
只读操作不需要桌面集成。打开网址或目录前必须同时满足：

- 在工具 **Valves** 中将 `desktop_enabled` 明确设为 `true`。
- 将 `allowed_directory_root` 设为允许访问的目录边界。
- Open WebUI 所在主机必须提供 `xdg-open` 和桌面会话。
- 网址只能使用 `http` 或 `https`；目录必须真实存在且位于允许根目录下。

Docker 容量器通常不能直接打开宿主机桌面。此时应使用宿主机桌面桥接服务，
不要暴露无约束的 Shell 端点或端口。

Native function calling 参数保持扁平：

```json
{"action":"system_status","target":""}
```

```json
{"action":"open_url","target":"https://example.com"}
```

4B 模型只应传递 `action` 和 `target` 两个参数。未知字段、任意命令、
`file://` 网址、包含凭据的网址以及允许目录之外的路径都必须被拒绝。

## 推送到自己的 GitHub 仓库

进入仓库目录后执行：

### 1. 检查 Git 与远程仓库

```bash
git --version
git --no-pager remote -v
```

验证：

- Git 输出版本号。
- `origin` 指向正确的 GitHub 仓库。

### 2. 初始化主分支

```bash
git init
git switch -c main 2>/dev/null || git switch main
git --no-pager remote add origin https://github.com/ssb09610-dot/Qwen3.5-4b-32k-tool.git 2>/dev/null || true
```

验证：

```bash
git rev-parse --is-inside-work-tree
git branch --show-current
git --no-pager remote -v
```

预期分支为 `main`，远程地址为仓库地址。

### 3. 检查待提交文件

```bash
git --no-pager status --short
git --no-pager diff --stat
```

不要提交：

- `.env` 和环境变量文件。
- 私钥、证书和凭据 JSON。
- `.venv` 虚拟环境。
- 数据、文档、上传文件或导出结果。

发现敏感文件已被暂存时：

```bash
git rm --cached --ignore-unmatch PATH_TO_SENSITIVE_FILE
```

### 4. 暂存并验证

```bash
git add .gitignore README.md README.zh-CN.md LICENSE requirements.txt open_webui_tools tests examples docs
git --no-pager diff --cached --check
git --no-pager diff --cached --stat
git --no-pager diff --cached --name-only
```

检查暂存文件列表中没有密钥、个人数据或隐私文档。

### 5. 提交

```bash
git -c user.name="YOUR_NAME" -c user.email="YOUR_EMAIL" commit \
  -m "Add local CSV and document tools" \
  -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

验证提交：

```bash
git --no-pager show --stat --oneline --decorate HEAD
git --no-pager status --short --branch
```

### 6. 推送

```bash
git push -u origin main
```

验证：

```bash
git --no-pager status --short --branch
git ls-remote --heads origin main
gh repo view ssb09610-dot/Qwen3.5-4b-32k-tool --web
```

`ls-remote` 应返回 `main` 分支的远程提交；GitHub 页面应能看到已提交的文件。

## 许可证

本项目使用 MIT License，详见 [LICENSE](LICENSE)。
