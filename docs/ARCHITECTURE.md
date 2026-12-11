# FetchFlow 架构说明

## 1. 分层结构

```text
PySide6 Application
  ├─ app.py：应用入口、QApplication 和全局 QSS
  └─ UI
      ├─ MainWindow：下载工作台、任务表格、队列调度
      ├─ AddTasksDialog：curl 粘贴、下载目录选择
      └─ theme.py：全局颜色、字体、控件和状态样式
            │
            ▼
Core
  ├─ curl_parser：将支持的 curl 参数转换为 DownloadTask
  ├─ downloader：QThread 工作线程、HTTP Range、重试和临时文件
  ├─ models：任务数据模型与状态
  └─ database：SQLite 任务持久化
```

## 2. UI 结构（0.2.0）

主窗口采用左侧信息栏 + 右侧工作区布局。

- 左侧信息栏：品牌、当前工作区、本地引擎状态、版本。
- 顶部标题区：页面标题、说明和引擎状态。
- KPI 概览：任务总数、活动任务、完成任务、失败任务。
- 任务面板：操作工具栏、任务表格和整体进度。
- 添加任务对话框：curl 命令输入、保存目录和安全提示。

视觉规范和交互细节见 [UI_DESIGN.md](UI_DESIGN.md)。

## 3. 下载生命周期

1. 用户导入 curl 命令，解析器生成任务对象。
2. MainWindow 将任务写入 SQLite，状态为 queued。
3. 用户点击“开始全部”，调度器根据最大并发数启动 DownloadWorker。
4. Worker 检查同名临时文件；存在时尝试发送 Range 请求。
5. 收到 206 时追加写入；服务器返回 200 时从头覆盖临时文件。
6. 下载完成并通过长度检查后，使用原子替换生成最终文件。
7. Worker 发出任务结果，UI 更新状态、KPI、进度条并保存数据库。

## 4. 任务状态

- queued：等待调度
- downloading：正在下载
- retrying：等待重试
- paused：暂停或应用重启后等待用户恢复
- cancelled：已取消；临时文件保留，可继续
- completed：下载完成
- failed：达到重试上限

## 5. 线程边界

- 所有 QWidget 和任务列表 UI 更新都在 GUI 主线程执行。
- 网络请求和文件写入只在 DownloadWorker 线程执行。
- Worker 通过 Qt signals 报告进度、状态和完成结果。
- SQLite Repository 使用短连接和事务保存任务快照。

## 6. 视觉系统实现

- `ui/theme.py` 提供 `APP_QSS`，由 `app.py` 在 QApplication 创建后统一应用。
- 主窗口和对话框仅使用 Qt Widgets 与布局管理器，不依赖 WebView。
- KPI 数据由 DownloadTask 状态实时计算，未设置静态演示数值。
- 0.2.0 暂不实现历史、设置等未落地页面，避免出现不可用导航入口。

## 7. 当前限制

- 暂不支持 curl 的 --data、自定义请求方法、客户端证书和复杂代理配置。
- 当前并发单位是“下载任务”，暂不对单个文件进行多段并行下载。
- 任务数据库会保存完整 URL 和请求头；如果链接或 Cookie 含访问令牌，应保护本机用户数据目录。
- 目前不提供文件哈希校验；HTTP Content-Length 与 HTML 响应检查只是基础完整性保护。
- 暂停操作在当前网络读取块结束后生效，具体响应时间受服务器和网络影响。
- UI 尚无自动化截图回归测试；需要在 Windows 桌面环境人工验收字体、缩放、窄窗口和长文件名表现。
