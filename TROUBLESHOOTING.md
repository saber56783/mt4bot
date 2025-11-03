# 故障排查指南

## Docker 相关问题

### 1. 构建失败

**问题**: `apt-get update` 或 `pip install` 失败
**解决方案**:
```bash
# 检查网络连接
ping google.com

# 使用国内镜像源（可选）
# 编辑 Dockerfile，添加国内 pip 源
RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple/ --no-cache-dir -r requirements.txt
```

### 2. 容器启动失败

**问题**: 容器无法启动或立即退出
**解决方案**:
```bash
# 查看详细日志
docker compose logs market-bot

# 检查配置文件
cat .env

# 手动启动调试
docker run -it --rm --env-file .env -p 8088:8088 market-bot bash
```

### 3. 健康检查失败

**问题**: `/healthz` 端点不可访问
**解决方案**:
```bash
# 检查端口是否正确
curl http://localhost:8088/healthz

# 检查容器内服务
docker compose exec market-bot curl http://127.0.0.1:8088/healthz
```

## 应用相关问题

### 1. WxPusher 推送失败

**问题**: 消息无法发送
**排查步骤**:
1. 检查 `.env` 配置：
   ```bash
   grep WXPUSHER .env
   ```
2. 验证 Token 和 UID：
   ```bash
   # 使用测试端点
   curl "http://localhost:8088/test/push?symbol=BTCUSDT&direction=up&change_pct=1.5"
   ```
3. 查看日志：
   ```bash
   docker compose logs -f market-bot | grep -i wxpusher
   ```

### 2. 数据源连接问题

**Binance WebSocket**:
```bash
# 检查网络连接
curl -I https://stream.binance.com

# 查看相关日志
docker compose logs -f market-bot | grep -i binance
```

**Yahoo Finance**:
```bash
# 测试 Yahoo API
curl "https://query1.finance.yahoo.com/v8/finance/chart/GC=F"

# 查看相关日志
docker compose logs -f market-bot | grep -i yahoo
```

### 3. 阈值触发异常

**问题**: 价格波动但不触发通知
**排查步骤**:
1. 检查阈值配置：
   ```bash
   grep THRESHOLDS .env
   ```
2. 降低阈值测试：
   ```bash
   # 修改 .env 中的阈值为 0.01 进行测试
   THRESHOLDS=XAUUSD:0.01 BTCUSDT:0.01 NAS100:0.01
   ```
3. 重启服务：
   ```bash
   docker compose restart market-bot
   ```

## Windows Docker Desktop 问题

### 1. WSL2 问题

**错误**: `Error response from daemon: driver failed programming external connectivity`
**解决方案**:
```powershell
# 重启 WSL 服务
wsl --shutdown
# 重新启动 Docker Desktop
```

### 2. 端口占用

**错误**: `Port 8088 is already in use`
**解决方案**:
```powershell
# 查看端口占用
netstat -ano | findstr :8088

# 修改 docker-compose.yml 中的端口映射
ports:
  - "8089:8088"  # 改为其他端口
```

### 3. 内存不足

**错误**: Container exited due to memory limit
**解决方案**:
- 在 Docker Desktop 中增加内存分配
- 或者关闭其他不必要的容器

## 日志分析

### 关键日志关键词

```bash
# 查看所有日志
docker compose logs -f market-bot

# 过滤特定信息
docker compose logs -f market-bot | grep -i error
docker compose logs -f market-bot | grep -i threshold
docker compose logs -f market-bot | grep -i notification
```

### 日志级别调整

如需更详细的调试信息，可以修改 `app/main.py`:
```python
# 将日志级别改为 DEBUG
logging.basicConfig(level=logging.DEBUG, ...)
```

## 性能优化

### 1. 减少轮询频率

```env
# 降低 Yahoo Finance 轮询频率
POLL_INTERVAL_SEC=5
```

### 2. 优化去重时间

```env
# 根据实际需求调整去重时间
DEDUP_SEC=300  # 5分钟去重
```

## 联系支持

如果以上解决方案都无法解决您的问题，请提供以下信息：

1. 系统信息：`docker --version` 和 `docker compose version`
2. 错误日志：`docker compose logs market-bot`
3. 配置文件：`.env`（请隐藏敏感信息）
4. 复现步骤

这样可以帮助快速定位和解决问题。