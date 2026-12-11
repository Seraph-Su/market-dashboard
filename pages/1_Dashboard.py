import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from quote_fix import fill_latest_close
# 直接打開 /Dashboard 網址時 app.py 的 layout="wide" 不一定生效，頁面自己再設一次
st.set_page_config(layout="wide")
import re
st.markdown("""
<style>
  /* ── 全頁字級放大（適合 50 歲以上閱讀）2026-09-15 ───────────────
     rem 以 html 根字級為準：16px → 20px，本頁所有 rem 尺寸一次放大 1.25 倍。 */
  html { font-size: 20px; }
  body, .stApp, [data-testid="stAppViewContainer"] { font-size: 1rem; line-height: 1.65; }
  [data-testid="stMarkdownContainer"] p,
  [data-testid="stMarkdownContainer"] li { font-size: 1rem; line-height: 1.65; }
  [data-testid="stMetricValue"] { font-size: 1.9rem !important; }
  [data-testid="stMetricValue"] div, [data-testid="stMetricValue"] p { font-size: 1.6rem !important; font-weight: 700; }
  [data-testid="stMetricLabel"] p { font-size: 1rem !important; }
  [data-testid="stMetricDelta"] { font-size: 1rem !important; }
  .stButton button p { font-size: 1rem; }
  [data-testid="stExpander"] summary p, details summary { font-size: 1.05rem; }
  [data-testid="stSidebar"] * { font-size: 1rem; }
  [data-testid="stSidebarNav"] a span, [data-testid="stSidebarNavLink"] span { font-size: 1.02rem; }
  .block-container { padding-top: 3.4rem; padding-bottom: 1rem; }

  /* ── 2026-12 改版：深色面板式儀表板 ───────────────────────────── */
  .dz-top   { display:flex; align-items:center; flex-wrap:wrap; gap:10px 20px; padding:2px 2px 4px; }
  .dz-sym   { font-size:1.75rem; font-weight:800; color:#f1f5f9; letter-spacing:.01em; }
  .dz-px    { font-size:1.75rem; font-weight:800; color:#4ade80; margin-left:-8px; }
  .dz-meta  { color:#94a3b8; font-size:1.05rem; }
  .dz-meta b{ font-weight:600; }
  .dz-sep   { width:1px; height:28px; background:#334155; }
  .dz-tag   { border:1.5px solid currentColor; border-radius:8px; padding:1px 12px; font-weight:700; font-size:1.02rem; }
  .dz-pill  { border:2px solid currentColor; border-radius:12px; padding:6px 20px; font-weight:800;
              font-size:1.2rem; display:inline-flex; align-items:center; gap:10px; white-space:nowrap; }
  .dz-dot   { width:18px; height:18px; border-radius:50%; background:currentColor; display:inline-block; }

  .dz-panel { background:#0e1824; border:1px solid #1e2b3a; border-radius:14px; overflow:hidden; margin-bottom:2px; }
  .dz-phd   { display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;
              padding:14px 22px; border-bottom:1px solid #1e2b3a; }
  .dz-h1    { font-size:1.6rem; font-weight:800; color:#f1f5f9; }
  .dz-h2    { font-size:1.18rem; font-weight:700; color:#e2e8f0; display:flex; align-items:center; gap:10px; }
  .dz-flag  { font-size:1.1rem; font-weight:700; display:flex; align-items:center; gap:8px; }
  .dz-status{ display:grid; grid-template-columns:1fr 1fr; border-bottom:1px solid #1e2b3a; }
  .dz-status > div { padding:14px 22px 16px; }
  .dz-status > div + div { border-left:1px solid #1e2b3a; }
  .dz-lbl   { color:#cbd5e1; font-size:1rem; }
  .dz-big   { font-size:1.9rem; font-weight:800; line-height:1.35; margin:2px 0; }
  .dz-sub   { color:#94a3b8; font-size:1rem; }
  .dz-body  { padding:14px 18px 18px; }
  .dz-body > .dz-h2 { margin:0 4px 12px; }

  .dz-card  { background:#0b141e; border:1px solid #1f2c3b; border-radius:12px; padding:14px 14px; }
  /* auto-fit：依容器寬度自動換行，側欄展開或手機上卡片也不會被擠扁 */
  .dz-g5    { display:grid; grid-template-columns:repeat(auto-fit,minmax(205px,1fr)); gap:12px; }
  .dz-g3    { display:grid; grid-template-columns:repeat(auto-fit,minmax(198px,1fr)); gap:12px; }
  .dz-g4    { display:grid; grid-template-columns:repeat(auto-fit,minmax(105px,1fr)); gap:8px; }
  .dz-g2    { display:grid; grid-template-columns:repeat(auto-fit,minmax(440px,1fr)); gap:14px; }

  .dz-ind   { display:flex; gap:12px; align-items:flex-start; }
  .dz-ico   { flex:0 0 auto; width:48px; height:48px; border-radius:50%; border:1.5px solid;
              display:flex; align-items:center; justify-content:center; }
  .dz-ind-t { color:#e2e8f0; font-size:0.98rem; font-weight:600; line-height:1.35; }
  .dz-ind-v { font-size:1.75rem; font-weight:800; line-height:1.3; }
  .dz-ind-s { color:#cbd5e1; font-size:0.95rem; }
  .dz-bar   { height:8px; background:#253244; border-radius:4px; margin:12px 4px 2px; position:relative; }
  .dz-bar > i { display:block; height:100%; border-radius:4px; }
  .dz-bar > b { position:absolute; top:-3px; width:2px; height:14px; background:#64748b; border-radius:1px; }

  .dz-combo { display:flex; gap:12px; align-items:center; }
  .dz-ring  { flex:0 0 auto; width:70px; height:70px; border-radius:50%; display:flex; align-items:center; justify-content:center; }
  .dz-ring > div { width:48px; height:48px; border-radius:50%; background:#0b141e; }
  .dz-prob  { font-size:1.7rem; font-weight:800; line-height:1.15; }
  .dz-prob small { font-size:1.2rem; }
  .dz-cname { color:#e2e8f0; font-size:1.02rem; font-weight:700; line-height:1.35; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .dz-cnote { color:#94a3b8; font-size:0.9rem; }
  .dz-cfoot { border-top:1px solid #1f2c3b; margin-top:12px; padding-top:8px; color:#cbd5e1; font-size:0.98rem; }

  .dz-chip  { background:#0b141e; border:1px solid #1f2c3b; border-radius:10px; padding:6px 4px; text-align:center; line-height:1.3; }
  .dz-chip .t { color:#f1f5f9; font-weight:800; font-size:1.02rem; letter-spacing:.03em; }
  .dz-chip .m { font-size:1.15rem; font-weight:800; }
  .dz-chip .d { font-size:1rem; font-weight:700; }
  .dz-note  { margin-top:10px; font-size:1rem; color:#cbd5e1; display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }

  .dz-kpi   { text-align:center; padding:10px 18px 12px; }
  .dz-kpi + .dz-kpi { border-left:1px solid #1f2c3b; }
  .dz-kpi-l { color:#cbd5e1; font-size:1rem; }
  .dz-kpi-v { font-size:1.9rem; font-weight:800; line-height:1.35; }
  .dz-kpi-s { color:#94a3b8; font-size:0.95rem; }
  .dz-scale { display:flex; justify-content:space-between; color:#94a3b8; font-size:0.85rem; margin:2px 4px 0; }
  .dz-pair  { display:grid; grid-template-columns:1fr 1fr; background:#0b141e; border:1px solid #1f2c3b; border-radius:12px; }

  /* 窄螢幕（手機）：狀態列改上下排、大組合卡改單欄 */
  @media (max-width: 900px)  {
    .dz-status { grid-template-columns:1fr; }
    .dz-status > div + div { border-left:none; border-top:1px solid #1e2b3a; }
    .dz-g2 { grid-template-columns:1fr; }
  }
</style>
""", unsafe_allow_html=True)


def html(s):
    """把多行 HTML 壓成一行再送進 st.markdown。
    Markdown 遇到空行或 4 格縮排會把後面的 HTML 當成程式碼區塊印出來，所以一律先壓平。"""
    s = re.sub(r'>\s+<', '><', s.strip())
    s = re.sub(r'\s*\n\s*', ' ', s)
    s = s.replace('$', '&#36;')   # 避免 Streamlit 把兩個 $ 之間當成 LaTeX 數學式
    st.markdown(s, unsafe_allow_html=True)
# ── Data fetch ────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner="載入最新市場數據中…")
def fetch_data():
    # ── 批量下載（不含 CME）────────────────────────────────────────
    # CME 在批量下載時 Yahoo Finance 偶爾靜默失敗，改成單獨下載以確保可靠
    main_tickers = ['SPY','IWM','IWF','IWD','^VIX','^VIX3M',
                    'HYG','IEI','RSP','XLP','XLY',
                    'XLK','XLF','XLV','XLE','XLI','XLB','XLU']
    # period 相對參數避免 yfinance 內部 SQLite 快取回傳舊資料
    raw   = yf.download(main_tickers, period="400d", interval="1d",
                        auto_adjust=True, progress=False)
    close = raw['Close'].copy()
    # c[-1] 相容 ('Close','SPY') 及 ('SPY',) 等不同 yfinance 版本的 tuple 結構
    close.columns = [c[-1] if isinstance(c, tuple) else str(c) for c in close.columns]
    # ── CME 單獨下載 ───────────────────────────────────────────────
    cme_raw = yf.download("CME", period="400d", interval="1d",
                           auto_adjust=True, progress=False)
    if not cme_raw.empty:
        cme_close = cme_raw['Close'].squeeze()
        # 移除 timezone 差異後 reindex 對齊主資料日期
        if hasattr(cme_close.index, 'tz') and cme_close.index.tz is not None:
            cme_close.index = cme_close.index.tz_localize(None)
        if hasattr(close.index, 'tz') and close.index.tz is not None:
            close.index = close.index.tz_localize(None)
        close['CME'] = cme_close.reindex(close.index)
    else:
        close['CME'] = float('nan')
    close.index = pd.to_datetime(close.index).tz_localize(None)
    # 2026-12-11：空殼列的收盤價先用盤中最後成交補上，SPY 錨點就不會把當天整列丟掉
    close, _filled = fill_latest_close(close)
    close = close.dropna(how='all')
    # ── 以 SPY 為錨（2026-09-16 修）──────────────────────────────
    # Yahoo 偶爾會先放出當日「有量沒價」的空殼列：ETF／個股 Close = NaN 但 Volume 有值，
    # 而指數（^VIX）已經有值 → 那一列不會被 dropna(how='all') 丟掉，
    # SPY 等全變 NaN → 所有比值指標變 NaN → _safe() 轉成 0.0，看起來像「不更新」。
    # 只保留 SPY 有收盤價的列，其餘零星缺值向前填補；as_of 會誠實顯示最後一個完整交易日。
    close = close[close['SPY'].notna()].ffill()
    sector_etfs = ['XLK','XLF','XLV','XLE','XLI','XLB','XLU','XLP','XLY']
    def s60(series):
        vals = series.iloc[-60:].tolist()
        return [round(v, 3) if not (v != v) else None for v in vals]
    spy    = close['SPY']
    ma200  = spy.rolling(200).mean()
    ma50   = spy.rolling(50).mean()
    ma60   = spy.ewm(span=60,  adjust=False).mean()
    ma260  = spy.ewm(span=260, adjust=False).mean()
    spy60_s = (spy / ma60 - 1) * 100
    vix      = close['^VIX']
    vix_ma20 = vix.rolling(20).mean()
    vix_vs_ma20_s = (vix / vix_ma20 - 1) * 100
    # ffill() 確保 CME 的 pct_change 不因個別缺值而炸掉
    cme_s     = (close['CME'].ffill().pct_change(10) - spy.pct_change(10)) * 100
    hyg_iei_s = (close['HYG'] / close['IEI']).pct_change(20) * 100
    iwm_s     = (close['IWM'] / spy).pct_change(60) * 100
    gv_s      = (close['IWF'] / close['IWD']).pct_change(20) * 100
    vixr_s    = close['^VIX'] / close['^VIX3M']
    xlp_s     = (close['XLP'] / close['XLY']).pct_change(20) * 100
    rsp_s     = (close['RSP'] / spy).pct_change(60) * 100
    # SPY 距 252 日高（領頭股前哨的適用前提判斷用）
    spy_dist_hi = (spy / spy.rolling(252, min_periods=120).max() - 1) * 100
    # Sector breadth (vectorized)
    ma50_sec  = close[sector_etfs].rolling(50).mean()
    above     = close[sector_etfs] > ma50_sec
    breadth_s = above.sum(axis=1)
    latest = close.index[-1]
    def _safe(val, default=0.0, decimals=2):
        """NaN 安全轉換：避免 float(nan) 傳入後端導致顯示異常"""
        try:
            f = float(val)
            return default if pd.isna(f) else round(f, decimals)
        except Exception:
            return default
    return {
        'as_of':            str(latest.date()),
        'filled':           list(_filled),
        'spy_price':        _safe(spy.iloc[-1]),
        'spy_200ma_val':    _safe(ma200.iloc[-1]),
        'spy_vs_200ma':     _safe((spy.iloc[-1] / ma200.iloc[-1] - 1) * 100),
        'cme_excess_10d':   _safe(cme_s.iloc[-1]),
        'hyg_iei_20d':      _safe(hyg_iei_s.iloc[-1]),
        'iwm_spy_60d':      _safe(iwm_s.iloc[-1]),
        'growth_value_20d': _safe(gv_s.iloc[-1]),
        'vix':              _safe(close['^VIX'].iloc[-1]),
        'vix3m':            _safe(close['^VIX3M'].iloc[-1]),
        'vix_ratio':        _safe(vixr_s.iloc[-1], decimals=3),
        'xlp_xly_20d':      _safe(xlp_s.iloc[-1]),
        'rsp_spy_60d':      _safe(rsp_s.iloc[-1]),
        'sector_breadth':   int(breadth_s.iloc[-1]),
        'spy_vs_60ma':      _safe(spy60_s.iloc[-1]),
        'spy_60ma_val':     _safe(ma60.iloc[-1]),
        'spy_vs_260ma':     _safe((spy.iloc[-1] / ma260.iloc[-1] - 1) * 100),
        'vix_vs_ma20':      _safe(vix_vs_ma20_s.iloc[-1]),
        'vix_ma20_val':     _safe(vix_ma20.iloc[-1]),
        'spy_dist_hi':      _safe(spy_dist_hi.iloc[-1]),
        # Series
        'dates60':        [str(x.date()) for x in close.index[-60:]],
        'cme_series':     s60(cme_s),
        'hyg_iei_series': s60(hyg_iei_s),
        'iwm_series':     s60(iwm_s),
        'gv_series':      s60(gv_s),
        'vixr_series':    s60(vixr_s),
        'xlp_series':     s60(xlp_s),
        'rsp_series':     s60(rsp_s),
        'breadth_series': [int(x) for x in breadth_s.iloc[-60:].tolist()],
        'spy60_series':      s60(spy60_s),
        'vix_ma20_series':   s60(vix_vs_ma20_s),
    }
# ── 領頭股前哨資料 ─────────────────────────────────────────────────
# 備援名單：Yahoo 篩選器失敗時使用（請偶爾手動核對）
FALLBACK_LEADERS = ["NVDA", "GOOGL", "AAPL", "MSFT", "AMZN", "META", "AVGO", "TSLA"]
# 同公司雙股別合併
_SHARE_CLASS = {"GOOG": "GOOGL", "BRK-A": "BRK-B"}
@st.cache_data(ttl=86400, show_spinner=False)
def fetch_sp500_members() -> set:
    import requests
    from io import StringIO
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    resp = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                        headers=headers, timeout=15)
    resp.raise_for_status()
    df = pd.read_html(StringIO(resp.text))[0]
    return set(df["Symbol"].str.replace(".", "-", regex=False).tolist())
@st.cache_data(ttl=86400, show_spinner=False)
def _live_leader_list(n: int = 8) -> tuple:
    """S&P 500 市值前 n 大（合併雙股別、只留成分股）。任何一步失敗就丟出例外。
    例外不會被 st.cache_data 快取，下次重新整理會再試；成功的名單快取一天。"""
    from yfinance import EquityQuery
    q = EquityQuery('and', [
        EquityQuery('gt', ['intradaymarketcap', 200_000_000_000]),
        EquityQuery('eq', ['region', 'us']),
    ])
    res = yf.screen(q, size=25, sortField='intradaymarketcap', sortAsc=False)
    # 2026-12-07 保險：成分股名單抓不到就不用即時名單（以前會跳過過濾，
    # 讓 TSM、SPCX 這類非成分股／新上市股票混進來，燈號跟著失真）
    members = fetch_sp500_members()
    out, seen = [], set()
    for x in res.get('quotes', []):
        s = x.get('symbol', '')
        if not s or '.' in s:
            continue
        s = _SHARE_CLASS.get(s, s)
        if s in seen or s not in members:
            continue   # 排除 TSM、SPCX 等非 S&P 500 成分（外國發行人/新上市）
        seen.add(s)
        out.append(s)
        if len(out) >= n:
            break
    if len(out) < 6:
        raise ValueError(f"即時名單只有 {len(out)} 檔")
    return tuple(out)
def fetch_leader_list(n: int = 8) -> tuple:
    """每日自動抓 S&P 500 市值前 n 大；Yahoo 或維基任一失敗就用備援名單（畫面會標示）。"""
    try:
        return _live_leader_list(n)
    except Exception:
        return tuple(FALLBACK_LEADERS)
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_leaders(leaders: tuple):
    """領頭股健康度：收盤站上 EMA60 的檔數（無緩衝＝黃燈用；2% 緩衝＝紅燈用）"""
    raw = yf.download(list(leaders), period="400d", interval="1d",
                      auto_adjust=True, progress=False)
    close = raw['Close'].copy()
    close.columns = [c[-1] if isinstance(c, tuple) else str(c) for c in close.columns]
    close.index = pd.to_datetime(close.index).tz_localize(None)
    close, _ = fill_latest_close(close, list(leaders))
    close = close.dropna(how='all')
    detail, above0_cols = [], {}
    for t in leaders:
        if t not in close.columns:
            continue
        c = close[t].dropna()
        if len(c) < 80:
            continue
        e = c.ewm(span=60, adjust=False).mean()
        above0_cols[t] = c > e
        dist = float(c.iloc[-1] / e.iloc[-1] - 1) * 100
        detail.append({
            "t": t,
            "dist": round(dist, 1),
            "up0": dist > 0,          # 無緩衝：站上 EMA60
            "up2": dist > -2.0,       # 2% 緩衝：跌破 EMA60 達 2% 以上才算破
        })
    h0 = sum(d["up0"] for d in detail)
    h2 = sum(d["up2"] for d in detail)
    h_all = pd.DataFrame(above0_cols).sum(axis=1)
    h_ma10 = h_all.rolling(10).mean()
    # 方向：10日均線近兩週（10個交易日）的變化量
    delta10 = float(h_ma10.iloc[-1] - h_ma10.iloc[-11]) if len(h_ma10.dropna()) > 11 else 0.0
    # 近 250 日逐日燈號（用來回算「連續關門」天數與 2000 年式的結構性分歧）
    h2_all = pd.DataFrame({t: close[t].dropna() > close[t].dropna().ewm(span=60, adjust=False).mean() * 0.98
                           for t in above0_cols}).sum(axis=1)
    _d10s = h_ma10 - h_ma10.shift(10)
    _hist = []
    for d in h_all.index[-250:]:
        n0, n2v, dd = h_all.get(d), h2_all.get(d), _d10s.get(d)
        if n0 is None or n2v is None:
            continue
        lt = 'red' if n2v <= 4 else ('yellow' if n0 <= 4 else 'green')
        op = (lt == 'green') or (lt == 'yellow' and (dd is not None and dd == dd and dd <= -0.5))
        _hist.append({"d": str(d.date()), "open": bool(op), "light": lt})
    return {
        "detail": detail, "h0": int(h0), "h2": int(h2), "n": len(detail),
        "series": [int(x) for x in h_all.iloc[-60:].tolist()],
        "ma_series": [round(float(x), 2) for x in h_ma10.iloc[-60:].tolist()],
        "delta10": round(delta10, 2),
        "hist": _hist,
    }
# ── Status functions ──────────────────────────────────────────────
def status(key, val):
    if key=='cme':   return 'red' if val>8 else 'yellow' if val>=5 else 'green'
    if key=='hyg':   return 'red' if val<-1 else 'yellow' if val<0 else 'green'
    if key=='iwm':   return 'red' if val<-5 else 'yellow' if val<-3 else 'green'
    if key=='gv':    return 'red' if val<-3 else 'yellow' if val<-1 else 'green'
    if key=='vixr':  return 'red' if val>=1.1 else 'yellow' if val>=1.0 else 'green'
    if key=='xlp':   return 'red' if val>2 else 'yellow' if val>1 else 'green'
    if key=='rsp':   return 'red' if val<-5 else 'yellow' if val<-3 else 'green'
    if key=='brdth': return 'red' if val<=3 else 'yellow' if val<=5 else 'green'
    if key=='spy60':   return 'yellow' if val > 4.44 or val < -5 else 'green'
    if key=='vixma20': return 'yellow' if val > 0 else 'green'
    return 'green'
# ── Win-rate lookup table ─────────────────────────────────────────
_WR_TABLE = [
    {"dev":"5~10%","vix":"30~40","wr":100.0,"avg":8.11,"n":5},
    {"dev":"0~2%","vix":"30~40","wr":100.0,"avg":11.28,"n":7},
    {"dev":"5~10%","vix":"25~30","wr":100.0,"avg":8.1,"n":44},
    {"dev":"2~5%","vix":"30~40","wr":100.0,"avg":9.54,"n":18},
    {"dev":"2~5%","vix":"25~30","wr":100.0,"avg":9.47,"n":54},
    {"dev":"5~10%","vix":"20~25","wr":92.8,"avg":5.12,"n":111},
    {"dev":"2~5%","vix":"20~25","wr":88.0,"avg":5.3,"n":208},
    {"dev":"5~10%","vix":"18~20","wr":87.5,"avg":3.74,"n":32},
    {"dev":"0~2%","vix":"25~30","wr":83.9,"avg":7.99,"n":31},
    {"dev":"-5~-2%","vix":"15~18","wr":83.3,"avg":4.67,"n":12},
    {"dev":"-2~0%","vix":"15~18","wr":82.2,"avg":4.11,"n":174},
    {"dev":"-5~-2%","vix":"25~30","wr":81.2,"avg":5.3,"n":16},
    {"dev":"5~10%","vix":"15~18","wr":80.7,"avg":2.32,"n":57},
    {"dev":"-5~-2%","vix":"20~25","wr":79.3,"avg":3.65,"n":58},
    {"dev":"-2~0%","vix":"18~20","wr":78.4,"avg":3.72,"n":88},
    {"dev":"-2~0%","vix":"12~15","wr":77.8,"avg":2.63,"n":99},
    {"dev":"-2~0%","vix":"20~25","wr":76.9,"avg":3.4,"n":121},
    {"dev":"2~5%","vix":"18~20","wr":75.2,"avg":2.18,"n":222},
    {"dev":"0~2%","vix":"<12","wr":73.9,"avg":1.96,"n":176},
    {"dev":"2~5%","vix":"<12","wr":73.5,"avg":1.75,"n":377},
    {"dev":"0~2%","vix":"15~18","wr":71.7,"avg":2.17,"n":353},
    {"dev":"0~2%","vix":"12~15","wr":71.2,"avg":2.34,"n":489},
    {"dev":"2~5%","vix":"12~15","wr":69.6,"avg":1.05,"n":843},
    {"dev":"0~2%","vix":"20~25","wr":66.7,"avg":1.45,"n":102},
    {"dev":"0~2%","vix":"18~20","wr":64.9,"avg":1.46,"n":134},
    {"dev":"5~10%","vix":"12~15","wr":64.7,"avg":1.16,"n":68},
    {"dev":"2~5%","vix":"15~18","wr":61.7,"avg":0.65,"n":564},
    {"dev":"-2~0%","vix":"30~40","wr":60.0,"avg":4.75,"n":5},
    {"dev":"-2~0%","vix":"25~30","wr":53.8,"avg":2.54,"n":26},
    {"dev":"-5~-2%","vix":"18~20","wr":50.0,"avg":2.5,"n":34},
    {"dev":"-5~-2%","vix":"30~40","wr":27.3,"avg":1.33,"n":11},
    {"dev":"5~10%","vix":"<12","wr":0.0,"avg":-5.47,"n":8},
]
_WR_INDEX = {(r["dev"], r["vix"]): r for r in _WR_TABLE}
# 20 日（1個月）持有勝率表（2000–2026，年線之上）
_WR_TABLE_20D = [
    {"dev":"0~2%","vix":"30~40","wr":100.0,"avg":4.96,"n":7},
    {"dev":"-2~0%","vix":"30~40","wr":100.0,"avg":7.57,"n":5},
    {"dev":"2~5%","vix":"25~30","wr":87.3,"avg":3.56,"n":55},
    {"dev":"2~5%","vix":"30~40","wr":88.9,"avg":3.31,"n":18},
    {"dev":"-5~-2%","vix":"18~20","wr":85.3,"avg":3.31,"n":34},
    {"dev":"2~5%","vix":"20~25","wr":85.0,"avg":2.16,"n":207},
    {"dev":"-2~0%","vix":"15~18","wr":81.5,"avg":1.87,"n":173},
    {"dev":"0~2%","vix":"25~30","wr":90.3,"avg":4.14,"n":31},
    {"dev":"-5~-2%","vix":"25~30","wr":75.0,"avg":1.49,"n":16},
    {"dev":"5~10%","vix":"18~20","wr":77.4,"avg":1.52,"n":31},
    {"dev":"5~10%","vix":"20~25","wr":74.1,"avg":1.44,"n":112},
    {"dev":"-2~0%","vix":"18~20","wr":77.3,"avg":2.04,"n":88},
    {"dev":"-5~-2%","vix":"20~25","wr":69.0,"avg":1.31,"n":58},
    {"dev":"5~10%","vix":"25~30","wr":63.6,"avg":0.63,"n":44},
    {"dev":"0~2%","vix":"<12","wr":73.6,"avg":0.85,"n":174},
    {"dev":"2~5%","vix":"<12","wr":68.7,"avg":0.62,"n":374},
    {"dev":"0~2%","vix":"15~18","wr":62.8,"avg":0.54,"n":352},
    {"dev":"0~2%","vix":"12~15","wr":66.9,"avg":0.66,"n":490},
    {"dev":"2~5%","vix":"12~15","wr":63.0,"avg":0.40,"n":844},
    {"dev":"2~5%","vix":"18~20","wr":62.9,"avg":0.50,"n":224},
    {"dev":"0~2%","vix":"20~25","wr":64.1,"avg":0.67,"n":103},
    {"dev":"5~10%","vix":"15~18","wr":63.8,"avg":0.14,"n":58},
    {"dev":"2~5%","vix":"15~18","wr":63.7,"avg":0.13,"n":564},
    {"dev":"-2~0%","vix":"20~25","wr":69.4,"avg":1.45,"n":124},
    {"dev":"-2~0%","vix":"12~15","wr":51.5,"avg":-0.31,"n":99},
    {"dev":"-2~0%","vix":"25~30","wr":57.1,"avg":-0.07,"n":28},
    {"dev":"0~2%","vix":"18~20","wr":56.3,"avg":-0.39,"n":135},
    {"dev":"-5~-2%","vix":"15~18","wr":16.7,"avg":-0.99,"n":12},
    {"dev":"-5~-2%","vix":"30~40","wr":45.5,"avg":-1.80,"n":11},
    {"dev":"5~10%","vix":"12~15","wr":56.7,"avg":0.13,"n":67},
    {"dev":"5~10%","vix":"30~40","wr":20.0,"avg":-1.46,"n":5},
    {"dev":"5~10%","vix":"<12","wr":0.0,"avg":-3.92,"n":8},
]
_WR_INDEX_20D = {(r["dev"], r["vix"]): r for r in _WR_TABLE_20D}
def lookup_winrate_20d(dev, vix):
    return _WR_INDEX_20D.get((_dev_bucket(dev), _vix_bucket(vix)))
def _dev_bucket(dev):
    if dev < -5:  return "<-5%"
    if dev < -2:  return "-5~-2%"
    if dev < 0:   return "-2~0%"
    if dev < 2:   return "0~2%"
    if dev < 5:   return "2~5%"
    if dev < 10:  return "5~10%"
    return ">10%"
def _vix_bucket(vix):
    if vix < 12:  return "<12"
    if vix < 15:  return "12~15"
    if vix < 18:  return "15~18"
    if vix < 20:  return "18~20"
    if vix < 25:  return "20~25"
    if vix < 30:  return "25~30"
    if vix < 40:  return "30~40"
    return ">40"
def lookup_winrate(dev, vix):
    return _WR_INDEX.get((_dev_bucket(dev), _vix_bucket(vix)))
BADGE = {
    'green':  '<span class="badge-green">正常</span>',
    'yellow': '<span class="badge-yellow">留意</span>',
    'red':    '<span class="badge-red">警示</span>',
}
VAL_CLASS = {'green':'val-green','yellow':'val-yellow','red':'val-red','neutral':'val-neutral'}
def hex_to_rgba(hex_color, alpha=0.13):
    h = hex_color.lstrip('#')
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return f'rgba({r},{g},{b},{alpha})'
def sparkline(series, color, height=55):
    fig = go.Figure(go.Scatter(
        y=series, mode='lines',
        line=dict(color=color, width=1.5),
        fill='tozeroy', fillcolor=hex_to_rgba(color),
    ))
    fig.update_layout(
        height=height, margin=dict(l=0,r=0,t=0,b=0),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        showlegend=False
    )
    return fig
def color_for(key, st_val, inv=False):
    if st_val=='green':  return '#22c55e'
    if st_val=='yellow': return '#f59e0b'
    return '#ef4444'
def fmt(val):
    return f"+{val}%" if val > 0 else f"{val}%"

# ── Main ──────────────────────────────────────────────────────────
D = fetch_data()
st_cme  = status('cme',   D['cme_excess_10d'])
st_hyg  = status('hyg',   D['hyg_iei_20d'])
st_iwm  = status('iwm',   D['iwm_spy_60d'])
st_xlp  = status('xlp',   D['xlp_xly_20d'])
st_spy60   = status('spy60',   D['spy_vs_60ma'])
st_vixma20 = status('vixma20', D['vix_vs_ma20'])
# IWF/IWD 已從核心移除：60天回測倍率僅0.94x（低於基準），不具預測能力
# 輔助情境指標（VIX 期限結構、RSP/SPY、板塊廣度）已於 2026-09-15 移除顯示；資料仍在 fetch_data 內，需要時可加回。

# ── Combo triggers（先算，整體燈號要用）──
cme_triggered = st_cme in ('yellow','red')
combo1 = cme_triggered and st_iwm != 'green'                    # CME + 小型股弱勢
combo2 = cme_triggered and st_xlp in ('yellow','red')           # 訊號1：CME + 防禦輪動 → 壓力否決
combo3 = cme_triggered and st_iwm != 'green' and st_xlp in ('yellow','red')

# ── 近半月觸發紀錄（2026-10-13）──
#   CME＋IWM 這類組合常常只亮一天就消失，沒注意就錯過。逐日回算最近 15 個日曆天，
#   有亮過就標「近半月曾觸發」並列出日期。只是提醒，不改變否決邏輯（否決仍只看今天）。
RECENT_DAYS = 15
def _combo_history(days=RECENT_DAYS):
    out = {1: [], 2: [], 3: []}
    dts = D.get('dates60') or []
    if not dts:
        return out
    last = pd.Timestamp(dts[-1])
    for i, ds in enumerate(dts):
        if (last - pd.Timestamp(ds)).days > days:
            continue
        c, iw, xp = D['cme_series'][i], D['iwm_series'][i], D['xlp_series'][i]
        if c is None or iw is None or xp is None:
            continue
        ct = status('cme', c) in ('yellow', 'red')
        iw_on = status('iwm', iw) != 'green'
        xp_on = status('xlp', xp) in ('yellow', 'red')
        if ct and iw_on: out[1].append(ds)
        if ct and xp_on: out[2].append(ds)
        if ct and iw_on and xp_on: out[3].append(ds)
    return out
COMBO_HIST = _combo_history()

# ── 整體燈號：否決邏輯，不數燈 ──
# 紅 = 任一 AND 組合成立（否決新倉）；黃 = 只有單燈亮（情境警示，不否決）；綠 = 全無
core_statuses = [st_cme, st_xlp, st_iwm]
n_lit = sum(1 for s in core_statuses if s != 'green')
veto_active = combo1 or combo2
if veto_active:
    overall = 'red'
elif n_lit >= 1:
    overall = 'yellow'
else:
    overall = 'green'

# ── 領頭股燈號（先算，頂列「進場狀態」要用）──
ldr_status, L, ldr_err, _list_is_live = None, None, None, False
try:
    _leader_list = fetch_leader_list()
    _list_is_live = tuple(_leader_list) != tuple(FALLBACK_LEADERS)
    L = fetch_leaders(_leader_list)
    # 兩級判定：紅 = 2% 緩衝後仍 ≤4/8（歷史上僅對應大型頭部）；黃 = 無緩衝 ≤4/8
    ldr_status = 'red' if L['h2'] <= 4 else 'yellow' if L['h0'] <= 4 else 'green'
except Exception as _e:
    ldr_err, L = _e, None

# ── 進場許可：否決燈（AND）＋ 領頭股燈號（帶記憶）合成一個答案 ──
if ldr_status is not None:
    _d10 = L['delta10']
    if ldr_status == 'green':
        ldr_open, ldr_reason = True,  f"領頭股綠燈（{L['h0']}/{L['n']}）"
    elif ldr_status == 'yellow' and _d10 <= -0.5:
        # 2026-12-04 起只有綠燈開門（依據見規則書），讀者頁面不放回測細節
        ldr_open, ldr_reason = False, "惡化黃（綠→黃）"
    elif ldr_status == 'yellow':
        ldr_open, ldr_reason = False, "修復黃（紅→黃）"
    else:
        ldr_open, ldr_reason = False, f"領頭股紅燈（{L['h0']}/{L['n']}）"
    if ldr_open and not veto_active:
        entry = ('green', '可開新倉', '領頭股綠燈且無壓力否決，回到個股觸發與總曝險判斷')
    elif veto_active:
        _which = "、".join(x for x, ok in [("CME＋防禦輪動", combo2), ("CME＋小型股弱勢", combo1)] if ok)
        entry = ('red', '不開新倉、不加碼', f'壓力否決成立（{_which}），持倉交給停損')
    else:
        entry = ('yellow', '不開新倉', f'{ldr_reason}，只有綠燈才開新倉，等燈號回綠')
else:
    entry = ('gray', '無法判定', '領頭股資料未載入，請以壓力否決與個股觸發判斷')

# ── 配色 ──
C = {'green': '#4ade80', 'yellow': '#facc15', 'red': '#f87171', 'gray': '#94a3b8'}
ZONE = {'green': '正常區間', 'yellow': '留意區間', 'red': '警示區間'}
SVG_CHECK = ('<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="M8 12.5l2.7 2.7L16 9.8"/></svg>')

def svg(paths, color, size=26):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')

def pressure(x, calm, yel, red=None):
    """把指標讀數換算成 0~1 的「壓力刻度」：calm→0、留意門檻→0.6、警示門檻→0.85。只用來畫進度條。"""
    top = red if red is not None else yel + (yel - calm) * 0.5
    if x <= yel:
        p = 0.6 * (x - calm) / (yel - calm)
    elif x <= top:
        p = 0.6 + 0.25 * (x - yel) / (top - yel)
    else:
        p = 0.85 + 0.15 * min((x - top) / (top - yel), 1)
    return max(0.03, min(1.0, p))

# ── 頂列 ─────────────────────────────────────────────────────────
_up200 = D['spy_vs_200ma'] >= 0
_ec, _et, _ = entry
top_l, top_r = st.columns([7, 1], vertical_alignment="center")
with top_l:
    html(f"""
    <div class="dz-top">
      <span class="dz-sym">SPY</span><span class="dz-px">${D['spy_price']:,.2f}</span>
      <span class="dz-meta">200日均線 <b style="color:{C['green'] if _up200 else C['red']}">${D['spy_200ma_val']:,.2f}
        ({fmt(D['spy_vs_200ma'])})</b></span>
      <span class="dz-sep"></span>
      <span class="dz-tag" style="color:{C['green'] if _up200 else C['red']}">{'牛市確立' if _up200 else '跌破年線'}</span>
      <span class="dz-sep"></span>
      <span class="dz-meta" {'title="Yahoo 日線尚未入帳，最新收盤以盤中最後成交價補上"' if D.get('filled') else ''}>數據時間 &nbsp;{D['as_of']}{'＊' if D.get('filled') else ''}</span>
      <span style="flex:1"></span>
      <span class="dz-pill" style="color:{C[_ec]}"><span class="dz-dot"></span>{_et}</span>
    </div>""")
with top_r:
    if st.button("🔄 更新數據", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ── 主面板：總體狀態／進場狀態／五大壓力指標 ──────────────────────
ov_map = {
    'green':  ('壓力平穩', '核心壓力指標全數安靜，無否決訊號', '無否決訊號', SVG_CHECK),
    'yellow': ('單燈警示', '單一核心指標亮燈：情境警示，不構成否決', '單燈警示 · 不否決', '⚠'),
    'red':    ('壓力否決', 'CME 與防禦輪動／小型股弱勢同時亮燈（AND 組合觸發）', '否決成立', '⛔'),
}
ov_title, ov_sub, ov_flag, ov_icon = ov_map[overall]

IND = [
    # (標題, 讀數, 燈號, 壓力刻度, 圖示 SVG, 圖示色)
    ("CME 超額報酬", D['cme_excess_10d'], st_cme,
     pressure(D['cme_excess_10d'], -5, 5, 8),
     '<path d="M4 20V10M10 20V14M16 20V8M22 20H2"/><path d="M4 7l5-3 4 4 7-5"/><path d="M16 3h4v4"/>', '#22c55e'),
    ("防禦輪動 XLP/XLY", D['xlp_xly_20d'], st_xlp,
     pressure(D['xlp_xly_20d'], -3, 1, 2),
     '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>', '#60a5fa'),
    ("IWM/SPY", D['iwm_spy_60d'], st_iwm,
     pressure(-D['iwm_spy_60d'], -5, 3, 5),
     '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/>'
     '<circle cx="17" cy="9" r="2.5"/><path d="M16 14.2c2.8.4 5 2.7 5 5.8"/>', '#a78bfa'),
    ("SPY 季線乖離", D['spy_vs_60ma'], st_spy60,
     max(pressure(D['spy_vs_60ma'], 0, 4.44), pressure(-D['spy_vs_60ma'], 0, 5)),
     '<rect x="3" y="3" width="18" height="18" rx="2.5"/><path d="M7 15l3.5-4 3 2.5L18 8"/>', '#fb923c'),
    ("VIX 距 MA20", D['vix_vs_ma20'], st_vixma20,
     pressure(D['vix_vs_ma20'], -20, 0),
     '<path d="M2 12h4l2.5-6 4.5 12 2.5-6H22"/>', '#2dd4bf'),
]
_cards = []
for title, v, s, p, ico, icol in IND:
    _cards.append(f"""
    <div class="dz-card">
      <div class="dz-ind">
        <div class="dz-ico" style="border-color:{icol}88;background:{icol}1f">{svg(ico, icol)}</div>
        <div style="min-width:0">
          <div class="dz-ind-t">{title}</div>
          <div class="dz-ind-v" style="color:{C[s]}">{fmt(v)}</div>
          <div class="dz-ind-s">{ZONE[s]}</div>
        </div>
      </div>
      <div class="dz-bar" title="壓力刻度：刻線＝留意門檻，越長越接近警示">
        <i style="width:{p*100:.0f}%;background:{C[s]}"></i><b style="left:60%"></b>
      </div>
    </div>""")

html(f"""
<div class="dz-panel">
  <div class="dz-phd">
    <span class="dz-h1">📊 大盤壓力儀表板</span>
    <span class="dz-flag" style="color:{C[overall]}">{ov_flag} {ov_icon}</span>
  </div>
  <div class="dz-status">
    <div><div class="dz-lbl">總體狀態</div>
      <div class="dz-big" style="color:{C[overall]}">{ov_title}</div>
      <div class="dz-sub">{ov_sub}</div></div>
    <div><div class="dz-lbl">進場狀態</div>
      <div class="dz-big" style="color:{C[entry[0]]}">{entry[1]}</div>
      <div class="dz-sub">{entry[2]}</div></div>
  </div>
  <div class="dz-body">
    <div class="dz-h2">五大壓力指標（當前讀數）</div>
    <div class="dz-g5">{''.join(_cards)}</div>
  </div>
</div>""")

with st.expander("五大指標說明與 60 日走勢"):
    cme_v, xl_v, iwm_v = D['cme_excess_10d'], D['xlp_xly_20d'], D['iwm_spy_60d']
    s60v, vmv = D['spy_vs_60ma'], D['vix_vs_ma20']
    _desc = [
        ("CME 超額報酬（10日）",
         (f"CME跑贏SPY {cme_v}%，警示區間（單獨倍率僅1.10x，須配合IWM/SPY同時觸發才有力）" if st_cme in ('yellow','red')
          else f"CME明顯跑輸（{cme_v}%），歷史看漲信號" if cme_v < -3
          else "CME相對報酬中性，無明顯信號"),
         "實證倍率 1.41x（單獨）/ 3.08x（+IWM）· 否決燈，需與防禦輪動或小型股同亮", D['cme_series'], st_cme),
        ("防禦輪動 XLP/XLY（20日）",
         (f"防禦輪動 {xl_v}%，但 CME 未同亮 → 單燈情境、不否決。回測：單獨此燈亮時 SPY 一個月 +1.83%／勝率 73%（爬憂慮之牆），不是離場訊號"
          if st_xlp in ('yellow','red') and not combo2
          else f"防禦輪動 {xl_v}% 且 CME 同亮 → 訊號1 成立，否決新倉" if st_xlp in ('yellow','red')
          else f"景氣循環領先（{fmt(xl_v)}），市場情緒偏進取"),
         "實證倍率 2.50x · 否決燈，需與 CME 同亮", D['xlp_series'], st_xlp),
        ("IWM/SPY 小型股（60日）",
         (f"小型股60日跑輸大型股 {abs(iwm_v)}%，風險偏好惡化" if st_iwm == 'red'
          else f"小型股相對弱勢（{iwm_v}%），需觀察" if st_iwm == 'yellow'
          else f"小型股同步（{fmt(iwm_v)}），風險偏好正常"),
         "實證倍率 1.55x · 否決燈，需與 CME 同亮", D['iwm_series'], st_iwm),
        ("SPY 季線乖離率（EMA 60）",
         (f"SPY 偏離季線 {fmt(s60v)}，已超過 90 分位（+4.44%），留意過熱修正風險" if st_spy60 == 'yellow' and s60v > 0
          else f"SPY 跌破季線 {fmt(s60v)}，短線走弱" if st_spy60 == 'yellow'
          else f"SPY 距季線 {fmt(s60v)}，位置健康（季線 ${D['spy_60ma_val']}，90 分位 +4.44%）"),
         "情境指標，不參與否決", D['spy60_series'], st_spy60),
        ("VIX 距 MA20",
         (f"VIX 漲破 MA20，偏離 {fmt(vmv)}，恐慌情緒升溫" if st_vixma20 == 'yellow'
          else f"VIX 低於 MA20（{fmt(vmv)}），恐慌情緒平穩（MA20：{D['vix_ma20_val']}）"),
         "情境指標，不參與否決", D['vix_ma20_series'], st_vixma20),
    ]
    _cols = st.columns(5)
    for i, (col, (t, d, note, series, s)) in enumerate(zip(_cols, _desc)):
        with col:
            html(f'<div style="font-weight:700;color:#e2e8f0">{t}</div>'
                 f'<div style="color:#94a3b8;font-size:0.92rem;line-height:1.55;margin:4px 0">{d}</div>'
                 f'<div style="color:#64748b;font-size:0.85rem">{note}</div>')
            st.plotly_chart(sparkline(series, color_for('', s)), use_container_width=True,
                            config={'displayModeBar': False}, key=f"spark_{i}")
    st.caption("進度條＝壓力刻度：讀數越接近警示門檻越長，灰色刻線為「留意」門檻。"
               "只有 CME 與防禦輪動／小型股「同時」亮燈（AND 組合）才構成否決。")

# ── 關鍵訊號組合機率 ＋ 領先股票健康度 ───────────────────────────
combos = [
    (combo1, 66.7, "3.08x", "CME＋小型股弱勢", "CME +5~8%  ＋  IWM/SPY 60日 &lt;−5%",
     "最強組合，下跌>5%機率 66.7%（n=45）；Permutation test p<0.001，95% CI 52~79%"),
    (combo2, 54.3, "2.50x", "CME＋防禦輪動", "CME +5~8%  ＋  防禦輪動 XLP/XLY >1%",
     "樣本最充足組合（n=129），超過五成下跌機率"),
    (combo3, 46.2, "3.05x", "三核心同步", "CME +5~8%  ＋  IWM/SPY 60日 &lt;−3%  ＋  防禦輪動 XLP/XLY >1%",
     "三核心同步觸發，下跌>5%機率 46.2%（n=39，2016後）；Permutation test p<0.001，95% CI 32~61%"),
]
cl, cr = st.columns([1.25, 1])
with cl:
    _cc = []
    for k, (active, prob, lift, name, cond, desc) in enumerate(combos, start=1):
        hist = COMBO_HIST.get(k, [])
        if active:
            rc, foot = C['red'], f'<b style="color:{C["red"]}">● 觸發中</b>'
        elif hist:
            rc, foot = C['yellow'], f'近 {RECENT_DAYS} 天觸發 <b style="color:{C["yellow"]}">{len(hist)} 天</b>'
        else:
            rc, foot = '#64748b', f'近 {RECENT_DAYS} 天 <b style="color:#94a3b8">未觸發</b>'
        _cc.append(f"""
        <div class="dz-card">
          <div class="dz-combo">
            <div class="dz-ring" style="background:conic-gradient({rc} {prob}%, #253244 0)"><div></div></div>
            <div style="min-width:0">
              <div class="dz-prob" style="color:{rc}">{prob:.1f}<small>%</small></div>
              <div class="dz-cnote" style="white-space:nowrap">下跌&gt;5%機率</div>
            </div>
          </div>
          <div class="dz-cname" style="margin-top:8px">{name}</div>
          <div class="dz-cfoot">{foot}</div>
        </div>""")
    html(f"""
    <div class="dz-panel"><div class="dz-body">
      <div class="dz-h2">關鍵訊號組合機率</div>
      <div class="dz-g3">{''.join(_cc)}</div>
    </div></div>""")
    with st.expander("組合條件與觸發日期"):
        for k, (active, prob, lift, name, cond, desc) in enumerate(combos, start=1):
            hist = COMBO_HIST.get(k, [])
            _d = "、".join(pd.Timestamp(x).strftime("%m/%d") for x in hist) if hist else "無"
            html(f'<div style="margin-bottom:10px"><b style="color:#e2e8f0">{name}</b>'
                 f'<span style="color:#64748b">　{cond}</span>'
                 f'<div style="color:#94a3b8;font-size:0.92rem">{desc}；實證倍率 {lift}</div>'
                 f'<div style="color:#94a3b8;font-size:0.92rem">近 {RECENT_DAYS} 天觸發日：{_d}</div></div>')
        st.caption("圓環＝歷史上該組合觸發後的下跌 >5% 機率。紅＝今天觸發中、黃＝近半月曾觸發、灰＝未觸發。"
                   "否決只看今天，近半月紀錄只是提醒。")

with cr:
    if L is not None:
        _chips = "".join(
            f'<div class="dz-chip"><div class="t">{d["t"]}</div>'
            f'<div class="m" style="color:{C["green"] if d["up0"] else C["red"]}">{"✓" if d["up0"] else "✗"}</div>'
            f'<div class="d" style="color:{C["green"] if d["up0"] else C["red"]}">{d["dist"]:+.1f}%</div></div>'
            for d in L['detail'])
        _d10 = L['delta10']
        if _d10 <= -0.5:
            dir_txt, dir_col = f"↘ 惡化中（10日均兩週 {_d10:+.1f} 檔）", C['red']
        elif _d10 >= 0.5:
            dir_txt, dir_col = f"↗ 修復中（10日均兩週 {_d10:+.1f} 檔）", C['green']
        else:
            dir_txt, dir_col = f"→ 持平（10日均兩週 {_d10:+.1f} 檔）", C['gray']
        _lt = {'green': ('✓', '綠燈', '隊形完整'), 'yellow': ('⚠', '黃燈', '隊形出現裂痕'),
               'red': ('⛔', '紅燈', '隊形嚴重瓦解')}[ldr_status]
        html(f"""
        <div class="dz-panel"><div class="dz-body">
          <div class="dz-h2" style="justify-content:space-between">
            <span>領先股票健康度 <span title="收盤價 vs EMA60。無緩衝 ≤4 檔亮黃燈、跌破 2% 緩衝 ≤4 檔亮紅燈"
              style="color:#94a3b8;cursor:help">ⓘ</span></span>
            <span style="font-size:0.85rem;font-weight:500;color:#64748b">
              {'名單每日自動更新' if _list_is_live else '<span style="color:#facc15" title="抓不到 S&P 500 成分股名單或市值排名，暫用固定的 8 檔備援名單">⚠ 使用備援名單</span>'}</span>
          </div>
          <div class="dz-g4">{_chips}</div>
          <div class="dz-note">
            <b style="color:{C[ldr_status]}">{_lt[0]} 整體狀態：{_lt[1]}</b>
            <span>{_lt[2]}（{L['h0']}/{L['n']} 站上 EMA60）</span>
            <span style="color:{dir_col}">{dir_txt}</span>
          </div>
        </div></div>""")
        with st.expander("領頭股燈號說明與近 60 日走勢"):
            if ldr_status == 'red':
                ldr_desc = (f"2% 緩衝後仍過半破線（{L['h2']}/{L['n']}）——2016 年以來此狀態僅出現於 2022/1、2025/3、2026/3 "
                            "三次大型頭部前。建議執行部分減碼並準備避險，等待核心壓力訊號確認。")
            elif ldr_status == 'yellow':
                ldr_desc = ("半數以上權值股跌破 EMA60 而指數仍在高位。回測（2016–2026 滾動權值名單）：此狀態下 60 日內"
                            "SPY 跌 5%+ 機率約 51%（基準 27%），誤報率約五成——對應動作：暫停新加碼、收緊移動停損。")
            else:
                ldr_desc = "權值股中期趨勢健康，指數上漲有實質支撐。裂痕定義：無緩衝 ≤4 亮黃、2% 緩衝 ≤4 亮紅。"
            if D['spy_dist_hi'] < -3.0:
                ldr_desc += f"　⚠ SPY 已距 252 日高 {D['spy_dist_hi']}%，前哨統計以高點附近為前提，此時參考壓力訊號為主。"
            html(f'<div style="color:#94a3b8;font-size:0.92rem;line-height:1.6">{ldr_desc}</div>'
                 f'<div style="color:#64748b;font-size:0.85rem;margin-top:8px">'
                 f'站上 EMA60 檔數，近 60 日（灰＝每日 · 粗線＝10日均 · 虛線＝裂痕線）</div>')
            figL = go.Figure()
            figL.add_trace(go.Scatter(y=L['series'], mode='lines', line=dict(color='#334155', width=1, shape='hv')))
            figL.add_trace(go.Scatter(y=L['ma_series'], mode='lines', line=dict(color=dir_col, width=2.2)))
            figL.add_hline(y=4, line=dict(color='#7f1d1d', width=1, dash='dot'))
            figL.update_layout(
                height=120, margin=dict(l=0, r=0, t=2, b=0),
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(visible=False), yaxis=dict(visible=False, range=[-0.3, L['n'] + 0.3]),
                showlegend=False)
            st.plotly_chart(figL, use_container_width=True, config={'displayModeBar': False}, key="chart_leaders")
            st.caption("領頭股＝S&P 500 市值前 8 大（每日自動更新），不計入壓力燈號，但決定能否開新倉。")
    else:
        html(f"""<div class="dz-panel"><div class="dz-body"><div class="dz-h2">領先股票健康度</div>
             <div class="dz-sub">領頭股資料載入失敗（{ldr_err}），不影響其他指標。</div></div></div>""")

# ── 勝率表現 ＋ 期望值表現 ───────────────────────────────────────
_dev_now, _vix_now = D['spy_vs_60ma'], D['vix']
_above260 = D['spy_vs_260ma'] > 0
_wr_row, _wr_row_20 = lookup_winrate(_dev_now, _vix_now), lookup_winrate_20d(_dev_now, _vix_now)
_dev_bkt, _vix_bkt = _dev_bucket(_dev_now), _vix_bucket(_vix_now)

def _wr_color(wr):
    if wr >= 70: return C['green']
    if wr >= 60: return '#fb923c'
    return C['red']

def _wr_kpi(label, row):
    if not _above260 or not row:
        return (f'<div class="dz-kpi"><div class="dz-kpi-l">{label}</div>'
                f'<div class="dz-kpi-v" style="color:#475569">—</div>'
                f'<div class="dz-kpi-s">{"年線以下不適用" if not _above260 else "查無資料"}</div></div>')
    wc = _wr_color(row['wr'])
    return (f'<div class="dz-kpi"><div class="dz-kpi-l">{label}</div>'
            f'<div class="dz-kpi-v" style="color:{wc}">{row["wr"]:.1f}%</div>'
            f'<div class="dz-bar"><i style="width:{row["wr"]:.0f}%;background:{wc}"></i></div>'
            f'<div class="dz-scale"><span>0%</span><span>100%</span></div></div>')

def _ev_kpi(label, row):
    if not _above260 or not row:
        return (f'<div class="dz-kpi"><div class="dz-kpi-l">{label}</div>'
                f'<div class="dz-kpi-v" style="color:#475569">—</div>'
                f'<div class="dz-kpi-s">{"年線以下不適用" if not _above260 else "查無資料"}</div></div>')
    ev = round(row['wr'] / 100 * row['avg'], 2)
    ec = C['green'] if ev > 0 else C['red']
    return (f'<div class="dz-kpi"><div class="dz-kpi-l">{label}</div>'
            f'<div class="dz-kpi-v" style="color:{ec}">{ev:+.2f}%</div>'
            f'<div class="dz-kpi-s">平均報酬 {row["avg"]:+.2f}%</div></div>')

# 2026-12-07：勝率表現／期望值表現先隱藏（資料與計算保留），要恢復顯示改成 True 即可
SHOW_WINRATE = False
if SHOW_WINRATE:
    html(f"""
    <div class="dz-g2">
      <div class="dz-panel"><div class="dz-body">
        <div class="dz-h2">🎯 勝率表現</div>
        <div class="dz-pair">{_wr_kpi("1個月勝率", _wr_row_20)}{_wr_kpi("3個月勝率", _wr_row)}</div>
      </div></div>
      <div class="dz-panel"><div class="dz-body">
        <div class="dz-h2">📈 期望值表現</div>
        <div class="dz-pair">{_ev_kpi("1個月期望值", _wr_row_20)}{_ev_kpi("3個月期望值", _wr_row)}</div>
      </div></div>
    </div>""")

    with st.expander("勝率與期望值的計算依據"):
        if _above260:
            _all20 = [r['wr'] for r in _WR_TABLE_20D]
            _all60 = [r['wr'] for r in _WR_TABLE]
            def _pct(wr, allw):
                return round(sum(1 for w in allw if w <= wr) / len(allw) * 100)
            _lines = []
            for lbl, row, allw in [("1個月", _wr_row_20, _all20), ("3個月", _wr_row, _all60)]:
                if row:
                    _lines.append(f"<li><b>{lbl}</b>：勝率 {row['wr']:.1f}%（全表 P{_pct(row['wr'], allw)} 百分位）、"
                                  f"平均報酬 {row['avg']:+.2f}%、樣本 n={row['n']}</li>")
                else:
                    _lines.append(f"<li><b>{lbl}</b>：此組合查無資料</li>")
            html(f'<div style="color:#94a3b8;font-size:0.95rem">目前條件：SPY 季線乖離 {fmt(_dev_now)}（桶 {_dev_bkt}）'
                 f' × VIX {_vix_now}（桶 {_vix_bkt}），SPY 位於 EMA260 之上。<ul>{"".join(_lines)}</ul></div>')
        else:
            html(f'<div style="color:#94a3b8;font-size:0.95rem">SPY 位於 EMA260 下方 {fmt(D["spy_vs_260ma"])}，'
                 f'回測條件不成立，勝率與期望值不適用。</div>')
        st.caption("期望值 = 勝率 × 平均報酬。資料期間 2000–2026、SPY 位於年線（EMA260）之上，含存活者偏差。")

# ── 廣度分歧觀察（2026-11-04 新增：純觀察，不改變任何進場規則）──
#   問題意識：燈號只看八大權值股。若 AI 泡沫破裂、八大持續崩而市場其餘部分仍健康，
#   燈號會長期關門而錯過輪動。歷史檢查（2000-03~2003-03 網路泡沫，以當時八大重建燈號）：
#     開門比例 40%、最長連續關門 102 個交易日（約 5 個月，不是三年）；
#     同期建商股（TOL/LEN/DHI/PHM/NVR/KBH）修復觸發 33 次，只有 8 次（24%）被擋，
#     且被擋的 8 次有 6 次事後是虧損；NVR +13.4R、LEN +7.8R 等大贏家全在開門日觸發。
#   回測也顯示把等權指數加進閘門（OR／AND／取代）年化 6.4~7.9%，全在雜訊內。
#   結論：不改規則，只在這裡顯示指標，真的出現結構性分歧時由人判斷。
try:
    _rsp = D.get('rsp_spy_60d')
    _hist = (L or {}).get('hist') or []
    # 連續關門天數（從最後一天往回數）
    _streak = 0
    for h in reversed(_hist):
        if h['open']:
            break
        _streak += 1
    _closed_60 = sum(1 for h in _hist[-60:] if not h['open'])
    _n60 = max(len(_hist[-60:]), 1)
    # 分歧：燈號關門，但等權相對大盤 60 日沒有走弱
    _diverge = (_streak > 0) and (_rsp is not None) and (_rsp > -3)
    _alert = _diverge and _streak >= 20
    with st.expander(("⚠️ " if _alert else "") + "廣度分歧觀察（純觀察 · 不影響進場規則）", expanded=_alert):
        b1, b2, b3 = st.columns(3)
        b1.metric("連續關門天數", f"{_streak} 日",
                  "2000–2003 網路泡沫最長 102 日" if _streak < 102 else "已超過 2000–2003 的紀錄",
                  delta_color="off")
        b2.metric("近 60 日關門比例", f"{_closed_60 / _n60 * 100:.0f}%",
                  "2000–2003 泡沫期為 60%", delta_color="off")
        b3.metric("等權 RSP/SPY 60 日", f"{_rsp:+.1f}%" if _rsp is not None else "—",
                  "> −3% 代表廣度仍健康", delta_color="off")
        if _alert:
            _msg = (f"⚠️ <b>疑似結構性分歧</b>：燈號已連續關門 {_streak} 日，但等權指數相對大盤 60 日為 "
                    f"{_rsp:+.1f}%，廣度並未同步走弱。這是 2000–2003 式的輪動形狀——八大崩、其餘類股照漲。"
                    f"規則不會自動放行；請自行以質化判斷是否有系統外的例外處理，並記錄在兩套帳裡。")
            _bg, _bd, _fg = "#1c1500", "#d97706", "#fde68a"
        elif _diverge:
            _msg = (f"燈號關門 {_streak} 日，等權相對大盤 {_rsp:+.1f}%（未走弱）。短期分歧很常見"
                    f"（2015 年以來佔所有關門日 36%），回測顯示這類日子之後市場表現略優於平均，"
                    f"但不足以改規則。連續關門達 20 日以上才值得特別留意。")
            _bg, _bd, _fg = "#0b141e", "#1f2c3b", "#94a3b8"
        else:
            _msg = "目前沒有廣度分歧：燈號與等權指數方向一致。此區塊只在「燈號關門但等權仍健康」時才有意義。"
            _bg, _bd, _fg = "#0b141e", "#1f2c3b", "#64748b"
        html(f"<div style='background:{_bg};border:1px solid {_bd};border-radius:10px;"
             f"padding:10px 16px;color:{_fg};font-size:0.92rem;line-height:1.7'>{_msg}</div>")
except Exception as _e:
    st.caption(f"廣度分歧觀察載入失敗（{_e}），不影響其他指標。")

# ── Footer ────────────────────────────────────────────────────────
html(f"<div style='text-align:center;color:#475569;font-size:0.9rem;margin-top:8px'>"
     f"數據來源：Yahoo Finance（yfinance）&nbsp;｜&nbsp;數據每小時自動更新&nbsp;｜&nbsp;截至 {D['as_of']}</div>")
