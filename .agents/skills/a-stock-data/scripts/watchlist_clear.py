#!/usr/bin/env python3
"""清空自选股列表。用法: python watchlist_clear.py [--force]"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
WATCHLIST_FILE = os.path.join(SKILL_DIR, "watchlist.txt")


def clear_watchlist(force=False):
    """清空自选股列表。"""
    if not os.path.exists(WATCHLIST_FILE):
        print("自选股列表已经是空的。")
        return True

    # 统计
    count = 0
    with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                count += 1

    if count == 0:
        print("自选股列表已经是空的。")
        return True

    if not force:
        print(f"确认清空全部 {count} 只自选股？使用 --force 参数强制执行。")
        return False

    with open(WATCHLIST_FILE, 'w', encoding='utf-8') as f:
        f.write('')

    print(f"已清空全部 {count} 只自选股。")
    return True


if __name__ == "__main__":
    force = "--force" in sys.argv
    success = clear_watchlist(force=force)
    sys.exit(0 if success else 1)
