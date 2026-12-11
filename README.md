# FetchFlow

**FetchFlow** 是一个基于 Python + PySide6 的桌面批量下载管理器。支持导入 curl 命令、并发下载、HTTP Range 断点续传、任务暂停/恢复、失败重试和 SQLite 任务持久化。

> 当前版本：0.1.0（首个可运行桌面版）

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
- Python 3.14.8（项目目标环境）；建议使用 64 位 Python
- pip

## 安装与运行

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m fetchflow
```

如果当前终端没有 `py -3.14` 启动器，可使用已安装的 Python 3.14 创建虚拟环境。

## 项目结构

```text
FetchFlow/
├─ src/fetchflow/
│  ├─ __init__.py
│  ├─ __main__.py
│  ├─ app.py
│  ├─ core/
│  │  ├─ __init__.py
│  │  ├─ curl_parser.py
│  │  ├─ database.py
│  │  ├─ downloader.py
│  │  └─ models.py
│  └─ ui/
│     ├─ __init__.py
│     ├─ add_tasks_dialog.py
│     └─ main_window.py
├─ tests/
│  └─ test_curl_parser.py
├─ .gitignore
├─ pyproject.toml
├─ requirements.txt
└─ README.md
```

## 使用方法

1. 启动 FetchFlow。
2. 点击“添加任务”，粘贴 curl 命令；多条命令可逐行粘贴。
3. 选择下载目录并确认。
4. 选中任务后点击“开始”或“开始全部”。
5. 下载中的任务可以暂停、继续或取消；失败任务可以重试。

支持以下输入示例：

```bash
curl.exe -L -C - "https://example.com/archive.zip" -o "archive.zip" -A "FetchFlow"
```

程序不会执行粘贴的 shell 命令，而是解析其中支持的 HTTP 参数并使用 Python requests 发起请求。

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

## 版本规划

- **0.1.0**：桌面基础版、curl 导入、并发下载、暂停/恢复、取消、重试、断点续传、SQLite 持久化。
- **0.2.x**：下载完整性校验、代理与限速、链接检测、任务过滤和日志。
- **0.3.x**：更完善的任务队列、优先级、统计与设置。
- **1.0.0**：稳定性打磨、打包发布和自动更新方案评估。

## License

暂未指定许可证。未经仓库所有者明确选择前，请勿假定本项目采用开源许可证。
