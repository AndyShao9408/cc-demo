#!/usr/bin/env python3
"""同花顺实时行情 API 封装。数据源: d.10jqka.com.cn，返回 JSONP 格式的结构化数据。"""
import urllib.request
import urllib.error
import json
import re
import time
import sys

THS_REALHEAD = "https://d.10jqka.com.cn/v2/realhead/{market}_{code}/last.js"
THS_TIME = "https://d.10jqka.com.cn/v2/time/{market}_{code}/last.js"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
TIMEOUT = 10

# realhead 字段映射
REALHEAD_FIELDS = {
    "7": "open", "8": "high", "9": "low", "10": "price",
    "13": "volume", "19": "amount", "24": "settle",
    "30": "bid", "31": "bid_vol", "25": "ask_vol",
}


def _market_prefix(code):
    """根据6位代码判断交易所前缀。"""
    if code.startswith(("6", "9")):
        return "hs"
    elif code.startswith(("0", "3", "2")):
        return "sz"
    raise ValueError(f"无法识别代码 {code} 的交易所")


def _fetch_jsonp(url):
    """请求 JSONP 接口，返回解析后的 dict。"""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://www.10jqka.com.cn/"})
    resp = urllib.request.urlopen(req, timeout=TIMEOUT)
    body = resp.read().decode("utf-8", errors="ignore")
    match = re.search(r"\((.*)\)", body, re.DOTALL)
    if not match:
        raise ValueError(f"JSONP parse failed: {body[:200]}")
    return json.loads(match.group(1))


def get_realtime_quote(stock_code):
    """获取单只股票实时行情。

    返回 dict: {code, name, price, open, high, low, preclose, volume, amount, bid, bid_vol, ask_vol, date}
    失败返回 None。
    """
    market = _market_prefix(stock_code)
    url = THS_REALHEAD.format(market=market, code=stock_code)
    try:
        data = _fetch_jsonp(url)
    except Exception as e:
        print(f"[同花顺] realhead 请求失败 ({stock_code}): {e}", file=sys.stderr)
        return None

    items = data.get("items", {})
    if not items:
        return None

    result = {"code": stock_code}
    for field, label in REALHEAD_FIELDS.items():
        val = items.get(field, "")
        if val:
            try:
                result[label] = float(val)
            except ValueError:
                result[label] = val

    return result


def get_minute_data(stock_code):
    """获取今日分钟线和基本信息（名称、昨收）。

    返回 dict: {code, name, preclose, date, minutes: [{time, price, volume, avg_price, amount}]}
    失败返回 None。
    """
    market = _market_prefix(stock_code)
    url = THS_TIME.format(market=market, code=stock_code)
    try:
        data = _fetch_jsonp(url)
    except Exception as e:
        print(f"[同花顺] time 请求失败 ({stock_code}): {e}", file=sys.stderr)
        return None

    stock_key = f"{market}_{stock_code}"
    info = data.get(stock_key, {})
    if not info:
        return None

    result = {
        "code": stock_code,
        "name": info.get("name", ""),
        "preclose": float(info.get("pre", 0)),
        "date": info.get("date", ""),
        "minutes": [],
    }

    raw = info.get("data", "")
    if raw:
        for candle in raw.split(";"):
            parts = candle.split(",")
            if len(parts) >= 5:
                result["minutes"].append({
                    "time": parts[0],
                    "price": float(parts[1]),
                    "volume": float(parts[2]),
                    "avg_price": float(parts[3]),
                    "amount": float(parts[4]),
                })

    return result


def get_full_quote(stock_code):
    """合并 realhead + minute 数据，返回完整实时行情。

    返回 dict: {code, name, price, open, high, low, preclose, change, change_pct,
                volume, amount, bid, bid_vol, ask_vol, date, minute_count}
    """
    real = get_realtime_quote(stock_code)
    minute = get_minute_data(stock_code)

    if real is None and minute is None:
        return None

    result = {"code": stock_code}

    # 以 minute 数据中的名称和昨收为准（更准确）
    if minute:
        result["name"] = minute["name"]
        result["preclose"] = minute["preclose"]
        result["date"] = minute["date"]
        result["minute_count"] = len(minute["minutes"])
    else:
        result["date"] = ""

    if real:
        result["price"] = real.get("price", 0)
        result["open"] = real.get("open", 0)
        result["high"] = real.get("high", 0)
        result["low"] = real.get("low", 0)
        result["volume"] = real.get("volume", 0)
        result["amount"] = real.get("amount", 0)
        result["bid"] = real.get("bid", 0)
        result["bid_vol"] = real.get("bid_vol", 0)
        result["ask_vol"] = real.get("ask_vol", 0)

    # 计算涨跌
    preclose = result.get("preclose", 0)
    price = result.get("price", 0)
    if preclose and price:
        result["change"] = price - preclose
        result["change_pct"] = (price - preclose) / preclose * 100
    else:
        result["change"] = 0
        result["change_pct"] = 0

    return result


def batch_quotes(stock_codes):
    """批量查询多只股票实时行情。每只股票间隔 0.3 秒以防限流。"""
    results = []
    for code in stock_codes:
        q = get_full_quote(code.strip())
        if q:
            results.append(q)
        else:
            results.append({"code": code, "error": True})
        time.sleep(0.3)
    return results


# ---- CLI ----
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python ths_api.py <code> 或 python ths_api.py --batch <code1,code2,...>")
        print("示例: python ths_api.py 600795")
        print("示例: python ths_api.py --batch 600795,000725,300033")
        sys.exit(1)

    if sys.argv[1] == "--batch":
        codes = sys.argv[2].split(",")
        results = batch_quotes(codes)
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        code = sys.argv[1]
        result = get_full_quote(code)
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"查询失败: {code}")
            sys.exit(1)
