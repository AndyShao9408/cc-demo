#!/usr/bin/env python3
"""添加自选股。用法: python watchlist_add.py <6位股票代码>"""
import sys
import os
import baostock as bs

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
WATCHLIST_FILE = os.path.join(SKILL_DIR, "watchlist.txt")


def validate_and_get_name(stock_code):
    """通过 baostock 验证股票代码并获取名称。返回 (exchange_code, name) 或 (None, None)。"""
    if not stock_code.isdigit() or len(stock_code) != 6:
        print(f"错误: 股票代码必须是6位数字，如 600795")
        return None, None

    # 判断交易所
    if stock_code.startswith(('6', '9')):
        exchange_code = f"sh.{stock_code}"
    elif stock_code.startswith(('0', '3', '2')):
        exchange_code = f"sz.{stock_code}"
    else:
        print(f"错误: 无法识别代码 {stock_code} 的交易所")
        return None, None

    bs.login()
    rs = bs.query_stock_basic(code=exchange_code)
    name = None
    while rs.next():
        row = rs.get_row_data()
        # row: [code, name, ipo_date, delist_date, type, status]
        if row[4] == '1' and row[5] == '1':  # 类型=股票, 状态=上市
            name = row[1]
    bs.logout()

    if name is None:
        print(f"错误: 未找到股票代码 {stock_code}，请检查代码是否正确")
        return None, None

    return exchange_code, name


def add_stock(stock_code):
    """添加股票到自选股列表。"""
    exchange_code, name = validate_and_get_name(stock_code)
    if exchange_code is None:
        return False

    # 读取现有自选股
    existing = []
    if os.path.exists(WATCHLIST_FILE):
        with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    existing.append(line)

    # 检查是否已存在
    new_entry = f"{stock_code}|{name}"
    for ex in existing:
        if ex.startswith(f"{stock_code}|"):
            print(f"股票 {stock_code} ({name}) 已在自选股列表中")
            return True

    # 添加
    existing.append(new_entry)
    existing.sort()

    with open(WATCHLIST_FILE, 'w', encoding='utf-8') as f:
        for entry in existing:
            f.write(entry + '\n')

    print(f"已添加: {stock_code} {name}")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python watchlist_add.py <6位股票代码>")
        sys.exit(1)

    stock_code = sys.argv[1].strip()
    success = add_stock(stock_code)
    sys.exit(0 if success else 1)
