#!/usr/bin/env python3
"""查询自选股今日行情，同花顺实时数据 + baostock 估值数据。用法: python watchlist_query.py"""
import os
import sys
import baostock as bs
import datetime
import json
import urllib.request
import re
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
WATCHLIST_FILE = os.path.join(SKILL_DIR, "watchlist.txt")

# ---- 同花顺 API (内联，避免跨文件依赖) ----
def _market_prefix(code):
    return "hs" if code.startswith(("6", "9")) else "sz"

def _fetch_ths_quote(code):
    """从同花顺 realhead API 获取实时行情。"""
    market = _market_prefix(code)
    url = f"https://d.10jqka.com.cn/v2/realhead/{market}_{code}/last.js"
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0", "Referer": "https://www.10jqka.com.cn/"})
        resp = urllib.request.urlopen(req, timeout=10)
        body = resp.read().decode("utf-8", errors="ignore")
        match = re.search(r"\((.*)\)", body, re.DOTALL)
        if not match:
            return None
        data = json.loads(match.group(1))
        items = data.get("items", {})
        if not items:
            return None
        return {
            "price": float(items.get("10", 0)),
            "open": float(items.get("7", 0)),
            "high": float(items.get("8", 0)),
            "low": float(items.get("9", 0)),
            "volume": float(items.get("13", 0)),
            "amount": float(items.get("19", 0)),
        }
    except Exception:
        return None


def _fetch_ths_minute(code):
    """从同花顺 time API 获取名称和昨收。"""
    market = _market_prefix(code)
    url = f"https://d.10jqka.com.cn/v2/time/{market}_{code}/last.js"
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0", "Referer": "https://www.10jqka.com.cn/"})
        resp = urllib.request.urlopen(req, timeout=10)
        body = resp.read().decode("utf-8", errors="ignore")
        match = re.search(r"\((.*)\)", body, re.DOTALL)
        if not match:
            return None
        data = json.loads(match.group(1))
        stock_key = f"{market}_{code}"
        info = data.get(stock_key, {})
        if not info:
            return None
        return {
            "name": info.get("name", ""),
            "preclose": float(info.get("pre", 0)),
            "date": info.get("date", ""),
        }
    except Exception:
        return None


# ---- baostock 估值补充 ----
def _fetch_bs_valuation(code):
    """从 baostock 获取最近交易日的 PE/PB/换手率。"""
    if code.startswith(("6", "9")):
        exchange_code = f"sh.{code}"
    else:
        exchange_code = f"sz.{code}"

    today = datetime.date.today().strftime('%Y-%m-%d')
    start_date = (datetime.date.today() - datetime.timedelta(days=5)).strftime('%Y-%m-%d')
    rs = bs.query_history_k_data_plus(exchange_code,
        'date,turn,peTTM,pbMRQ',
        start_date=start_date, end_date=today,
        frequency='d', adjustflag='2')
    rows = []
    while rs.next():
        rows.append(rs.get_row_data())
    if rows:
        row = rows[-1]
        return {
            "turn": float(row[1]) if row[1] else 0,
            "peTTM": float(row[2]) if row[2] else 0,
            "pbMRQ": float(row[3]) if row[3] else 0,
            "bs_date": row[0],
        }
    return None


# ---- 主逻辑 ----
def query_watchlist():
    """查询自选股今日表现，同花顺实时价 + baostock 估值，按涨跌幅排序。"""
    if not os.path.exists(WATCHLIST_FILE):
        print("自选股列表为空。使用「添加XX到自选」来添加股票。")
        return

    stocks = []
    with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and '|' in line:
                code, name = line.split('|', 1)
                stocks.append((code, name))

    if not stocks:
        print("自选股列表为空。")
        return

    bs.login()
    results = []
    ths_ok = 0

    for code, name in stocks:
        # 先取同花顺实时数据
        ths_quote = _fetch_ths_quote(code)
        ths_minute = _fetch_ths_minute(code)
        time.sleep(0.3)

        # 再取 baostock 估值
        bs_val = _fetch_bs_valuation(code)

        entry = {"code": code, "name": name}

        if ths_quote and ths_minute:
            ths_ok += 1
            entry["price"] = ths_quote["price"]
            entry["open"] = ths_quote["open"]
            entry["high"] = ths_quote["high"]
            entry["low"] = ths_quote["low"]
            entry["volume"] = ths_quote["volume"]
            entry["amount"] = ths_quote["amount"]
            entry["preclose"] = ths_minute["preclose"]
            entry["date"] = ths_minute["date"]
            if ths_minute["preclose"]:
                entry["pctChg"] = (ths_quote["price"] - ths_minute["preclose"]) / ths_minute["preclose"] * 100
            else:
                entry["pctChg"] = 0
            entry["source"] = "同花顺"
        elif bs_val:
            # 同花顺失败，用 baostock 兜底
            entry["price"] = 0
            entry["pctChg"] = 0
            entry["open"] = 0
            entry["high"] = 0
            entry["low"] = 0
            entry["volume"] = 0
            entry["amount"] = 0
            entry["preclose"] = 0
            entry["date"] = bs_val["bs_date"]
            entry["source"] = "baostock"
        else:
            entry["price"] = 0
            entry["pctChg"] = 0
            entry["open"] = 0
            entry["high"] = 0
            entry["low"] = 0
            entry["volume"] = 0
            entry["amount"] = 0
            entry["preclose"] = 0
            entry["date"] = ""
            entry["source"] = "none"
            entry["error"] = True

        # PE/PB 始终从 baostock 取
        if bs_val:
            entry["turn"] = bs_val["turn"]
            entry["peTTM"] = bs_val["peTTM"]
            entry["pbMRQ"] = bs_val["pbMRQ"]
        else:
            entry["turn"] = 0
            entry["peTTM"] = 0
            entry["pbMRQ"] = 0

        results.append(entry)

    bs.logout()

    # 按涨跌幅排序
    results.sort(key=lambda x: x["pctChg"], reverse=True)

    # 统计
    up_count = sum(1 for r in results if r["pctChg"] > 0)
    down_count = sum(1 for r in results if r["pctChg"] < 0)
    total_amount = sum(r["amount"] for r in results if not r.get("error"))

    data_date = results[0]["date"] if results else ""
    source_tag = f"同花顺({ths_ok}/{len(results)})" if ths_ok > 0 else "baostock"

    print(f"自选股行情摘要（数据日期: {data_date} | 数据源: {source_tag}）")
    print(f"共 {len(results)} 只 | 上涨 {up_count} | 下跌 {down_count} | 总成交额 {total_amount/1e8:.1f}亿")
    print()
    print(f"{'代码':<8} {'名称':<8} {'现价':>8} {'涨跌幅':>8} {'换手':>7} {'成交额':>10} {'PE':>8} {'PB':>6}")
    print("-" * 75)

    for r in results:
        if r.get("error"):
            print(f"{r['code']:<8} {r['name']:<8} {'数据获取失败':>30}")
        else:
            sign = "+" if r["pctChg"] > 0 else ""
            print(f"{r['code']:<8} {r['name']:<8} {r['price']:8.2f} {sign}{r['pctChg']:7.2f}% {r['turn']:6.2f}% {r['amount']/1e8:9.2f}亿 {r['peTTM']:7.2f} {r['pbMRQ']:5.2f}")

    print()
    valid = [r for r in results if not r.get("error")]
    top3 = [r for r in valid if r["pctChg"] > 0][:3]
    bottom3 = [r for r in valid if r["pctChg"] < 0][-3:]
    bottom3.reverse()

    if top3:
        print("涨幅领先:")
        for r in top3:
            print(f"  {r['code']} {r['name']} +{r['pctChg']:.2f}%")
    if bottom3:
        print("跌幅居前:")
        for r in bottom3:
            print(f"  {r['code']} {r['name']} {r['pctChg']:.2f}%")


if __name__ == "__main__":
    query_watchlist()
