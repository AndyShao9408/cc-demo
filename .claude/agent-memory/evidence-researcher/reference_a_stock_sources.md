---
name: a-stock-market-data-sources
description: Reliable and unreliable sources for Chinese A-stock market real-time data, with notes on date confusion risks
metadata:
  type: reference
---

## Reliable Sources for A-Stock Real-Time Data

### Tier 1 — Real-time triggers (程序化播报, high reliability for event confirmation):
- **证券之星 异动快报** (stock.stockstar.com/RB{date}*.shtml): Real-time limit-up/limit-down alerts. URL contains date code (e.g., RB20260520 = May 20, 2026). These are programmatically triggered, making the event (touching limit board) highly reliable. However, they only capture the moment of触发, not whether the stock封板 (held the limit) through close.
- **财联社 (cls.cn)**: Real-time financial news flashes, good for concept/sector rotation alerts.

### Tier 2 — Aggregate data platforms (multi-source cross-validation possible):
- **东方财富 (eastmoney.com)**: quote.eastmoney.com for real-time quotes, data.eastmoney.com for structured data, caifuhao.eastmoney.com for market commentary (lower reliability).
- **同花顺 (10jqka.com.cn)**: stockpage.10jqka.com.cn for individual stock pages with fund flows.
- **新浪财经 (sina.com.cn)**: quotes.sina.cn for mobile-friendly quotes.

### Tier 3 — Market commentary (use with caution):
- **东方财富财富号 (caifuhao.eastmoney.com)**: Individual blogger posts,可靠性 varies widely.
- **股吧 (guba.eastmoney.com)**: Forum posts, lowest reliability, but useful for sentiment tracking.

## Known Pitfalls

### Date Confusion (CRITICAL)
When searching for A-stock data, search engines frequently mix results from the same calendar date in different years. For example, a search for "5月20日 国电电力 2026" may return 2025 data. Always verify:
1. Check the URL date code (e.g., /20260520/ in the path)
2. Cross-reference price levels — if a stock shows 4.72 in one result and 5.17 in another for "May 20", the 4.72 is likely 2025 data
3. The 证券之星 URL format (RB20260520) is one of the most reliable date indicators

### Real-Time Page Limitations
- Most Chinese stock data platforms (同花顺, 东方财富) load quote data via JavaScript — WebFetch/static scraping will NOT capture actual price numbers
- For real-time closing prices, direct browser access or API calls are needed
- Sina Finance mobile pages (quotes.sina.cn) are sometimes lighter and more scrapable

### 临时停牌 (Trading Halts)
- If a stock shows "临时停牌" status, it cannot trade that day regardless of any limit-up alerts
- Always check whether a halt is in effect before relying on price movement alerts
