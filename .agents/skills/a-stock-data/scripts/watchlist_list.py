#!/usr/bin/env python3
"""列出自选股列表。用法: python watchlist_list.py [--simple]"""
import os
import sys
import baostock as bs

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
WATCHLIST_FILE = os.path.join(SKILL_DIR, "watchlist.txt")


def list_stocks(simple=False):
    """列出所有自选股，可选附带今日行情。"""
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

    print(f"自选股列表（共 {len(stocks)} 只）：")
    print()

    if simple:
        for code, name in stocks:
            print(f"  {code}  {name}")
        return

    # 附带今日行情
    bs.login()
    today = "2026-05-21"

    for code, name in stocks:
        # 判断交易所
        if code.startswith(('6', '9')):
            exchange_code = f"sh.{code}"
        else:
            exchange_code = f"sz.{code}"

        rs = bs.query_history_k_data_plus(exchange_code,
            'close,preclose,pctChg',
            start_date=today, end_date=today,
            frequency='d', adjustflag='2')
        row_data = None
        while rs.next():
            row_data = rs.get_row_data()

        if row_data and row_data[0]:
            close = float(row_data[0])
            preclose = float(row_data[1])
            pct = float(row_data[2])
            sign = "+" if pct > 0 else ""
            print(f"  {code}  {name:8s}  {close:8.2f}  {sign}{pct:5.2f}%")
        else:
            print(f"  {code}  {name:8s}  ----无数据----")

    bs.logout()


if __name__ == "__main__":
    simple = "--simple" in sys.argv
    list_stocks(simple=simple)
