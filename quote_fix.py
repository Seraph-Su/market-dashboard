"""
補上 Yahoo 日線「空殼列」缺的最新收盤價（2026-12-11）。

問題：Yahoo 收盤後常先放出當日日線列，只有成交量、收盤價是 NaN，有時好幾個小時都不補。
頁面丟掉 NaN 列之後，就會拿前一天的收盤當「最新」，年線／季線狀態跟著落後一天
（例：2026-12-10 SPY 已跌到年線下，頁面卻還顯示 12-09 的年線之上）。

做法：抓近幾天的 5 分鐘線，取每檔最新交易日的最後一筆成交價；
若日線缺這一天（或這一天是 NaN），就用它補上。日線本身有值時完全不動。
"""
import pandas as pd
import yfinance as yf


def fill_latest_close(close: pd.DataFrame, tickers=None) -> tuple:
    """close：日收盤 DataFrame（index 為日期、欄為代碼）。
    回傳 (補好的 close, 被補的代碼清單)。任何錯誤都回傳原資料，不影響頁面。"""
    tickers = list(tickers if tickers is not None else close.columns)
    try:
        raw = yf.download(tickers, period="5d", interval="5m", auto_adjust=True,
                          progress=False, threads=True, group_by="column")
        if raw is None or raw.empty:
            return close, []
        intra = raw["Close"]
        if isinstance(intra, pd.Series):
            intra = intra.to_frame(tickers[0])
        intra.columns = [c[-1] if isinstance(c, tuple) else str(c) for c in intra.columns]
        idx = intra.index
        if getattr(idx, "tz", None) is not None:
            idx = idx.tz_convert("America/New_York")
        intra.index = idx
        filled = []
        out = close.copy()
        for t in tickers:
            if t not in intra.columns:
                continue
            s = intra[t].dropna()
            if s.empty:
                continue
            day = pd.Timestamp(s.index[-1].date())
            have = t in out.columns and day in out.index and pd.notna(out.at[day, t])
            last_daily = out[t].dropna().index.max() if t in out.columns else None
            if have or (last_daily is not None and day <= last_daily):
                continue
            if day not in out.index:
                out.loc[day] = float("nan")
                out = out.sort_index()
            out.at[day, t] = float(s.iloc[-1])
            filled.append(t)
        return out, filled
    except Exception:
        return close, []
