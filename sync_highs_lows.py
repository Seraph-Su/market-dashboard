#!/usr/bin/env python3
"""
52 週新高＆新低：每日收盤後算好，寫進 data/highs_lows.json，網頁只負責讀檔顯示。

為什麼不在網頁上即時算：
  • 範圍是「市值 > $10 億的全部美股」約 2500+ 檔，網頁即時下載一年股價要好幾分鐘。
  • Yahoo 封鎖 Streamlit Community Cloud 的 screener endpoint，網頁端拿不到全市場名單。
  所以跟怪物股宇宙名單一樣，交給 GitHub Actions（.github/workflows/highs_lows.yml）每天跑一次。

判定（收盤價）：
  • 新高：當日收盤 ≥ 含當日在內最近 252 個交易日的最高收盤價
  • 新低：當日收盤 ≤ 含當日在內最近 252 個交易日的最低收盤價
  • 上市未滿 252 個交易日的股票不列入（沒有完整的 52 週可比）
  • 記錄最近 WINDOW 個交易日內每一天的新高／新低，網頁可切「今天／近 5 日／近 10 日」

用法：
  python3 sync_highs_lows.py            # 抓 → 寫到 ./data/highs_lows.json
  python3 sync_highs_lows.py --dry-run  # 只抓不寫，印出摘要
"""
import datetime as dt
import json
import pathlib
import sys
import time
from io import StringIO

import pandas as pd
import requests
import yfinance as yf
from yfinance import EquityQuery as Q

PATH = "data/highs_lows.json"
MIN_CAP_B = 1.0                 # 市值 > $10 億
LOOKBACK = 252                  # 52 週 ≈ 252 個交易日
WINDOW = 10                     # 記錄最近幾個交易日
MOM_DAYS, MOM_TH = 126, 150.0   # 怪物股標記：半年（126 日）漲幅 ≥ 150%（與怪物股選股器同一門檻）
EXCH_OK = {"NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS"}
SHARE_CLASS = {"GOOG": "GOOGL", "BRK-A": "BRK-B"}
FALLBACK_LEADERS = ["NVDA", "GOOGL", "AAPL", "MSFT", "AMZN", "META", "AVGO", "TSLA"]
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
DRY = "--dry-run" in sys.argv
OUT = pathlib.Path(__file__).resolve().parent / PATH


def universe() -> list:
    """市值 > $10 億的美股普通股（Yahoo 篩選器，依市值由大到小分頁抓）。"""
    q = Q("and", [Q("gt", ["intradaymarketcap", MIN_CAP_B * 1e9]), Q("eq", ["region", "us"])])
    rows, off = [], 0
    while off < 8000:
        r = None
        for attempt in range(3):
            try:
                r = yf.screen(q, size=250, offset=off, sortField="intradaymarketcap", sortAsc=False)
                break
            except Exception as e:
                print(f"  offset {off} 第 {attempt + 1} 次失敗：{str(e)[:120]}")
                time.sleep(3 * (attempt + 1))
        if r is None:
            raise SystemExit("screener 連續三次失敗，這次不更新（保留 repo 裡的舊檔）。")
        qs = r.get("quotes", [])
        rows += qs
        off += 250
        if not qs or off >= r.get("total", 0):
            break
        time.sleep(1)
    keep, seen = [], set()
    for x in rows:
        t = x.get("symbol", "")
        if not t or t in seen or x.get("quoteType") != "EQUITY" or x.get("exchange") not in EXCH_OK:
            continue
        if t in SHARE_CLASS:          # 同公司雙股別只算一檔（GOOG→GOOGL、BRK-A→BRK-B），避免重複計數
            continue
        seen.add(t)
        keep.append({"t": t, "cap": round((x.get("marketCap") or 0) / 1e9, 2),
                     "name": (x.get("shortName") or x.get("longName") or "")[:40]})
    if len(keep) < 1000:
        raise SystemExit(f"只取得 {len(keep)} 檔，明顯不完整，這次不更新（保留 repo 裡的舊檔）。")
    return keep


def closes(tickers: list) -> pd.DataFrame:
    """分批下載約 14 個月的日收盤價（還原權息）。"""
    out = []
    for i in range(0, len(tickers), 200):
        ch = tickers[i:i + 200]
        for attempt in range(3):
            try:
                raw = yf.download(ch, period="15mo", interval="1d", auto_adjust=True,
                                  progress=False, threads=True, group_by="column")
                c = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].set_axis(ch, axis=1)
                out.append(c)
                break
            except Exception as e:
                print(f"  批次 {i // 200 + 1} 第 {attempt + 1} 次失敗：{str(e)[:120]}")
                time.sleep(5 * (attempt + 1))
        print(f"  已下載 {min(i + 200, len(tickers))}/{len(tickers)}")
    df = pd.concat(out, axis=1)
    df = df.loc[:, ~df.columns.duplicated()]
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_localize(None)
    # Yahoo 偶爾先放出當日「空殼列」（大多數股票還沒有收盤價）→ 只保留過半股票有價的交易日
    df = df[df.notna().sum(axis=1) >= len(df.columns) * 0.5]
    return df


def leaders(univ: list) -> list:
    """S&P 500 市值前 8 大（與大盤壓力儀表板同一規則）；抓不到成分股名單就用備援名單。"""
    try:
        r = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", headers=UA, timeout=20)
        r.raise_for_status()
        members = set(pd.read_html(StringIO(r.text))[0]["Symbol"].str.replace(".", "-", regex=False))
    except Exception as e:
        print(f"  抓不到 S&P 500 成分股（{str(e)[:80]}）→ 領頭股用備援名單")
        return FALLBACK_LEADERS
    out = []
    for x in univ:                       # univ 已依市值由大到小
        t = SHARE_CLASS.get(x["t"], x["t"])
        if t in members and t not in out:
            out.append(t)
        if len(out) >= 8:
            break
    return out if len(out) >= 6 else FALLBACK_LEADERS


def sectors(tickers: list, known: dict) -> dict:
    """只對有上榜的股票查產業；上次查過的沿用，省下大量請求。"""
    res = {}
    for t in tickers:
        if t in known and known[t][0]:
            res[t] = known[t]
            continue
        sec = ind = ""
        for attempt in range(2):
            try:
                info = yf.Ticker(t).info
                sec, ind = info.get("sector") or "", info.get("industry") or ""
                break
            except Exception:
                time.sleep(2)
        res[t] = [sec, ind]
        time.sleep(0.2)
    return res


def main():
    t0 = time.time()
    print("1/4 向 Yahoo 篩選器要名單（市值 > $10 億）…")
    univ = universe()
    meta = {x["t"]: x for x in univ}
    print(f"    {len(univ)} 檔")

    print("2/4 下載收盤價…")
    c = closes([x["t"] for x in univ])
    full = c.columns[c.notna().sum() >= LOOKBACK + WINDOW]   # 上市未滿一年不列入
    c = c[full].ffill(limit=3)
    hi = c >= c.rolling(LOOKBACK, min_periods=LOOKBACK).max()
    lo = c <= c.rolling(LOOKBACK, min_periods=LOOKBACK).min()
    dates = [d.date().isoformat() for d in c.index[-WINDOW:]]       # 由舊到新，最後一個＝今天
    hw, lw = hi.iloc[-WINDOW:], lo.iloc[-WINDOW:]
    print(f"    有完整 52 週資料：{len(full)} 檔；資料日期 {dates[-1]}")

    print("3/4 整理上榜名單…")
    last = c.iloc[-1]
    hi252 = c.iloc[-LOOKBACK:].max()
    lo252 = c.iloc[-LOOKBACK:].min()
    chg1 = (c.iloc[-1] / c.iloc[-2] - 1) * 100
    mom6 = (c.iloc[-1] / c.iloc[-MOM_DAYS - 1] - 1) * 100
    rows = []
    for t in c.columns:
        hd = [WINDOW - 1 - i for i, v in enumerate(hw[t].tolist()) if v]   # 0＝今天、1＝前一個交易日…
        ld = [WINDOW - 1 - i for i, v in enumerate(lw[t].tolist()) if v]
        if not hd and not ld:
            continue
        m = meta[t]
        rows.append({
            "t": t, "name": m["name"], "cap": m["cap"],
            "px": round(float(last[t]), 2),
            "chg1": round(float(chg1[t]), 2),
            "from_hi": round(float(last[t] / hi252[t] - 1) * 100, 2),
            "from_lo": round(float(last[t] / lo252[t] - 1) * 100, 2),
            "mom6": round(float(mom6[t]), 1) if pd.notna(mom6[t]) else None,
            "hi": sorted(hd), "lo": sorted(ld),
        })

    print(f"4/4 查 {len(rows)} 檔上榜股票的產業、找領頭股…")
    known = {}
    if OUT.exists():
        try:
            known = {r["t"]: [r.get("sector", ""), r.get("industry", "")]
                     for r in json.loads(OUT.read_text(encoding="utf-8")).get("rows", [])}
        except Exception:
            pass
    sec = sectors([r["t"] for r in rows], known)
    for r in rows:
        r["sector"], r["industry"] = sec.get(r["t"], ["", ""])
    rows.sort(key=lambda r: -r["cap"])

    counts = [{"d": d, "hi": int(hw.iloc[i].sum()), "lo": int(lw.iloc[i].sum())} for i, d in enumerate(dates)]
    payload = {
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "as_of": dates[-1], "dates": dates, "window": WINDOW, "lookback": LOOKBACK,
        "min_cap_b": MIN_CAP_B, "mom_th": MOM_TH,
        "universe": len(univ), "scanned": int(len(full)),
        "leaders": leaders(univ), "counts": counts, "rows": rows,
    }
    print(f"完成（{time.time() - t0:.0f} 秒）：今天新高 {counts[-1]['hi']}、新低 {counts[-1]['lo']}；"
          f"近 {WINDOW} 日上榜 {len(rows)} 檔；領頭股 {payload['leaders']}")
    if DRY:
        print("[dry-run] 不寫檔")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"✅ 已寫入 {OUT}（{OUT.stat().st_size / 1024:.0f} KB）")


if __name__ == "__main__":
    main()
