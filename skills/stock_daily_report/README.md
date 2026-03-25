# 股票日报自动配置说明

## 📋 配置概览

### 定时任务时间
- **上午场：** 10:30（早盘后 30 分钟）
- **下午场：** 14:30（午后时段）

### 脚本位置
- **主脚本：** `~/.openclaw/workspace/scripts/stock_daily_v2.py`
- **日志文件：** `~/.openclaw/workspace/data/stocks/stock_daily.log`
- **Cron 日志：** `~/.openclaw/workspace/data/stocks/cron.log`

---

## 🎯 数据获取策略（短期 + 中期方案）

### 中期方案：AkShare + 重试机制
```python
# 核心接口
ak.stock_zh_index_daily()        # 指数行情
ak.stock_hsgt_fund_flow_summary_em()  # 北向资金 + 涨跌家数
ak.stock_sector_fund_flow_summary()   # 板块资金流

# 重试配置
- 最大重试次数：3 次
- 重试延迟：2-3.5 秒（随机）
```

### 短期方案：东方财富爬虫（降级方案）
当 AkShare 接口失败时，自动降级到东方财富 API 爬虫：
```python
# 行业板块 API
https://push2.eastmoney.com/api/qt/clist/get?fs=m:90+t:2+f:!50

# 概念板块 API
https://push2.eastmoney.com/api/qt/clist/get?fs=m:90+t:3

# 反爬应对
- 指数退避重试：5s → 10s → 20s → 40s
- User-Agent 伪装
- Referer 设置
- 请求间隔：3 秒以上
```

---

## 📊 数据源优先级

```
1. AkShare 官方接口（首选）
   ↓ 失败
2. 东方财富直接 API 爬虫（降级）
   ↓ 失败
3. 返回"数据暂缺"，继续生成报告
```

---

## 🔧 手动测试

### 测试上午场报告
```bash
cd ~/.openclaw/workspace
python3 scripts/stock_daily_v2.py --session morning
```

### 测试下午场报告
```bash
cd ~/.openclaw/workspace
python3 scripts/stock_daily_v2.py --session afternoon
```

### 查看日志
```bash
tail -50 ~/.openclaw/workspace/data/stocks/stock_daily.log
tail -50 ~/.openclaw/workspace/data/stocks/cron.log
```

---

## 📝 Crontab 配置

```bash
# 查看当前配置
crontab -l

# 编辑配置
crontab -e
```

### 当前配置
```cron
# 股票日报 - 上午 10:30
30 10 * * * cd ~/.openclaw/workspace && /usr/bin/python3 scripts/stock_daily_v2.py --session morning >> data/stocks/cron.log 2>&1

# 股票日报 - 下午 14:30
30 14 * * * cd ~/.openclaw/workspace && /usr/bin/python3 scripts/stock_daily_v2.py --session afternoon >> data/stocks/cron.log 2>&1
```

---

## ⚠️ 常见问题

### 1. AkShare 连接失败
**现象：** `Connection aborted.` 错误  
**原因：** 东方财富服务器限流或网络波动  
**解决：** 
- 自动重试 3 次
- 失败后自动降级到爬虫方案
- 如持续失败，等待 5-10 分钟后手动重试

### 2. 爬虫被反爬
**现象：** HTTP 403 或连接重置  
**解决：**
- 脚本已内置指数退避重试（最长等待约 40 秒）
- 增加请求间隔到 3-5 秒
- 避免短时间内多次手动测试

### 3. 飞书推送失败
**现象：** webhook 返回错误  
**检查：**
```bash
# 测试 webhook
curl -X POST "https://open.feishu.cn/open-apis/bot/v2/hook/ce1a09ab-e014-4c2f-b0f1-23cebc934cae" \
  -H "Content-Type: application/json" \
  -d '{"msg_type":"text","content":{"text":"test"}}'
```

---

## 📈 输出示例

```
📊 A 股板块资金流日报 (2026-03-25)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

一、大盘概览
- 沪深 300：4474.72 (+1.28%)
- 市场情绪：[震荡]，建议 [精选个股]
- 涨跌家数：涨 2917 / 跌 323

二、资金流向
- 北向资金：净流入 50.23 亿

📈 行业板块资金流 TOP5
  1. 通信：+55.33 亿
  2. 电子：+54.45 亿
  3. 有色金属：+42.99 亿
  ...

📉 行业板块资金流后 5 名
  ...

三、重点关注板块
1️⃣ 沪深 300
- 5 日线：站上（4450.20）
- 策略：可以关注反弹机会

2️⃣ AI/科技板块
- 资金：净流入 12.34 亿
- 策略：资金流入，可以关注

四、操作建议
- 仓位：3-5 成（大盘企稳 + 资金流入）
- 关注：AI、科技主线
- 规避：高位题材股

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 数据来源：akshare + 东方财富爬虫 | 板块数据：eastmoney_web
⏰ 更新时间：2026-03-25 10:30
⚠️ 风险提示：以上仅供参考，不构成投资建议。股市有风险，入市需谨慎。
```

---

## 🔄 更新历史

- **2026-03-25：** 创建优化版本 v2
  - 添加 AkShare 重试机制（3 次）
  - 添加东方财富爬虫降级方案
  - 调整定时任务时间为 10:30 和 14:30
  - 增强反爬应对（指数退避）

---

## 📞 维护

如需调整时间或配置，编辑 crontab：
```bash
crontab -e
```

修改后验证：
```bash
crontab -l
```

查看执行状态：
```bash
tail -f ~/.openclaw/workspace/data/stocks/cron.log
```
