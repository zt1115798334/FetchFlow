# FetchFlow 架构说明

## 分层

```text
PySide6 UI
  ├─ MainWindow：任务列表、操作按钮、并发调度
  └─ AddTasksDialog：粘贴 curl、选择下载目录
        │
        ▼
Core
  ├─ curl_parser：将支持的 curl 参数转换为 DownloadTask
  ├─ downloader：QThread 工作线程、HTTP Range、重试和临时文件
  ├─ models：任务数据模型与状态
  └─ database：SQLite 任务持久化
```

## 下载生命周期

1. 用户导入 curl 命令，解析器生成任务对象。
2. MainWindow 将任务写入 SQLite，状态为 queued。
3. 调度器根据最大并发数启动 DownloadWorker。
4. Worker 检查同名临时文件；存在时尝试发送 Range 请求。
5. 收到 206 时追加写入；服务器返回 200 时从头覆盖临时文件。
6. 下载完成并通过长度检查后，使用原子替换生成最终文件。
7. Worker 发出任务结果，UI 更新状态并保存数据库。

## 任务状态

- queued：等待调度
- downloading：正在下载
- retrying：等待重试
- paused：暂停或应用重启后等待用户恢复
- cancelled：已取消；临时文件保留，可继续
- completed：下载完成
- failed：达到重试上限

## 线程边界

- 所有 QWidget 和任务列表 UI 更新都在 GUI 主线程执行。
- 网络请求和文件写入只在 DownloadWorker 线程执行。
- Worker 通过 Qt signals 报告进度、状态和完成结果。
- SQLite Repository 使用短连接和事务保存任务快照。

## 当前限制

- 暂不支持 curl 的 --data、--form、自定义请求方法、客户端证书和复杂代理配置。
- 当前并发单位是“下载任务”，暂不对单个文件进行多段并行下载。
- 任务数据库会保存完整 URL 和请求头；如果链接或 Cookie 含访问令牌，应保护本机用户数据目录。
- 目前不提供文件哈希校验；HTTP Content-Length 与 HTML 响应检查只是基础完整性保护。
- 暂停操作在当前网络读取块结束后生效，具体响应时间受服务器和网络影响。
