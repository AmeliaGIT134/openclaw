# 📊 股票日报自动生成 Skill

## 🧠 Skill 概述

**Skill 名称：** stock_daily_report  
**功能：** 每天自动生成 A 股板块资金流日报，包含大盘分析、资金流向、操作建议

**核心价值：**
- 📈 实时获取沪深 300 指数、板块资金流、北向资金数据
- 💡 智能分析市场情绪，提供仓位建议和关注板块
- ⚡ 支持 AkShare API + 东方财富爬虫双数据源，稳定可靠
- 📅 定时执行（上午 10:30 + 下午 14:30），自动化推送

## 🛠️ 功能特性

### 1. 数据获取（短期 + 中期方案）
- **AkShare API（中期方案）**：获取官方指数、板块资金流数据
- **东方财富爬虫（短期方案）**：自动降级，确保数据不中断
- **智能重试机制**：AkShare 接口失败时自动重试 3 次
- **反爬应对**：指数退避策略，避免被封禁

### 2. 报告内容
- **大盘概览**：沪深 300 指数涨跌、市场情绪、涨跌家数
- **资金流向**：北向资金、行业板块资金流 TOP5、概念板块资金流
- **重点关注**：沪深 300 趋势、AI/科技板块资金动向
- **操作建议**：仓位建议、关注板块、规避风险

### 3. 自动化部署
- **定时任务**：Cron 驱动（10:30 上午场 + 14:30 下午场）
- **日志记录**：详细执行日志，便于排查问题
- **飞书推送**：自动发送报告到飞书群聊

## 📁 文件结构

```
stock_daily_report/
├── stock_daily_skill.py      # 主脚本（原 stock_daily_v2.py）
├── README.md                 # 配置说明（原 stock_daily_config.md）
└── SKILL.md                  # 本技能说明
```

## 🚀 使用方法

### 1. 直接运行测试
```bash
# 测试上午场报告
python3 stock_daily_skill.py --session morning

# 测试下午场报告
python3 stock_daily_skill.py --session afternoon

# 测试完整报告
python3 stock_daily_skill.py --session test
```

### 2. 查看日志
```bash
# 执行日志
tail -50 ~/.openclaw/workspace/data/stocks/stock_daily.log

# Cron 执行日志
tail -50 ~/.openclaw/workspace/data/stocks/cron.log
```

### 3. 定时任务配置
```bash
# 查看当前 Cron 配置
crontab -l

# 典型配置（已自动设置）
30 10 * * * cd ~/.openclaw/workspace && python3 scripts/stock_daily_v2.py --session morning >> data/stocks/cron.log 2>&1
30 14 * * * cd ~/.openclaw/workspace && python3 scripts/stock_daily_v2.py --session afternoon >> data/stocks/cron.log 2>&1
```

## 🛡️ 技术特点

### 数据源策略
```
优先级：AkShare API → 东方财富爬虫 → 返回"数据暂缺"

AkShare 接口：
- stock_zh_index_daily()      # 指数行情
- stock_hsgt_fund_flow_summary_em()  # 北向资金+涨跌家数
- stock_sector_fund_flow_summary()   # 板块资金流

东方财富爬虫：
- 行业板块：m:90+t:2+f:!50
- 概念板块：m:90+t:3
```

### 稳定性保障
- **重试机制：** AkShare 接口失败自动重试 3 次
- **降级方案：** API 失败时自动切换到爬虫
- **反爬应对：** 指数退避 + 随机延迟 + User-Agent 伪装
- **异常处理：** 任何单点故障不会影响整体报告生成

## 🎯 适用场景

- **个人投资者：** 每天定时获取专业级板块资金分析
- **量化研究：** 作为数据收集模块集成到更大系统
- **学习参考：** 了解股票数据分析、自动化报告生成

## 📚 学习路径

### 第一步：理解基础功能
1. **阅读 `stock_daily_skill.py`** - 主逻辑在 `generate_report()` 函数
2. **查看 `README.md`** - 详细配置和使用说明
3. **运行测试命令** - 亲手体验脚本执行

### 第二步：深入学习数据源
1. **AkShare 文档**：了解 `stock_sector_fund_flow_summary` 等接口
2. **东方财富 API**：分析爬虫中的 URL 和参数
3. **数据字段**：理解净流入、MA5、MA20 等指标含义

### 第三步：定制化开发
1. **修改 `generate_report()`** - 调整报告内容和格式
2. **添加新数据源** - 集成更多财经 API
3. **优化策略** - 改进仓位建议和板块分析逻辑

### 第四步：部署维护
1. **配置 Cron** - 设置适合自己的执行时间
2. **监控日志** - 定期查看执行状态和错误信息
3. **更新维护** - 跟进 API 变化和功能优化

## 🤝 学习资源

- **AkShare 官方文档**：https://www.akshare.xyz/
- **东方财富数据接口**：分析爬虫中的 API 结构
- **Python 爬虫基础**：requests、异常处理、重试机制
- **定时任务管理**：crontab 语法和日志查看

## 💬 常见问题

### Q1: AkShare 接口失败怎么办？
**A1:** 脚本已内置 3 次重试，失败后自动降级到东方财富爬虫，不影响报告生成。

### Q2: 如何修改报告内容？
**A2:** 编辑 `stock_daily_skill.py` 中的 `generate_report()` 函数，调整各部分内容。

### Q3: 怎么添加新的板块或概念？
**A3:** 在 `get_sector_flow()` 或 `get_concept_data()` 函数中修改对应的逻辑。

### Q4: 定时任务不执行？
**A4:** 检查 `crontab -l`，确认脚本路径和权限正确，查看 `cron.log` 日志。

---

## 📞 技术支持

如遇到问题，可以：
1. **查看日志文件**：定位具体错误
2. **手动运行测试**：快速验证功能
3. **反馈问题**：描述错误现象和日志片段

**技能版本：** v1.0（2026-03-25）
**核心脚本：** stock_daily_skill.py（基于 stock_daily_v2.py 优化）
**数据策略：** AkShare + 东方财富双源保障

---

*本 Skill 专为 A 股投资者打造，助您每天快速掌握市场资金动向！*