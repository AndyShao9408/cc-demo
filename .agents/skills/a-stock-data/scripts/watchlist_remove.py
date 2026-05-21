#!/usr/bin/env python3
"""删除自选股。用法: python watchlist_remove.py <6位股票代码>"""
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
WATCHLIST_FILE = os.path.join(SKILL_DIR, "watchlist.txt")


def remove_stock(stock_code):
    """从自选股列表中删除指定股票。"""
    if not os.path.exists(WATCHLIST_FILE):
        print(f"自选股列表为空，无需删除")
        return False

    existing = []
    removed = None
    with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                if line.startswith(f"{stock_code}|"):
                    removed = line
                else:
                    existing.append(line)

    if removed is None:
        print(f"未找到股票代码 {stock_code}，无法删除")
        return False

    with open(WATCHLIST_FILE, 'w', encoding='utf-8') as f:
        for entry in existing:
            f.write(entry + '\n')

    _, name = removed.split('|', 1)
    print(f"已删除: {stock_code} {name}")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python watchlist_remove.py <6位股票代码>")
        sys.exit(1)

    stock_code = sys.argv[1].strip()
    success = remove_stock(stock_code)
    sys.exit(0 if success else 1)
