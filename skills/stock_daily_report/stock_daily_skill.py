#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A 股日报自动生成脚本 - 优化版本（短期 + 中期方案）
- 短期：东方财富爬虫获取板块资金流
- 中期：AkShare + 重试机制 + 失败降级到爬虫
每天 2 次：上午 10:30 + 下午 14:30
输出：飞书消息推送
"""

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import subprocess
import sys
import os
import time
import random

# 配置
DATA_DIR = os.path.expanduser("~/.openclaw/workspace/data/stocks")
LOG_FILE = os.path.join(DATA_DIR, "stock_daily.log")
os.makedirs(DATA_DIR, exist_ok=True)

# 重试配置
MAX_RETRIES = 3
RETRY_DELAY = 2  # 秒

def log(msg):
    """日志记录"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] {msg}\n"
    print(log_msg, end="")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_msg)

def retry_akshare(func, *args, max_retries=MAX_RETRIES, **kwargs):
    """AkShare 调用重试装饰器"""
    for attempt in range(1, max_retries + 1):
        try:
            if attempt > 1:
                log(f"  重试第 {attempt} 次...")
                time.sleep(RETRY_DELAY + random.uniform(0.5, 1.5))
            return func(*args, **kwargs)
        except Exception as e:
            log(f"  尝试 {attempt}/{max_retries} 失败：{type(e).__name__}: {str(e)[:100]}")
            if attempt == max_retries:
                log(f"  ❌ 达到最大重试次数，返回 None")
                return None
    return None

def get_index_data(symbol="000300"):
    """获取指数行情数据（带重试）"""
    log("📈 获取沪深 300 指数数据...")
    
    def _fetch():
        df = ak.stock_zh_index_daily(symbol=f"sh{symbol}")
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        change_pct = ((latest['close'] - prev['close']) / prev['close']) * 100
        ma5 = df['close'].iloc[-5:].mean()
        ma20 = df['close'].iloc[-20:].mean() if len(df) >= 20 else ma5
        
        return {
            "close": latest['close'],
            "change_pct": change_pct,
            "ma5": ma5,
            "ma20": ma20,
            "above_ma5": latest['close'] > ma5,
            "above_ma20": latest['close'] > ma20,
        }
    
    result = retry_akshare(_fetch)
    if result:
        log(f"  ✅ 成功：{result['close']:.2f} ({result['change_pct']:+.2f}%)")
    return result

def get_market_sentiment():
    """获取市场情绪数据（涨跌家数，带重试）"""
    log("📊 获取市场情绪数据...")
    
    def _fetch():
        df = ak.stock_hsgt_fund_flow_summary_em()
        if df is not None and len(df) > 0:
            up_total = 0
            down_total = 0
            for _, row in df.iterrows():
                if row.get('资金方向') == '北向':
                    up_total += int(row.get('上涨数', 0))
                    down_total += int(row.get('下跌数', 0))
            
            return {
                "up_count": str(up_total) if up_total > 0 else "N/A",
                "down_count": str(down_total) if down_total > 0 else "N/A",
            }
        return {"up_count": "N/A", "down_count": "N/A"}
    
    result = retry_akshare(_fetch)
    if result and result['up_count'] != "N/A":
        log(f"  ✅ 成功：涨{result['up_count']} / 跌{result['down_count']}")
    return result

def get_north_flow():
    """获取北向资金流向（带重试）"""
    log("💰 获取北向资金数据...")
    
    def _fetch():
        df = ak.stock_hsgt_fund_flow_summary_em()
        if df is not None and len(df) > 0:
            total_net_flow = 0.0
            for _, row in df.iterrows():
                if row.get('资金方向') == '北向':
                    net_flow = row.get('资金净流入', 0)
                    if net_flow:
                        total_net_flow += float(net_flow)
            
            return {"net_flow": total_net_flow, "inflow": total_net_flow > 0}
        return {"net_flow": 0, "inflow": False}
    
    result = retry_akshare(_fetch)
    if result:
        log(f"  ✅ 成功：净流入{result['net_flow']:.2f}亿")
    return result

def get_sector_flow_web_crawler():
    """【方案 3】东方财富爬虫获取板块资金流（增强版）"""
    log("🕷️  尝试东方财富爬虫获取板块资金流...")
    
    import requests
    from datetime import datetime
    
    def fetch_with_retry(url, params, headers, max_retries=5, base_delay=5):
        """带指数退避的 HTTP 请求"""
        for attempt in range(1, max_retries + 1):
            try:
                if attempt > 1:
                    delay = base_delay * (2 ** (attempt - 1)) + random.uniform(1, 3)
                    log(f"  等待 {delay:.1f}秒后重试第 {attempt} 次...")
                    time.sleep(delay)
                
                resp = requests.get(url, params=params, headers=headers, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    if 'data' in data and 'diff' in data['data']:
                        return data['data']['diff']
                log(f"  HTTP {resp.status_code}，重试中...")
            except Exception as e:
                log(f"  尝试 {attempt}/{max_retries} 失败：{type(e).__name__}: {str(e)[:80]}")
                if attempt == max_retries:
                    return []
        return []
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://data.eastmoney.com/bkzj/hy.html'
    }
    
    # 获取行业板块
    industry_url = 'https://push2.eastmoney.com/api/qt/clist/get'
    industry_params = {
        'pn': '1', 'pz': '10', 'po': '1', 'np': '1',
        'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
        'fltt': '2', 'invt': '2', 'fid': 'f62',
        'fs': 'm:90+t:2+f:!50',
        'fields': 'f12,f14,f2,f3,f4,f5,f6,f62'
    }
    
    industry_data = fetch_with_retry(industry_url, industry_params, headers)
    if industry_data:
        log(f"  ✅ 行业板块成功：{len(industry_data)} 条")
    else:
        log(f"  ⚠️ 行业板块获取失败")
    
    # 获取概念板块（等待更长时间）
    time.sleep(3)
    headers['Referer'] = 'https://data.eastmoney.com/bkzj/gn.html'
    
    concept_url = 'https://push2.eastmoney.com/api/qt/clist/get'
    concept_params = {
        'pn': '1', 'pz': '10', 'po': '1', 'np': '1',
        'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
        'fltt': '2', 'invt': '2', 'fid': 'f62',
        'fs': 'm:90+t:3',
        'fields': 'f12,f14,f2,f3,f4,f5,f6,f62'
    }
    
    concept_data = fetch_with_retry(concept_url, concept_params, headers, base_delay=8)
    if concept_data:
        log(f"  ✅ 概念板块成功：{len(concept_data)} 条")
    else:
        log(f"  ⚠️ 概念板块获取失败")
    
    # 格式化数据
    result = {
        'top_in': [],
        'top_out': [],
        'concept_top': [],
        'source': 'eastmoney_web',
        'timestamp': datetime.now().isoformat()
    }
    
    if industry_data:
        for item in industry_data[:5]:
            name = item.get('f14', '未知')
            net_inflow = item.get('f62', 0) / 100000000  # 转换为亿
            result['top_in'].append({'name': name, 'flow': net_inflow})
        
        for item in industry_data[-5:]:
            name = item.get('f14', '未知')
            net_inflow = item.get('f62', 0) / 100000000
            result['top_out'].append({'name': name, 'flow': net_inflow})
    
    if concept_data:
        for item in concept_data[:5]:
            name = item.get('f14', '未知')
            net_inflow = item.get('f62', 0) / 100000000
            result['concept_top'].append({'name': name, 'flow': net_inflow})
    
    return result

def get_sector_flow():
    """获取板块资金流向（中期方案：AkShare + 降级到爬虫）"""
    log("💸 获取板块资金流数据...")
    
    # 方案 1: 尝试 AkShare
    sector_data = None
    akshare_success = False
    
    def _fetch_industry():
        return ak.stock_sector_fund_flow_summary(indicator="今日")
    
    try:
        log("  尝试 AkShare 接口...")
        df = retry_akshare(_fetch_industry, max_retries=3)
        
        if df is not None and len(df) > 0:
            log(f"  ✅ AkShare 成功：{len(df)} 条数据")
            akshare_success = True
            
            flow_col = None
            name_col = None
            for col in df.columns:
                if '净流入' in col or 'net' in col.lower():
                    flow_col = col
                if '行业' in col or '板块' in col or 'name' in col.lower() or '概念' in col:
                    name_col = col
            
            if flow_col and name_col:
                sector_data = {
                    'top_in': [],
                    'top_out': [],
                    'concept_top': [],
                    'source': 'akshare'
                }
                
                # 前 5 名流入
                for _, row in df.nlargest(5, flow_col).iterrows():
                    sector_data['top_in'].append({
                        'name': row[name_col],
                        'flow': float(row[flow_col]) if row[flow_col] else 0
                    })
                
                # 后 5 名流出
                for _, row in df.nsmallest(5, flow_col).iterrows():
                    sector_data['top_out'].append({
                        'name': row[name_col],
                        'flow': float(row[flow_col]) if row[flow_col] else 0
                    })
    except Exception as e:
        log(f"  ⚠️ AkShare 失败：{e}")
    
    # 方案 2: 降级到爬虫
    if not akshare_success or not sector_data:
        log("  ⚠️ AkShare 不可用，降级到东方财富爬虫（方案 3）...")
        sector_data = get_sector_flow_web_crawler()
    
    return sector_data

def get_concept_data(concept_name):
    """获取概念板块数据（带重试）"""
    log(f"🔍 获取概念板块 [{concept_name}] 数据...")
    
    def _fetch():
        df = ak.stock_fund_flow_concept(symbol="今日")
        if df is not None and len(df) > 0:
            for _, row in df.iterrows():
                name_col = None
                for col in df.columns:
                    if '概念' in col or '行业' in col or '板块' in col:
                        name_col = col
                        break
                
                if name_col and concept_name in str(row.get(name_col, '')):
                    flow_col = None
                    for col in df.columns:
                        if '净流入' in col:
                            flow_col = col
                            break
                    
                    if flow_col:
                        return {
                            "name": row[name_col],
                            "flow": float(row[flow_col]) if row[flow_col] else 0,
                        }
        return None
    
    result = retry_akshare(_fetch)
    if result:
        log(f"  ✅ 成功：{result['name']} 净流入{result['flow']:.2f}亿")
    return result

def generate_report(session_type="midday"):
    """生成完整报告"""
    log(f"🚀 开始生成 {session_type} 报告...")
    log("=" * 60)
    
    report = []
    timestamp = datetime.now().strftime("%Y-%m-%d")
    time_str = datetime.now().strftime("%H:%M")
    
    # 获取基础数据
    sh_data = get_index_data("000300")
    sentiment = get_market_sentiment()
    north = get_north_flow()
    sector = get_sector_flow()
    
    log("=" * 60)
    
    # 标题
    report.append(f"📊 A 股板块资金流日报 ({timestamp})")
    report.append("━" * 50)
    report.append("")
    
    # 一、大盘概览
    report.append("一、大盘概览")
    if sh_data:
        change = sh_data['change_pct']
        if change < -2:
            mood = "恐慌"
            advice = "谨慎为主"
        elif change < 0:
            mood = "偏弱"
            advice = "观望"
        elif change < 2:
            mood = "震荡"
            advice = "精选个股"
        else:
            mood = "强势"
            advice = "积极参与"
        
        report.append(f"- 沪深 300：{sh_data['close']:.2f} ({change:+.2f}%)")
        report.append(f"- 市场情绪：[{mood}]，建议 [{advice}]")
        if sentiment and sentiment['up_count'] != "N/A":
            report.append(f"- 涨跌家数：涨 {sentiment['up_count']} / 跌 {sentiment['down_count']}")
    else:
        report.append("- 沪深 300：数据暂缺")
    report.append("")
    
    # 二、资金流向
    report.append("二、资金流向")
    
    if north:
        report.append(f"- 北向资金：{'净流入' if north['inflow'] else '净流出'} {abs(north['net_flow']):.2f}亿")
    
    report.append("")
    report.append("📈 行业板块资金流 TOP5")
    if sector and sector.get('top_in'):
        for i, item in enumerate(sector['top_in'][:5], 1):
            report.append(f"  {i}. {item['name']}: {item['flow']:+.2f}亿")
    else:
        report.append("  （数据暂缺）")
    
    report.append("")
    report.append("📉 行业板块资金流后 5 名")
    if sector and sector.get('top_out'):
        for i, item in enumerate(sector['top_out'][:5], 1):
            report.append(f"  {i}. {item['name']}: {item['flow']:+.2f}亿")
    else:
        report.append("  （数据暂缺）")
    
    if sector and sector.get('concept_top'):
        report.append("")
        report.append("💡 概念板块资金流 TOP5")
        for i, item in enumerate(sector['concept_top'][:5], 1):
            report.append(f"  {i}. {item['name']}: {item['flow']:+.2f}亿")
    
    report.append("")
    
    # 三、重点关注板块
    report.append("三、重点关注板块")
    report.append("")
    
    # 沪深 300
    report.append("1️⃣ 沪深 300")
    if sh_data:
        ma5_status = "站上" if sh_data['above_ma5'] else "跌破"
        report.append(f"- 5 日线：{ma5_status}（{sh_data['ma5']:.2f}）")
        report.append(f"- 20 日线：{'站上' if sh_data['above_ma20'] else '跌破'}（{sh_data['ma20']:.2f}）")
        report.append(f"- 策略：{'可以关注反弹机会' if sh_data['above_ma5'] else '继续观望'}")
    else:
        report.append("- 数据暂缺")
    report.append("")
    
    # AI/科技相关
    report.append("2️⃣ AI/科技板块")
    ai_data = get_concept_data("AI") or get_concept_data("人工智能")
    if ai_data:
        flow_status = "净流入" if ai_data['flow'] > 0 else "净流出"
        report.append(f"- 资金：{flow_status} {abs(ai_data['flow']):.2f}亿")
        report.append(f"- 策略：{'资金流入，可以关注' if ai_data['flow'] > 0 else '等待资金回流'}")
    else:
        report.append("- 数据暂缺，关注龙头股表现")
    report.append("")
    
    # 四、操作建议
    report.append("四、操作建议")
    
    if sh_data and north:
        if sh_data['above_ma5'] and north['inflow']:
            position = "3-5 成"
            reason = "大盘企稳 + 资金流入"
            focus = "AI、科技主线"
            avoid = "高位题材股"
        elif not sh_data['above_ma5']:
            position = "1-2 成或空仓"
            reason = "大盘走弱，防守为主"
            focus = "超跌蓝筹"
            avoid = "高位股"
        else:
            position = "2-3 成"
            reason = "震荡市，快进快出"
            focus = "业绩股"
            avoid = "纯概念股"
        
        report.append(f"- 仓位：{position}（{reason}）")
        report.append(f"- 关注：{focus}")
        report.append(f"- 规避：{avoid}")
    else:
        report.append("- 数据不足，建议观望")
    
    report.append("")
    report.append("━" * 50)
    
    # 数据来源
    data_source = sector.get('source', 'unknown') if sector else 'unknown'
    report.append(f"📊 数据来源：akshare + 东方财富爬虫 | 板块数据：{data_source}")
    report.append(f"⏰ 更新时间：{timestamp} {time_str}")
    report.append("⚠️ 风险提示：以上仅供参考，不构成投资建议。股市有风险，入市需谨慎。")
    
    return "\n".join(report)

def send_to_feishu(message):
    """通过飞书 webhook 发送消息"""
    import urllib.request
    import json as json_lib
    
    webhook_url = "https://open.feishu.cn/open-apis/bot/v2/hook/ce1a09ab-e014-4c2f-b0f1-23cebc934cae"
    
    try:
        payload = {
            "msg_type": "text",
            "content": {
                "text": message
            }
        }
        
        data = json_lib.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            webhook_url,
            data=data,
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json_lib.loads(response.read().decode('utf-8'))
            if result.get('code') == 0 or result.get('StatusCode') == 0:
                log("✅ 飞书推送成功")
                return True
            else:
                log(f"❌ 飞书返回错误：{result}")
                return False
    except Exception as e:
        log(f"❌ 飞书推送异常：{e}")
        return False

def main():
    session_type = "midday"
    if len(sys.argv) > 1:
        if sys.argv[1] == "--session":
            session_type = sys.argv[2] if len(sys.argv) > 2 else "midday"
    
    report = generate_report(session_type)
    log("\n" + "=" * 60 + "\n")
    log("📋 报告内容:\n" + report + "\n")
    
    success = send_to_feishu(report)
    if success:
        log("✅ 日报生成完成")
    else:
        log("❌ 日报发送失败")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
