# FetchFlow 架构说明

## 1. 分层结构

```text
PySide6 Application
  ├─ app.py：应用入口、QApplication 和全局 QSS
  └─ UI
      ├─ MainWindow：下载工作台、任务表格、队列调度
      ├─ AddTasksDialog：curl 粘贴、下载目录选择
      ├─ task_filter：搜索和状态筛选纯函数
      └─ theme.py：全局颜色、字体和控件样式
            │
            ▼
Core
  ├─ curl_parser：curl 参数解析
  ├─ downloader：QThread 下载、HTTP Range、重试和临时文件
  ├─ models：任务数据模型与状态
  └─ database：SQLite 任务持久化
```

## 2. UI 页面结构

主窗口采用左侧信息栏 + 右侧工作区布局：标题和引擎状态、四张实时 KPI 卡片、任务工具栏、搜索与状态筛选、任务表格和整体进度。

当前是原生 PySide6 Widgets 页面，不是浏览器静态网页或 WebView。

## 3. 搜索和筛选流程（0.2.0）

1. 用户输入搜索关键词或选择状态。
2. MainWindow 调用 `filter_tasks(tasks, query, status)`。
3. 纯函数返回新的可见任务列表，不修改原始任务集合。
4. 表格仅渲染匹配任务。
5. KPI、队列调度和整体进度仍使用完整任务集合计算。
6. 表格首列使用 Qt UserRole 保存 task.id；批量操作通过 ID 解析任务，避免筛选后可见行索引与原始任务数组错位。

搜索字段：filename、url、directory、error。匹配不区分大小写。

状态过滤值：all、queued、downloading、retrying、paused、completed、failed、cancelled。

## 4. 下载生命周期

1. 用户导入 curl 命令，解析器生成任务对象。
2. MainWindow 将任务写入 SQLite，状态为 queued。
3. 用户点击“开始全部”，调度器根据最大并发数启动 DownloadWorker。
4. Worker 检查临时文件并尝试 Range 请求。
5. 下载完成并通过基础长度检查后，生成最终文件。
6. Worker 发出结果，UI 更新任务、概览和数据库。

## 5. 线程边界

- QWidget 和任务列表更新在 GUI 主线程执行。
- 网络请求和文件写入在 DownloadWorker 线程执行。
- Worker 通过 Qt signals 报告进度、状态和完成结果。
- 搜索筛选为轻量同步纯函数，不访问网络和数据库。

## 6. 当前限制

- 暂不支持 curl 的 --data、自定义请求方法、客户端证书和复杂代理配置。
- 当前并发单位是下载任务，不对单个文件进行多段并行下载。
- 任务数据库会保存完整 URL 和请求头；如含访问令牌，应保护本机用户数据目录。
- 尚无文件哈希校验。
- UI 尚无自动化截图回归测试，需要 Windows 桌面人工验收。
