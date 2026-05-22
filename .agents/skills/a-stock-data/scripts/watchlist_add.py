#!/usr/bin/env python3
"""添加自选股。用法: python watchlist_add.py <6位股票代码>
名称优先从同花顺 API 获取（更及时），baostock 作为验证 + 兜底。"""
import sys
import os
import json
import re
import urllib.request
import baostock as bs

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
WATCHLIST_FILE = os.path.join(SKILL_DIR, "watchlist.txt")


def _market_prefix(code):
    return "hs" if code.startswith(("6", "9")) else "sz"


def get_name_from_ths(stock_code):
    """从同花顺 time API 获取股票名称（数据最新）。"""
    market = _market_prefix(stock_code)
    url = f"https://d.10jqka.com.cn/v2/time/{market}_{stock_code}/last.js"
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0", "Referer": "https://www.10jqka.com.cn/"})
        resp = urllib.request.urlopen(req, timeout=10)
        body = resp.read().decode("utf-8", errors="ignore")
        match = re.search(r"\((.*)\)", body, re.DOTALL)
        if match:
            data = json.loads(match.group(1))
            info = data.get(f"{market}_{stock_code}", {})
            name = info.get("name", "")
            if name:
                return name
    except Exception:
        pass
    return None


def validate_via_baostock(stock_code):
    """通过 baostock 验证股票代码有效性。返回 exchange_code 或 None。"""
    if not stock_code.isdigit() or len(stock_code) != 6:
        print(f"错误: 股票代码必须是6位数字，如 600795")
        return None

    if stock_code.startswith(("6", "9")):
        exchange_code = f"sh.{stock_code}"
    elif stock_code.startswith(("0", "3", "2")):
        exchange_code = f"sz.{stock_code}"
    else:
        print(f"错误: 无法识别代码 {stock_code} 的交易所")
        return None

    bs.login()
    rs = bs.query_stock_basic(code=exchange_code)
    valid = False
    while rs.next():
        row = rs.get_row_data()
        if row[4] == '1' and row[5] == '1':
            valid = True
    bs.logout()

    if not valid:
        print(f"错误: 未找到股票代码 {stock_code}，请检查代码是否正确")
        return None

    return exchange_code


def add_stock(stock_code):
    """添加股票到自选股列表。名称优先同花顺，baostock兜底。"""
    exchange_code = validate_via_baostock(stock_code)
    if exchange_code is None:
        return False

    # 优先同花顺获取名称（更及时，避免更名滞后问题）
    name = get_name_from_ths(stock_code)
    ths_source = True
    if not name:
        # 兜底：用 baostock
        bs.login()
        rs = bs.query_stock_basic(code=exchange_code)
        while rs.next():
            row = rs.get_row_data()
            if row[4] == '1' and row[5] == '1':
                name = row[1]
        bs.logout()
        ths_source = False

    if not name:
        name = stock_code  # 终极兜底

    # 读取现有自选股
    existing = []
    if os.path.exists(WATCHLIST_FILE):
        with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    existing.append(line)

    # 检查是否已存在，如果存在但名称不同则更新
    new_entry = f"{stock_code}|{name}"
    updated = False
    for i, ex in enumerate(existing):
        if ex.startswith(f"{stock_code}|"):
            if ex == new_entry:
                print(f"股票 {stock_code} ({name}) 已在自选股列表中")
                return True
            else:
                existing[i] = new_entry
                updated = True
                break

    if not updated:
        existing.append(new_entry)
    existing.sort()

    with open(WATCHLIST_FILE, 'w', encoding='utf-8') as f:
        for entry in existing:
            f.write(entry + '\n')

    source_tag = "同花顺" if ths_source else "baostock"
    if updated:
        print(f"已更新: {stock_code} {name} (来源: {source_tag})")
    else:
        print(f"已添加: {stock_code} {name} (来源: {source_tag})")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python watchlist_add.py <6位股票代码>")
        sys.exit(1)

    stock_code = sys.argv[1].strip()
    success = add_stock(stock_code)
    sys.exit(0 if success else 1)
