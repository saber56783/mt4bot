# Market Monitor Bot - Public Market Data + WxPusher

基于 FastAPI 的市场行情监控机器人，支持 Binance WebSocket 和 Yahoo Finance 数据源，通过 WxPusher 推送价格波动提醒。

## 功能特性

- 🔄 **多数据源支持**
  - Binance WebSocket (BTCUSDT 实时行情)
  - Yahoo Finance API (XAUUSD 黄金期货, NAS100 纳指100)
- 📊 **智能监控**
  - 可配置的波动阈值
  - 滑动窗口统计（默认5分钟）
  - 同向去重冷却（默认10分钟）
- 📱 **即时推送**
  - WxPusher 微信推送
  - 支持多用户推送
- 🐳 **容器化部署**
  - Docker & Docker Compose 支持
  - 健康检查 `/healthz` 端点
- 🧪 **测试支持**
  - `/test/push` 测试推送端点

## 快速开始

### 1. 环境准备

确保已安装：
- Docker
- Docker Compose

### 2. 配置文件

复制环境变量模板：
```bash
cp .env.example .env
```

编辑 `.env` 文件，配置必要参数：
```env
# 监控标的
SYMBOLS=XAUUSD,BTCUSDT,NAS100

# 阈值设置（百分比）
THRESHOLDS=XAUUSD:0.30 BTCUSDT:1.00 NAS100:0.50

# WxPusher 配置（必填）
WXPUSHER_APP_TOKEN=AT_your_app_token_here
WXPUSHER_UIDS=UID_your_uid_here
```

### 3. 一键启动

```bash
# 构建并启动
docker compose up -d

# 查看日志
docker compose logs -f market-bot
```

### 4. 验证运行

访问健康检查端点：
```bash
curl http://localhost:8088/healthz
```

预期返回：
```json
{
  "ok": true,
  "timestamp": "2024-01-01T12:00:00.000Z",
  "symbols": [
    {
      "symbol": "BTCUSDT",
      "last_price": 43250.5,
      "last_update": "2024-01-01T12:00:00.000Z"
    }
  ]
}
```

### 5. 测试推送

```bash
# 测试推送功能
curl "http://localhost:8088/test/push?symbol=BTCUSDT&direction=up&change_pct=1.5"
```

## 配置说明

### 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `SYMBOLS` | XAUUSD,BTCUSDT,NAS100 | 监控品种（逗号分隔） |
| `WINDOW_SEC` | 300 | 价格统计窗口（秒） |
| `DEDUP_SEC` | 600 | 同向去重冷却时间（秒） |
| `POLL_INTERVAL_SEC` | 2 | Yahoo 数据轮询间隔（秒） |
| `THRESHOLDS` | 见下文 | 各品种阈值配置 |
| `WXPUSHER_APP_TOKEN` | - | WxPusher 应用Token |
| `WXPUSHER_UIDS` | - | WxPusher 用户UID（逗号分隔） |

### 阈值配置

格式：`品种:阈值`（空格分隔多个）
```env
THRESHOLDS=XAUUSD:0.30 BTCUSDT:1.00 NAS100:0.50
```

### 支持的品种

| 代码 | 说明 | 数据源 |
|------|------|--------|
| `BTCUSDT` | 比特币/泰达币 | Binance WebSocket |
| `XAUUSD` | 黄金/美元 | Yahoo Finance (GC=F) |
| `NAS100` | 纳斯达克100指数 | Yahoo Finance (^NDX) |

## WxPusher 配置

1. 访问 [WxPusher 官网](https://wxpusher.zjiecode.com/)
2. 创建应用获取 `AppToken`
3. 获取你的 `UID`（关注公众号后查看）
4. 配置到 `.env` 文件中

## 常见问题排查

### 1. Docker Desktop 问题（Windows）

确保 Docker Desktop 使用 Linux 容器模式：
- 打开 Docker Desktop
- 设置 → General → 确保 "Use the WSL 2 based engine" 已勾选

### 2. 端口占用

如果 8088 端口被占用，修改 `docker-compose.yml`：
```yaml
ports:
  - "8089:8088"  # 修改为其他端口
```

### 3. 网络连接问题

检查容器网络连接：
```bash
# 进入容器
docker compose exec market-bot bash

# 测试网络连接
curl -I https://stream.binance.com
curl -I https://query1.finance.yahoo.com
```

### 4. WxPusher 推送失败

检查配置：
1. 确认 `WXPUSHER_APP_TOKEN` 正确
2. 确认 `WXPUSHER_UIDS` 格式正确（逗号分隔，无空格）
3. 使用测试端点验证：`curl "http://localhost:8088/test/push"`

### 5. 数据更新异常

查看日志排查：
```bash
docker compose logs -f market-bot
```

关注以下日志：
- `Binance WebSocket` 连接状态
- `Yahoo poller` 数据获取情况
- `PriceMonitor` 阈值检测

## 开发调试

### 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8088 --reload
```

### 测试快速触发

临时降低阈值进行测试：
```env
# 测试用低阈值
THRESHOLDS=XAUUSD:0.01 BTCUSDT:0.01 NAS100:0.01
```

### API 文档

启动服务后访问：
- Swagger UI: http://localhost:8088/docs
- ReDoc: http://localhost:8088/redoc

## 项目结构

```
.
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 主应用
│   ├── data_sources.py      # 数据源（Binance + Yahoo）
│   ├── notification.py      # WxPusher 通知
│   └── monitor.py           # 价格监控逻辑
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！