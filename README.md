## 启动 Worker

在项目根目录运行 `uv run worker`。Worker 自动读取项目的 `.env`，保留终端中已设置的环境变量。

Worker 连接本地 Temporal 服务（`localhost:7233`）。如果服务尚未运行，在另一个终端执行 `temporal server start-dev`。
