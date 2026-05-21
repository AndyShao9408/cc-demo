---
name: a-stock-data
description: A股数据查询，多数据源互补（baostock主力 + akshare补充 + WebFetch兜底）。当用户查询A股行情、K线、财务、行业、资金流向等数据时使用。支持在网络受限环境下自动切换数据源。
allowed-tools: Bash
---

# A股数据查询 — 三源互补方案

根据当前网络环境自动选择最优数据源。日常企业网络下 baostock 稳定可用，akshare 部分接口可用，WebFetch 作为兜底。

## 环境依赖

```bash
pip install baostock akshare
```

## 数据源优先级

| 优先级 | 数据源 | 适用场景 | 当前网络 |
|--------|--------|---------|:---:|
| 1 | **baostock** | K线、基本面、行业、指数 | ✅ 稳定 |
| 2 | **akshare** | 资金流向、财务指标 | ⚠️ 部分可用 |
| 3 | **WebFetch** | 实时行情、龙虎榜等 | ✅ 始终可用 |

---

## 一、baostock 接口（主力）

### 使用规则
- 每次调用前必须 `bs.login()`，结束后 `bs.logout()`
- 股票代码格式：上交所 `sh.600795`，深交所 `sz.000001`
- 日期格式：`YYYY-MM-DD`
- 复权类型：`'1'` 后复权，`'2'` 前复权，`'3'` 不复权

### 1.1 历史 K 线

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

### 1.2 股票基本信息

```python
rs = bs.query_stock_basic(code='sh.600795')
# 返回：代码、名称、上市日期、退市日期、类型(1=股票)、状态(1=上市)
```

### 1.3 行业分类

```python
rs = bs.query_stock_industry(code='sh.600795')
# 返回：日期、代码、名称、所属行业(证监会标准)
```

### 1.4 利润表

```python
rs = bs.query_profit_data(code='sh.600795', year=2024, quarter=4)
```

### 1.5 指数成分股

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

### 1.6 其他常用

```python
# 交易日查询
rs = bs.query_trade_dates(start_date='2025-01-01', end_date='2025-05-21')

# 除权除息
rs = bs.query_dividend_data(code='sh.600795', year='2025')
```

---

## 二、akshare 接口（补充）

仅在 baostock 不支持时使用。当前网络下这些接口**已确认可用**：

### 2.1 个股资金流向

```python
import akshare as ak
df = ak.stock_individual_fund_flow(stock='600795', market='sh')
# 返回：日期、主力净流入、超大单、大单、中单、小单等
```

### 2.2 财务指标

```python
df = ak.stock_financial_analysis_indicator(symbol='600795')
# 返回：ROE、毛利率、净利率、资产负债率等主要财务指标
```

### 2.3 历史 K 线（网络良好时）

```python
# 仅当网络能直连东方财富时可用
df = ak.stock_zh_a_hist(symbol='600795', period='daily',
    start_date='20250501', end_date='20250521', adjust='qfq')
```

---

## 三、WebFetch 兜底

当 baostock 和 akshare 都无法满足需求时，通过 WebFetch 直接调东方财富 API：

### 3.1 实时行情（单只）

```
WebFetch: https://push2.eastmoney.com/api/qt/stock/get?secid=1.600795&fields=f43,f44,f45,f46,f47,f48,f50,f57,f58,f60,f116,f117,f162,f167,f168,f169,f170,f171
```

### 3.2 实时行情（批量）

```
WebFetch: https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=5&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f12&fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048&fields=f12,f14,f2,f3,f4,f5,f6,f7,f15,f16,f17,f18,f20,f21,f62
```

### 3.3 龙虎榜

```
WebFetch: https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=20&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f12&fs=m:0+t:6&fields=f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87,f204,f205,f124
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

**注意**：所有数值需除以 100 或 10000 才能得到实际值（如 f2=490 表示 4.90 元）。

---

## 四、场景决策树

```
用户要查什么？
  │
  ├── 历史K线
  │     └── baostock (优先，最稳定)
  │
  ├── 股票基本信息 / 行业 / 成分股
  │     └── baostock (唯一)
  │
  ├── 实时行情（单只）
  │     ├── 先试 akshare.stock_zh_a_hist (当日)
  │     └── 不行用 WebFetch stock/get
  │
  ├── 全市场扫描 → 分批扫 baostock K线
  │
  ├── 资金流向 / 大单
  │     └── akshare.stock_individual_fund_flow (可用)
  │
  ├── 财务指标
  │     ├── baostock.query_profit_data
  │     └── akshare.stock_financial_analysis_indicator
  │
  └── 龙虎榜 / 融资融券
        └── WebFetch (兜底)
```

## 五、注意事项

1. 本 skill 不构成投资建议，数据仅供研究参考
2. baostock 数据为盘后更新（非实时），交易时段用 WebFetch 获取实时数据
3. 调用 baostock 后务必 `bs.logout()` 释放连接
4. 东方财富 API 部分接口在公司网络下被阻断（clist/get 路径），WebFetch 可绕过
