# FetchFlow

**FetchFlow** 是一个基于 Python + PySide6 的 Windows 桌面批量下载管理器。通过粘贴一条或多条 `curl` / `curl.exe` 命令创建下载任务，支持并发下载、断点续传、暂停恢复、失败重试和 SQLite 任务持久化。

> **当前开发版本：0.2.0** — 深色座舱风格桌面工作台

## 0.2.0 界面与交互

- 石墨黑背景、分层深色卡片与克制的橙色强调色
- 左侧工作区信息栏、顶部页面标题和下载引擎状态
- 总任务数、进行中、已完成、失败任务四张实时概览卡片
- 带进度条的任务表格，展示状态、速度、剩余时间和保存位置
- **任务搜索**：按文件名、下载链接、保存路径和错误信息进行不区分大小写的搜索
- **状态筛选**：全部、等待中、下载中、重试中、已暂停、已完成、下载失败、已取消
- 搜索与状态筛选可组合使用；筛选只影响列表展示，不会改变真实任务队列和概览统计
- 重新设计的 curl 导入对话框

桌面程序是 **PySide6 原生 UI**。仓库另提供可在浏览器直接打开的 [独立 HTML 静态预览](preview/index.html)，用于查看视觉与基础交互；预览数据为演示数据，不连接真实下载引擎。详见 [静态预览说明](docs/STATIC_PREVIEW.md) 与 [UI 设计文档](docs/UI_DESIGN.md)。

## 功能

- 粘贴一条或多条 `curl` / `curl.exe` 命令创建下载任务
- 解析 URL、`-o/--output`、`-H/--header`、`-A/--user-agent`、`-e/--referer`、`-b/--cookie`
- 多任务并发下载，默认最多 5 个任务同时运行
- 独立任务进度、速度和剩余时间
- 暂停、继续、取消和失败重试
- HTTP Range 断点续传；服务器不支持续传时自动从头下载
- 下载文件先写入 `.part`，成功后再原子替换为目标文件
- SQLite 保存任务，应用重启后可恢复未完成任务
- 文件名冲突检测，避免静默覆盖

## 环境要求

- Windows 10/11（其他支持 Qt 的桌面系统也可尝试）
- Python 3.14.8（当前目标开发环境）；建议使用 64 位 Python
- pip

## 安装与运行

```powershell
git clone https://github.com/zt1115798334/FetchFlow.git
cd FetchFlow
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m fetchflow
```

## 使用方法

1. 点击“添加下载”，粘贴 curl 命令；多条命令可一次粘贴。
2. 选择下载目录并点击“解析并添加任务”。
3. 检查任务列表，点击“开始全部”启动队列。
4. 使用搜索框查找文件名、URL、保存路径或错误信息。
5. 使用状态下拉框筛选任务；也可以同时输入关键词和选择状态。
6. 选中任务后可暂停、继续或取消；失败任务可以重试。

示例：

```bash
curl.exe -L -C - "https://example.com/archive.zip" -o "archive.zip" -A "FetchFlow"
```

程序不会执行粘贴的 shell 命令，而是解析其中支持的 HTTP 参数并使用 Python requests 发起请求。

## 项目结构

```text
FetchFlow/
├─ docs/
│  ├─ ARCHITECTURE.md
│  └─ UI_DESIGN.md
├─ src/fetchflow/
│  ├─ core/
│  ├─ ui/
│  │  ├─ add_tasks_dialog.py
│  │  ├─ main_window.py
│  │  ├─ task_filter.py      # 搜索和状态筛选
│  │  └─ theme.py
│  ├─ app.py
│  └─ __main__.py
├─ tests/
│  ├─ test_curl_parser.py
│  ├─ test_database.py
│  └─ test_task_filter.py
├─ .github/workflows/tests.yml
├─ CHANGELOG.md
└─ README.md
```

## 数据与安全

- 默认数据库保存在系统用户数据目录下的 `FetchFlow/fetchflow.db`。
- 下载临时文件使用目标文件名加 `.part` 后缀。
- Cookie、Authorization 和含令牌的 URL 可能包含敏感信息。数据库保存在本机，请勿公开上传或分享数据库文件、日志或原始 curl 链接。
- 不支持的 curl 参数会被忽略；请检查导入后的文件名和任务信息。
- 断点续传依赖服务器正确支持 HTTP Range。若服务器忽略 Range，程序会自动覆盖临时文件并重新下载。

## 开发与测试

```powershell
pip install -e .[dev]
pytest
```

CI 在 Windows 环境使用 Python 3.12、3.13 和 3.14 运行测试。自动化测试通过不等于已完成人工 GUI 视觉验收。

## 版本规划

- **0.1.0**：基础桌面版、curl 导入、并发下载、暂停/恢复、取消、重试、断点续传、SQLite 持久化。
- **0.2.0**：座舱风格桌面工作台、实时概览卡片、任务搜索与状态筛选、任务进度视觉优化、curl 导入对话框改版。
- **后续 0.2.x**：下载历史、任务详情与日志面板、设置页面、下载完整性校验、代理与限速。
- **1.0.0**：稳定性打磨、Windows 安装包与自动更新方案评估。

## License

暂未指定许可证。未经仓库所有者明确选择前，请勿假定本项目采用开源许可证。
