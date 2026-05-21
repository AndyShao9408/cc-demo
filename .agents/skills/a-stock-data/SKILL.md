---
name: a-stock-data
description: A股数据查询，多数据源互补（同花顺API实时 + baostock基本面 + 腾讯财经兜底）。当用户查询A股行情、K线、财务、行业、资金流向等数据时使用。支持在网络受限环境下自动切换数据源。
allowed-tools: Bash
---

# A股数据查询 — 多源互补方案

根据当前网络环境自动选择最优数据源。企业网络下同花顺 API 和 baostock 稳定可用，东方财富系列被阻断。

## 环境依赖

```bash
pip install baostock akshare
```

同花顺 API 脚本使用 Python 标准库（`urllib` + `json`），无需额外安装。

## 数据源优先级

| 优先级 | 数据源 | 适用场景 | 当前网络 |
|--------|--------|---------|:---:|
| 1 | **同花顺 API** | 实时行情、今日分钟线 | ✅ 稳定 |
| 2 | **baostock** | 历史K线、基本面、行业、指数 | ✅ 稳定 |
| 3 | **腾讯财经 API** | 分钟线兜底 | ✅ 可用 |
| 4 | **akshare** | 资金流向、财务指标 | ❌ 阻断 |
| 5 | **WebFetch (东财API)** | 龙虎榜等 | ❌ 阻断 |

---

## 一、同花顺 API（实时行情，主力）

两个 JSONP 接口，返回结构化 JSON 数据（非网页爬虫）。调用脚本封装在 `scripts/ths_api.py`。

### 1.1 单只股票实时行情

```bash
python .agents/skills/a-stock-data/scripts/ths_api.py <6位股票代码>
```

输出 JSON 格式，包含：`name, price, open, high, low, preclose, change, change_pct, volume, amount, bid, bid_vol, ask_vol, date, minute_count`。

支持沪深两市（6开头→上交所hs，0/2/3开头→深交所sz）。

### 1.2 多只股票批量查询

```bash
python .agents/skills/a-stock-data/scripts/ths_api.py --batch "600795,000725,300033"
```

每只间隔 0.3 秒防限流。

### 1.3 API 端点

| 端点 | 用途 | URL 模板 |
|------|------|----------|
| realhead | 实时盘口数据 | `https://d.10jqka.com.cn/v2/realhead/{market}_{code}/last.js` |
| time | 今日分钟线+名称+昨收 | `https://d.10jqka.com.cn/v2/time/{market}_{code}/last.js` |

- `{market}`: `hs`（上交所）/ `sz`（深交所）
- `{code}`: 6位股票代码

### 1.4 realhead 字段映射

| 字段 | 含义 | 字段 | 含义 |
|------|------|------|------|
| 7 | 今开 | 13 | 成交量 |
| 8 | 最高 | 19 | 成交额 |
| 9 | 最低 | 30 | 买一价 |
| 10 | 最新价 | 31 | 买一量 |
| 24 | 结算价 | 25 | 卖一量 |

---

## 二、baostock 接口（历史数据/基本面）

### 使用规则
- 每次调用前必须 `bs.login()`，结束后 `bs.logout()`
- 股票代码格式：上交所 `sh.600795`，深交所 `sz.000001`
- 日期格式：`YYYY-MM-DD`
- 复权类型：`'1'` 后复权，`'2'` 前复权，`'3'` 不复权

### 2.1 历史 K 线

```python
import baostock as bs
bs.login()
rs = bs.query_history_k_data_plus('sh.600795',
    'date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,pctChg,peTTM,pbMRQ',
    start_date='2025-01-01', end_date='2025-05-21',
    frequency='d', adjustflag='2')
while rs.next():
    print(rs.get_row_data())
bs.logout()
```

frequency 参数：`d` 日线 / `w` 周线 / `m` 月线 / `5` 5分钟 / `15` 15分钟

### 2.2 股票基本信息

```python
rs = bs.query_stock_basic(code='sh.600795')
# 返回：代码、名称、上市日期、退市日期、类型(1=股票)、状态(1=上市)
```

### 2.3 行业分类

```python
rs = bs.query_stock_industry(code='sh.600795')
# 返回：日期、代码、名称、所属行业(证监会标准)
```

### 2.4 利润表

```python
rs = bs.query_profit_data(code='sh.600795', year=2024, quarter=4)
```

### 2.5 指数成分股

```python
# 上证50
rs = bs.query_sz50_stocks()
# 沪深300
rs = bs.query_hs300_stocks()
# 中证500
rs = bs.query_zz500_stocks()

while rs.next():
    print(rs.get_row_data())  # 返回成分股代码、名称列表
```

### 2.6 其他常用

```python
# 交易日查询
rs = bs.query_trade_dates(start_date='2025-01-01', end_date='2025-05-21')

# 除权除息
rs = bs.query_dividend_data(code='sh.600795', year='2025')
```

---

## 三、akshare 接口（补充，当前网络不可用）

仅在 baostock 不支持且网络恢复时使用：

### 3.1 个股资金流向

```python
import akshare as ak
df = ak.stock_individual_fund_flow(stock='600795', market='sh')
# 返回：日期、主力净流入、超大单、大单、中单、小单等
```

### 3.2 财务指标

```python
df = ak.stock_financial_analysis_indicator(symbol='600795')
# 返回：ROE、毛利率、净利率、资产负债率等主要财务指标
```

---

## 四、腾讯财经 API（分钟线兜底）

当同花顺 time API 不可用时使用：

```
https://ifzq.gtimg.cn/appstock/app/minute/query?_var=min_data&code=sh600795
```

返回标准 JSON（非 JSONP），code 格式：`sh600795` / `sz000725`。

---

## 五、WebFetch 兜底

当所有 Python 数据源都无法满足需求时，通过 WebFetch 直接调东方财富 API（当前网络不可用）：

### 5.1 实时行情（单只）

```
WebFetch: https://push2.eastmoney.com/api/qt/stock/get?secid=1.600795&fields=f43,f44,f45,f46,f47,f48,f50,f57,f58,f60,f116,f117,f162,f167,f168,f169,f170,f171
```

### 关键 fields 对照表

| field | 含义 | field | 含义 |
|-------|------|-------|------|
| f2 | 最新价 | f15 | 最高价 |
| f3 | 涨跌幅% | f16 | 最低价 |
| f4 | 涨跌额 | f17 | 今开 |
| f5 | 成交量(手) | f18 | 昨收 |
| f6 | 成交额 | f20 | 总市值 |
| f7 | 换手率% | f21 | 流通市值 |
| f12 | 股票代码 | f62 | 主力净流入 |

---

## 六、场景决策树

```
用户要查什么？
  │
  ├── 实时行情 / 今日分钟线
  │     └── 同花顺 API (优先，实时数据)
  │
  ├── 历史K线
  │     └── baostock (优先，最稳定)
  │
  ├── 股票基本信息 / 行业 / 成分股
  │     └── baostock (唯一)
  │
  ├── 全市场扫描 → 分批扫 baostock K线
  │
  ├── 自选股实时行情
  │     └── 同花顺 API batch + baostock PE/PB
  │
  ├── 资金流向 / 大单
  │     └── akshare.stock_individual_fund_flow (当前不可用)
  │
  ├── 财务指标
  │     ├── baostock.query_profit_data
  │     └── akshare.stock_financial_analysis_indicator
  │
  └── 龙虎榜 / 融资融券
        └── WebFetch (兜底，当前不可用)
```

## 七、注意事项

1. 本 skill 不构成投资建议，数据仅供研究参考
2. 同花顺 API 返回盘中实时数据，baostock 为盘后更新，交易时段优先使用同花顺
3. 调用 baostock 后务必 `bs.logout()` 释放连接
4. 东方财富 API 在公司网络下被阻断，同花顺 API 当前可正常访问
5. 同花顺 API 请求间隔建议 ≥ 0.3 秒，批量查询已内置限速

---

## 八、自选股管理

自选股列表存储在 `.agents/skills/a-stock-data/watchlist.txt`，每行格式 `股票代码|名称`。

### 8.1 添加自选股

用户说「把XX加入自选」「添加XX到自选股」「关注XX」时，运行：

```bash
python .agents/skills/a-stock-data/scripts/watchlist_add.py <6位股票代码>
```

脚本会自动通过 baostock 验证代码有效性并获取股票名称。支持沪深两市（6开头=上交所，0/2/3开头=深交所）。

### 8.2 删除自选股

用户说「把XX从自选删除」「取消关注XX」时，运行：

```bash
python .agents/skills/a-stock-data/scripts/watchlist_remove.py <6位股票代码>
```

### 8.3 查看自选股列表

用户说「查看我的自选股」「自选股列表」时，运行：

```bash
# 仅列表，不求行情
python .agents/skills/a-stock-data/scripts/watchlist_list.py --simple

# 列表+今日行情
python .agents/skills/a-stock-data/scripts/watchlist_list.py
```

### 8.4 查询自选股行情

用户说「自选股今天表现如何」「自选股行情」时，运行：

```bash
python .agents/skills/a-stock-data/scripts/watchlist_query.py
```

输出格式：按涨跌幅排序的完整表格，含现价、涨跌幅、换手率、成交额、PE、PB，以及涨幅领先/跌幅居前摘要。

### 8.5 清空自选股

用户说「清空自选股」时，先确认再运行：

```bash
python .agents/skills/a-stock-data/scripts/watchlist_clear.py --force
```

### 8.6 自选股文件格式

```text
600795|国电电力
000725|京东方A
300033|同花顺
```

可直接编辑 `.agents/skills/a-stock-data/watchlist.txt` 批量管理。
