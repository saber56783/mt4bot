# Market Monitor WxPusher Service

该项目提供一个基于 FastAPI 的行情监控服务，通过公共行情源获取 XAUUSD、BTCUSDT、NAS100 行情，并在触发阈值时使用 WxPusher 发送通知。项目支持 Docker 一键部署与多种可配置策略。

## 功能概述
- Binance WebSocket (`aggTrade`) 实时订阅 BTCUSDT 行情。
- Yahoo Finance Quote API 定期轮询 XAUUSD 与 NAS100 行情，可配置轮询周期，并支持备用适配器机制。
- 统一的异步行情抽象层，支持主源/备用源切换、自动退避与重连。
- 内存滑动窗口与阈值检测，默认 5 分钟窗口，XAUUSD 0.3%，BTC 1.0%，NAS100 0.5%。
- 10 分钟同向去重策略，避免重复通知。
- WxPusher Markdown 模板通知，包含品种、方向、涨跌幅、现价与北京时间。
- `/healthz` 健康检查与 `/metrics` 行情指标接口。
- Dockerfile 与 docker-compose.yml，支持容器化部署。

## 快速开始

### 1. 环境变量
通过以下环境变量自定义服务行为：

| 变量 | 默认值 | 说明 |
| ---- | ------ | ---- |
| `WXPUSHER_APP_TOKEN` | (无) | WxPusher 应用 token，未设置时仅记录日志不发送通知。 |
| `WXPUSHER_UIDS` | (无) | 以逗号分隔的 UID 列表。 |
| `SYMBOLS` | `XAUUSD,BTCUSDT,NAS100` | 需要监控的品种列表。 |
| `WINDOW_SEC` | `300` | 滑动窗口长度（秒）。 |
| `DEDUP_SEC` | `600` | 同向去重时间（秒）。 |
| `THRESHOLDS` | `XAUUSD:0.3;BTCUSDT:1.0;NAS100:0.5` | 各品种阈值设置，单位为百分比。 |
| `POLL_INTERVAL_SEC` | `2` | 轮询型行情源的间隔（秒）。 |
| `DATA_SOURCES` | `btc:binance;gold:yahoo;nas100:yahoo` | 品种对应的行情适配器，支持主备以逗号或竖线分隔。 |

> `DATA_SOURCES` 中支持以下别名：`btc`/`btcusdt`、`gold`/`xauusd`、`nas100`/`ndx`。例如 `gold:yahoo,jin10` 表示首选 Yahoo，失败后切换到 `jin10` 适配器（需实现对应适配器）。

### 2. 本地运行
```bash
pip install -r requirements.txt
export WXPUSHER_APP_TOKEN=YOUR_TOKEN
export WXPUSHER_UIDS=UID_xxx
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 3. Docker 部署
```bash
docker-compose up --build
```

### 4. 接口
- `GET /healthz`：健康检查。
- `GET /metrics`：返回当前窗口内的基础行情指标及涨跌幅。

## 目录结构
```
app/
  adapters/      # 行情源适配器
  services/      # 通知、行情监控服务
  utils/         # 工具方法与日志配置
  config.py      # 环境配置解析
  main.py        # FastAPI 入口
```

## 注意事项
- 服务启动后会为每个品种创建异步任务，持续监听或轮询行情。
- 当网络波动导致连接中断时，适配器会采用指数退避并尝试切换到备用源。
- 如未配置 WxPusher 凭据，将不会发送通知，但阈值事件会在日志中记录。

## 许可
MIT
