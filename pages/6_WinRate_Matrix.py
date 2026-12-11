import streamlit as st
st.set_page_config(layout="wide")  # 直接打開本頁網址時也維持寬版
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from quote_fix import fill_latest_close
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

# ═══════════════════════════════════════════════════════════════════
# 🎯 多指數勝率矩陣（2026-12-11 依 UI/UX 規格改版，移出封存）
#   首屏「現在的位置」：自動對到年線之上／之下，直接給目前格子的勝率與下跌深度（MAE）。
#   一張全寬 Plotly 熱圖取代 16 張 iframe 表；指數／期間／數字／年線改成分段切換。
#   色階用色盲友善的發散色：低＝暖赭、中＝砂色、高＝藍綠（深色主題版）。
#   回測矩陣每週快取、即時行情每小時快取；首屏只算目前選的那一個指數。
# ═══════════════════════════════════════════════════════════════════
TPE = ZoneInfo("Asia/Taipei")

st.markdown("""
<style>
  html { font-size: 20px; }
  body, .stApp, [data-testid="stAppViewContainer"] { font-size: 1rem; line-height: 1.65; }
  [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size: 1rem; line-height: 1.7; }
  [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label { font-size: 0.95rem !important; }
  [data-testid="stCaptionContainer"] p { font-size: 0.92rem !important; }
  [data-testid="stExpander"] summary p, details summary { font-size: 1.05rem; }
  [data-testid="stSidebar"] * { font-size: 1rem; }
  [data-testid="stSegmentedControl"] button p, [data-testid="stBaseButton-segmented_control"] p,
  [data-testid="stBaseButton-segmented_controlActive"] p { font-size: 1rem !important; }
  .stButton button p, [data-testid="stCheckbox"] label p, [data-testid="stToggle"] label p { font-size: 1rem !important; }
  .block-container { padding-top: 3.4rem; padding-bottom: 1rem; }

  .wr-h1   { font-size:1.75rem; font-weight:800; color:#f1f5f9; line-height:1.25; }
  .wr-sub  { color:#94a3b8; font-size:0.98rem; }
  .wr-panel{ background:#0e1824; border:1px solid #1e2b3a; border-radius:14px; padding:16px 20px; margin-bottom:4px; }
  .wr-h2   { font-size:1.18rem; font-weight:700; color:#e2e8f0; display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
  .wr-auto { font-size:0.8rem; font-weight:700; color:#0e1824; background:#5eead4; border-radius:6px; padding:1px 8px; }
  .wr-man  { font-size:0.8rem; font-weight:700; color:#0e1824; background:#fbbf24; border-radius:6px; padding:1px 8px; }
  .wr-chips{ display:flex; flex-wrap:wrap; gap:8px; margin:12px 0 14px; }
  .wr-chip { background:#0b141e; border:1px solid #1f2c3b; border-radius:10px; padding:6px 12px; font-size:0.92rem; color:#94a3b8; }
  .wr-chip b { color:#e2e8f0; font-weight:700; }
  .wr-kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }
  .wr-kpi  { background:#0b141e; border:1px solid #1f2c3b; border-radius:12px; padding:12px 16px; }
  .wr-kpi-l{ color:#cbd5e1; font-size:0.95rem; }
  .wr-kpi-v{ font-size:2rem; font-weight:800; line-height:1.3; }
  .wr-kpi-s{ color:#94a3b8; font-size:0.88rem; }
  .wr-read { margin-top:14px; color:#cbd5e1; font-size:0.98rem; line-height:1.75; border-left:3px solid #2dd4bf; padding-left:12px; }
  .wr-slice{ margin-top:10px; color:#94a3b8; font-size:0.92rem; }
  .wr-strip{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:10px; }
  .wr-cell { background:#0b141e; border:1px solid #1f2c3b; border-radius:12px; padding:10px 14px; }
  .wr-cell.on { border-color:#f59e0b; }
  .wr-cell-t { color:#e2e8f0; font-weight:700; font-size:0.98rem; }
  .wr-cell-s { color:#94a3b8; font-size:0.86rem; }
  .wr-swipe { display:none; color:#94a3b8; font-size:0.85rem; text-align:right; }
  .wr-legend{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; color:#94a3b8; font-size:0.88rem; margin:2px 0 6px; }
  .wr-grad { width:220px; height:12px; border-radius:6px; }
  .wr-box  { display:inline-block; width:14px; height:14px; border:2px solid #f59e0b; border-radius:3px; vertical-align:-2px; }
  .wr-na   { display:inline-block; width:14px; height:14px; background:#1c2533; border-radius:3px; vertical-align:-2px; }
  /* 分段切換按鈕在窄螢幕自動換行，不被裁掉 */
  [data-testid="stButtonGroup"], [data-testid="stButtonGroup"] > div { flex-wrap: wrap; max-width: 100%; }
  /* 手機：熱圖保持可讀寬度，左右滑動；不另外套固定高度的框 */
  /* 桌機用全寬熱圖；手機改用固定 900px 寬的同一張圖，外層左右滑動 */
  .st-key-wr_heat_m { display:none; }
  @media (max-width: 760px) {
    .st-key-wr_heat { display:none; }
    .st-key-wr_heat_m { display:block; overflow-x:auto; }
    .st-key-wr_heat_m [data-testid="stFullScreenFrame"], .st-key-wr_heat_m [data-testid="stPlotlyChart"] { width:900px !important; min-width:900px; }
    .wr-swipe { display:block; }
  }
</style>
""", unsafe_allow_html=True)


def html(s):
    s = re.sub(r'>\s+<', '><', s.strip())
    s = re.sub(r'\s*\n\s*', ' ', s).replace('$', '&#36;')
    st.markdown(s, unsafe_allow_html=True)


# ── 桶界（主卡、熱圖、目前格子共用同一套）────────────────────────────
VIX_BINS_ORDER = ["<11","11~13","13~15","15~17","17~20","20~23","23~25","25~28","28~30","30~35",">35"]
DEV_BINS_ORDER = ["<-10%","-10~-5%","-5~-2%","-2~0%","0~2%","2~5%","5~8%","8~10%","10~15%",">15%"]

def get_dev_bin(dev):
    if dev < -10: return "<-10%"
    if dev < -5:  return "-10~-5%"
    if dev < -2:  return "-5~-2%"
    if dev < 0:   return "-2~0%"
    if dev < 2:   return "0~2%"
    if dev < 5:   return "2~5%"
    if dev < 8:   return "5~8%"
    if dev < 10:  return "8~10%"
    if dev < 15:  return "10~15%"
    return ">15%"

def get_vix_bin(v):
    if v < 11: return "<11"
    if v < 13: return "11~13"
    if v < 15: return "13~15"
    if v < 17: return "15~17"
    if v < 20: return "17~20"
    if v < 23: return "20~23"
    if v < 25: return "23~25"
    if v < 28: return "25~28"
    if v < 30: return "28~30"
    if v < 35: return "30~35"
    return ">35"

# 趨勢摘要用的粗分組（細格太多，差距大多是雜訊；合併後才看得出規律）
VIX_GRPS = ["<15", "15~20", "20~25", "25~30", ">30"]
DEV_GRPS = ["<-10%", "-10~-5%", "-5~-2%", "-2~0%", "≥0%"]

def get_vix_grp(v):
    return "<15" if v < 15 else "15~20" if v < 20 else "20~25" if v < 25 else "25~30" if v < 30 else ">30"

def get_dev_grp(d):
    return "<-10%" if d < -10 else "-10~-5%" if d < -5 else "-5~-2%" if d < -2 else "-2~0%" if d < 0 else "≥0%"

def nice(b):   # 顯示用：~ 改全形、負號改 −
    return b.replace("~", "～").replace("-", "−")

INDEXES = {"S&P 500": "SPY", "Nasdaq 100": "QQQ", "道瓊": "DIA", "費半": "SOXX"}
NAME_OF = {v: k for k, v in INDEXES.items()}
MIN_N = 5          # n < 5 不著色、不顯示百分比
MONTH_ZH = {1:"一月",2:"二月",3:"三月",4:"四月",5:"五月",6:"六月",
            7:"七月",8:"八月",9:"九月",10:"十月",11:"十一月",12:"十二月"}


# ── 資料（回測每週、行情每小時）──────────────────────────────────────
def _week_key():
    y, w, _ = datetime.now(TPE).isocalendar()
    return f"{y}-W{w:02d}"

def _hour_key():
    return datetime.now(TPE).strftime("%Y-%m-%d-%H")

def _close(df):
    c = df["Close"]
    if isinstance(c, pd.DataFrame):
        c = c.iloc[:, 0]
    c = c.dropna()
    c.index = pd.to_datetime(c.index).tz_localize(None)
    return c

@st.cache_data(ttl=7 * 86400, show_spinner=False)
def load_vix_history(week_key: str) -> pd.Series:
    # period="9999d" 而非 "max"："max" 會轉成固定時間戳，Yahoo CDN 會快取舊資料
    return _close(yf.download("^VIX", period="9999d", interval="1d", auto_adjust=False, progress=False))

@st.cache_data(ttl=7 * 86400, show_spinner="計算歷史回測矩陣中…")
def load_matrix(ticker: str, week_key: str) -> dict:
    """單一指數的回測：四種情境（1m／3m × 年線上／下）的格子＋月份切面。"""
    price = _close(yf.download(ticker, period="9999d", interval="1d", auto_adjust=True, progress=False))
    vix = load_vix_history(week_key)
    shared = price.index.intersection(vix.index)
    price, v = price.reindex(shared), vix.reindex(shared)

    ema60  = price.ewm(span=60,  adjust=False).mean()
    ema260 = price.ewm(span=260, adjust=False).mean()
    dev = (price - ema60) / ema60 * 100
    fwd = {"1m": price.shift(-21) / price - 1, "3m": price.shift(-63) / price - 1}
    # Forward MAE：進場後 N 天內（t+1 ~ t+N）最低收盤價相對進場價的跌幅；未跌破進場價為 0
    mae = {"1m": np.minimum(price.rolling(21).min().shift(-21) / price - 1, 0),
           "3m": np.minimum(price.rolling(63).min().shift(-63) / price - 1, 0)}
    df = pd.DataFrame({"vix": v, "dev": dev, "above": price > ema260,
                       "fwd1m": fwd["1m"], "fwd3m": fwd["3m"],
                       "mae1m": mae["1m"], "mae3m": mae["3m"], "month": price.index.month})

    cells = {}
    for regime in ("上", "下"):
        for h in ("1m", "3m"):
            sub = df[(df["above"] == (regime == "上"))].dropna(subset=["vix", "dev", f"fwd{h}", f"mae{h}"])
            out = {}
            for (db, vb), cell in sub.groupby([sub["dev"].map(get_dev_bin), sub["vix"].map(get_vix_bin)]):
                rets = cell[f"fwd{h}"]
                n = len(rets)
                wins, loses = rets[rets > 0], rets[rets <= 0]
                maes = cell[f"mae{h}"] * 100
                out[(db, vb)] = {
                    "n": n,
                    "wr": float((rets > 0).mean() * 100),
                    "avg": float(rets.mean() * 100),
                    "avg_win": float(wins.mean() * 100) if len(wins) else 0.0,
                    "avg_loss": float(loses.mean() * 100) if len(loses) else 0.0,
                    "p": float(stats.binomtest(int((rets > 0).sum()), n, p=0.5).pvalue) if n >= MIN_N else 1.0,
                    "mae_med": float(maes.median()), "mae_avg": float(maes.mean()),
                    "mae_p95": float(maes.quantile(0.05)),
                    "p5": float((maes <= -5).mean() * 100), "p10": float((maes <= -10).mean() * 100),
                }
            cells[(regime, h)] = out

    # 月份切面：1 個月勝率，分年線上／下，跨全部乖離 × VIX（與條件格子是不同的統計）
    months = {}
    for regime in ("上", "下"):
        sub = df[df["above"] == (regime == "上")].dropna(subset=["fwd1m"])
        overall = float((sub["fwd1m"] > 0).mean() * 100) if len(sub) else None
        by_m = {}
        for m in range(1, 13):
            r = sub[sub["month"] == m]["fwd1m"]
            if len(r) >= 20:
                by_m[m] = {"wr": float((r > 0).mean() * 100), "n": int(len(r))}
        months[regime] = {"overall": overall, "by_month": by_m}

    # 趨勢摘要：粗分組（不分年線上下），並把歷史切成前後兩半檢查結論是否一致
    valid = df.dropna(subset=["vix", "dev"])
    mid = valid.index[len(valid) // 2]
    trend = {}
    for h in ("1m", "3m"):
        sub = valid.dropna(subset=[f"fwd{h}"])
        r = sub[f"fwd{h}"]
        early, late = sub.index < mid, sub.index >= mid
        base = {"wr": float((r > 0).mean() * 100), "avg": float(r.mean() * 100), "n": int(len(r)),
                "wr_a": float((r[early] > 0).mean() * 100), "wr_b": float((r[late] > 0).mean() * 100)}
        groups = {}
        for dim, col, fn, order in (("vix", "vix", get_vix_grp, VIX_GRPS), ("dev", "dev", get_dev_grp, DEV_GRPS)):
            g = sub[col].map(fn)
            out = {}
            for name in order:
                m = g == name
                rr, ra, rb = r[m], r[m & early], r[m & late]
                if len(rr) < 20:
                    continue
                out[name] = {"n": int(len(rr)), "wr": float((rr > 0).mean() * 100), "avg": float(rr.mean() * 100),
                             "wr_a": float((ra > 0).mean() * 100) if len(ra) >= 20 else None,
                             "wr_b": float((rb > 0).mean() * 100) if len(rb) >= 20 else None}
            groups[dim] = out
        trend[h] = {"base": base, **groups}

    return {"cells": cells, "months": months, "trend": trend, "mid": str(mid.date()),
            "start": str(valid.index[0].date()), "end": str(valid.index[-1].date())}

@st.cache_data(ttl=3600, show_spinner="載入即時行情中…")
def load_quotes(hour_key: str) -> dict:
    raw = yf.download(list(INDEXES.values()), period="400d", interval="1d", auto_adjust=True, progress=False)
    close = raw["Close"].copy()
    close.columns = [c[-1] if isinstance(c, tuple) else str(c) for c in close.columns]
    close.index = pd.to_datetime(close.index).tz_localize(None)
    vix = _close(yf.download("^VIX", period="10d", interval="1d", auto_adjust=False, progress=False)).to_frame("^VIX")
    vix.index = pd.to_datetime(vix.index).tz_localize(None)
    # Yahoo 日線收盤後常先出現「有量沒價」的空殼列 → 用盤中最後成交補上，否則會落後一天
    close, filled = fill_latest_close(close)
    vix, vfilled = fill_latest_close(vix)
    vix_v = float(vix["^VIX"].dropna().iloc[-1])
    out = {"vix": vix_v, "vix_bin": get_vix_bin(vix_v), "filled": filled + vfilled,
           "fetched_at": datetime.now(TPE).strftime("%Y-%m-%d %H:%M")}
    for t in INDEXES.values():
        try:
            p = close[t].dropna()
            e60, e260 = p.ewm(span=60, adjust=False).mean(), p.ewm(span=260, adjust=False).mean()
            px, m60, m260 = float(p.iloc[-1]), float(e60.iloc[-1]), float(e260.iloc[-1])
            dev = (px - m60) / m60 * 100
            out[t] = {"price": px, "ema60": m60, "ema260": m260, "dev": dev, "dev_bin": get_dev_bin(dev),
                      "above": px > m260, "vs260": (px / m260 - 1) * 100, "as_of": str(p.index[-1].date())}
        except Exception:
            out[t] = None
    return out


# ── 頁首 ─────────────────────────────────────────────────────────────
h1, h2 = st.columns([6, 1], vertical_alignment="center")
with h1:
    html("""<div class="wr-h1">🎯 多指數勝率 × 下跌深度矩陣</div>
            <div class="wr-sub">同樣的「EMA60 乖離率 × VIX」條件，過去之後 1 個月／3 個月的勝率與下跌深度（MAE）</div>""")
with h2:
    if st.button("🔄 更新數據", use_container_width=True):
        load_quotes.clear()          # 只刷新即時行情；回測矩陣每週自動更新
        st.toast("即時行情已更新")

try:
    Q = load_quotes(_hour_key())
except Exception as e:
    st.error(f"即時行情載入失敗：{e}")
    st.stop()

# ── 控制列（分段切換，取代巢狀分頁）──────────────────────────────────
def seg(label, options, default, key):
    v = st.segmented_control(label, options, default=default, key=key)
    return v if v is not None else default      # 點掉選取時回到預設

c1, c2, c3, c4 = st.columns([3, 1.5, 2.1, 2.4], vertical_alignment="bottom")
with c1:
    idx_name = seg("指數", list(INDEXES), "S&P 500", "wr_idx")
with c2:
    horizon = seg("期間", ["1 個月", "3 個月"], "3 個月", "wr_h")
with c3:
    metric = seg("數字", ["勝率", "下跌深度 MAE"], "勝率", "wr_metric")
ticker = INDEXES[idx_name]
live = Q.get(ticker)
if live is None:
    st.error(f"無法載入 {ticker} 行情")
    st.stop()
cur_regime = "上" if live["above"] else "下"
with c4:
    auto = st.toggle("年線狀態自動跟隨現況", value=True, key="wr_auto")
    if auto:
        regime = cur_regime
    else:
        regime = "上" if seg("年線", ["年線之上", "年線之下"],
                            "年線之下" if cur_regime == "上" else "年線之上", "wr_reg") == "年線之上" else "下"
H = "1m" if horizon == "1 個月" else "3m"
REG_TXT = {"上": "年線之上", "下": "年線之下"}

M = load_matrix(ticker, _week_key())
st.session_state.setdefault("wr_loaded", set()).add(ticker)
dev_bin, vix_bin = live["dev_bin"], Q["vix_bin"]


def cell(reg, h):
    c = M["cells"][(reg, h)].get((dev_bin, vix_bin))
    return c if c and c["n"] >= MIN_N else None

def conf(wr):
    return "低於五成" if wr < 50 else ("五到七成" if wr < 70 else "高於七成")

def wr_col(wr):
    return "#e0895a" if wr < 50 else ("#e8d5b0" if wr < 70 else "#5eead4")

# ── 主卡：現在的位置 ───────────────────────────────────────────────
c1m, c3m = cell(regime, "1m"), cell(regime, "3m")
badge = '<span class="wr-auto">自動</span>' if auto else '<span class="wr-man">手動</span>'
other = "" if regime == cur_regime else (f'<span class="wr-kpi-s">（目前實際為{REG_TXT[cur_regime]}，'
                                         f'這裡看的是另一側的歷史統計）</span>')

def kpi_wr(lbl, c):
    if not c:
        return (f'<div class="wr-kpi"><div class="wr-kpi-l">{lbl}</div>'
                f'<div class="wr-kpi-v" style="color:#64748b">—</div><div class="wr-kpi-s">樣本不足（n&lt;{MIN_N}）</div></div>')
    return (f'<div class="wr-kpi"><div class="wr-kpi-l">{lbl}</div>'
            f'<div class="wr-kpi-v" style="color:{wr_col(c["wr"])}">{c["wr"]:.0f}%</div>'
            f'<div class="wr-kpi-s">{conf(c["wr"])} · n={c["n"]}</div></div>')

def kpi_mae(lbl, c):
    if not c:
        return (f'<div class="wr-kpi"><div class="wr-kpi-l">{lbl}</div>'
                f'<div class="wr-kpi-v" style="color:#64748b">—</div><div class="wr-kpi-s">樣本不足（n&lt;{MIN_N}）</div></div>')
    return (f'<div class="wr-kpi"><div class="wr-kpi-l">{lbl}</div>'
            f'<div class="wr-kpi-v" style="color:#e0895a">{c["mae_med"]:.1f}%</div>'
            f'<div class="wr-kpi-s">平均 {c["mae_avg"]:.1f}%，最差 5% {c["mae_p95"]:.1f}% · n={c["n"]}</div></div>')

if c3m:
    _where = "在現在這個位置" if regime == cur_regime else f"在這個位置（{REG_TXT[regime]}）"
    read = (f"依據歷史紀錄，{_where}進場，之後 3 個月獲利的比例是 {c3m['wr']:.0f}%"
            + (f"、1 個月是 {c1m['wr']:.0f}%" if c1m else "")
            + f"；3 個月內最大回檔的中位數 {c3m['mae_med']:.1f}%，"
              f"有 {c3m['p5']:.0f}% 的時候回檔超過 5%、{c3m['p10']:.0f}% 超過 10%。"
              f"（條件：{REG_TXT[regime]}、乖離 {nice(dev_bin)}、VIX {nice(vix_bin)}，共 {c3m['n']} 個交易日）"
              "這是歷史條件分布，不代表這次會如何。")
else:
    read = (f"過去處於相同條件（{REG_TXT[regime]}、乖離 {nice(dev_bin)}、VIX {nice(vix_bin)}）的樣本不足 {MIN_N} 筆，"
            "統計沒有意義，請改看相鄰格子。")

_mo = datetime.now(TPE).month
_ms = M["months"][regime]
_mi = _ms["by_month"].get(_mo)
slice_txt = ""
if _mi and _ms["overall"] is not None:
    d = _mi["wr"] - _ms["overall"]
    slice_txt = (f'📅 月份切面（另一種統計，不分乖離與 VIX）：{REG_TXT[regime]}時，'
                 f'{MONTH_ZH[_mo]}進場的 1 個月歷史勝率 <b style="color:#e2e8f0">{_mi["wr"]:.1f}%</b>，'
                 f'較全年平均 {_ms["overall"]:.1f}% {"高" if d >= 0 else "低"} {abs(d):.1f} 個百分點（n={_mi["n"]}）。')

html(f"""
<div class="wr-panel">
  <div class="wr-h2">現在的位置：{idx_name}（{ticker}） · {REG_TXT[regime]} {badge} {other}</div>
  <div class="wr-chips">
    <span class="wr-chip" {'title="Yahoo 日線尚未入帳，以盤中最後成交價補上"' if ticker in Q.get('filled', []) else ''}>最新收盤 <b>${live['price']:,.2f}</b>（{live['as_of']}{'＊' if ticker in Q.get('filled', []) else ''}）</span>
    <span class="wr-chip">EMA60 <b>${live['ema60']:,.2f}</b></span>
    <span class="wr-chip">乖離率 <b>{live['dev']:+.2f}%</b> · 桶 <b>{nice(dev_bin)}</b></span>
    <span class="wr-chip">VIX <b>{Q['vix']:.2f}</b> · 桶 <b>{nice(vix_bin)}</b></span>
    <span class="wr-chip">EMA260 <b>${live['ema260']:,.2f}</b> · <b style="color:{'#5eead4' if live['above'] else '#e0895a'}">
      {REG_TXT[cur_regime]}（{live['vs260']:+.2f}%）</b></span>
  </div>
  <div class="wr-kpis">
    {kpi_wr("未來 1 個月勝率", c1m)}{kpi_wr("未來 3 個月勝率", c3m)}
    {kpi_mae("未來 1 個月下跌深度（中位數）", c1m)}{kpi_mae("未來 3 個月下跌深度（中位數）", c3m)}
  </div>
  <div class="wr-read"><b>怎麼讀：</b>{read}</div>
  {f'<div class="wr-slice">{slice_txt}</div>' if slice_txt else ''}
</div>""")

# ── 趨勢摘要：VIX 越高／離季線越遠，勝率是否越高？ ─────────────────────
T = M["trend"][H]
TB = T["base"]

def steady(g):
    """前後兩半都高於（低於）各自的全體勝率才算穩定。"""
    a, b = g.get("wr_a"), g.get("wr_b")
    if a is None or b is None:
        return "樣本少", "#64748b"
    if a > TB["wr_a"] + 2 and b > TB["wr_b"] + 2:
        return "穩定偏高", "#5eead4"
    if a < TB["wr_a"] - 2 and b < TB["wr_b"] - 2:
        return "穩定偏低", "#e0895a"
    return "不穩定", "#94a3b8"

def trend_fig(groups, order, cur, ytitle):
    names = [g for g in order if g in groups]
    gs = [groups[g] for g in names]
    lab = [nice(g) for g in names]
    tags = [steady(g) for g in gs]
    fig = go.Figure(go.Bar(
        y=lab, x=[g["wr"] for g in gs], orientation="h",
        marker=dict(color=[g["wr"] for g in gs], colorscale=[[0, "#C4653A"], [0.5, "#E8D5B0"], [1, "#1E6F66"]],
                    cmin=30, cmax=90,
                    line=dict(color=["#f59e0b" if n == cur else "rgba(0,0,0,0)" for n in names], width=4)),
        text=[f"<b>{g['wr']:.0f}%</b>  <span style='color:{c}'>{t}</span>" for g, (t, c) in zip(gs, tags)],
        textposition="outside", textfont=dict(size=14, color="#e2e8f0"), cliponaxis=False,
        customdata=[[g["n"], g["avg"], "—" if g["wr_a"] is None else f"{g['wr_a']:.0f}%",
                     "—" if g["wr_b"] is None else f"{g['wr_b']:.0f}%"] for g in gs],
        hovertemplate=(f"{ytitle} %{{y}}<br>{horizon}勝率 %{{x:.1f}}%　平均報酬 %{{customdata[1]:+.2f}}%<br>"
                       f"前半段 %{{customdata[2]}}／後半段 %{{customdata[3]}}<br>n=%{{customdata[0]}}<extra></extra>")))
    fig.add_vline(x=TB["wr"], line=dict(color="#94a3b8", dash="dash", width=2), layer="below")
    fig.add_annotation(x=TB["wr"], y=1.0, yref="paper", yanchor="bottom", showarrow=False,
                       text=f"全體 {TB['wr']:.0f}%", font=dict(size=13, color="#94a3b8"))
    fig.update_xaxes(range=[30, 118], tickvals=[40, 60, 80, 100], ticksuffix="%", tickfont=dict(size=12, color="#94a3b8"),
                     gridcolor="#1e2b3a", zeroline=False, fixedrange=True)
    fig.update_yaxes(title=dict(text=ytitle, font=dict(size=14, color="#cbd5e1")),
                     tickfont=dict(size=14, color="#cbd5e1"), autorange="reversed", fixedrange=True)
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), bargap=0.35,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(bgcolor="#0b141e", bordercolor="#334155", font=dict(size=13, color="#e2e8f0")))
    return fig

cur_vg, cur_dg = get_vix_grp(Q["vix"]), get_dev_grp(live["dev"])
gv, gd = T["vix"].get(cur_vg), T["dev"].get(cur_dg)

def _one(label, cur, g):
    if not g:
        return f"{label} {nice(cur)}：樣本不足"
    t, c = steady(g)
    diff = g["wr"] - TB["wr"]
    return (f'{label} <b>{nice(cur)}</b> 這組的 {horizon}勝率 <b style="color:{wr_col(g["wr"])}">{g["wr"]:.0f}%</b>'
            + (f'（與全體差不多，' if abs(diff) < 2 else f'（比全體{"高" if diff > 0 else "低"} {abs(diff):.0f} 點，')
            + f'<span style="color:{c}">{t}</span>）')

html(f"""
<div class="wr-panel" style="padding-bottom:6px">
  <div class="wr-h2">趨勢摘要：VIX 越高、離季線越遠，{horizon}後賺錢的機率越高嗎？</div>
  <div class="wr-sub" style="margin-top:6px">把小格子合併成 5 組來看規律（{idx_name}，不分年線上下，全部 {TB['n']:,} 個交易日）。
    虛線是全體勝率 {TB['wr']:.0f}%；橙框是現在所在的組。</div>
  <div class="wr-read">現在：{_one("VIX", cur_vg, gv)}；{_one("乖離", cur_dg, gd)}。</div>
  <div class="wr-legend" style="margin-top:8px">
    <span><b style="color:#5eead4">穩定偏高</b>／<b style="color:#e0895a">穩定偏低</b>：把歷史從 {M['mid']} 切成前後兩半，
      兩半都比各自的全體勝率高（低）2 點以上</span>
    <span><b style="color:#94a3b8">不穩定</b>：兩半結論不一致，可能只是某段行情造成的</span>
  </div>
</div>""")
t1, t2 = st.columns(2)
with t1:
    st.plotly_chart(trend_fig(T["vix"], VIX_GRPS, cur_vg, "VIX"), use_container_width=True,
                    config={"displayModeBar": False}, key="wr_tr_vix")
with t2:
    st.plotly_chart(trend_fig(T["dev"], DEV_GRPS, cur_dg, "EMA60 乖離"), use_container_width=True,
                    config={"displayModeBar": False}, key="wr_tr_dev")
st.caption("勝率高不等於風險低：恐慌時進場的平均報酬較高，但期間內的回檔也更深（游標停在長條上看平均報酬與前後半勝率）。"
           "下方細格熱圖每格樣本少、相鄰交易日高度重疊，格子間的差距大多是雜訊，請以這裡的粗分組為主。")

# ── 熱圖（一張全寬網格）──────────────────────────────────────────────
data = M["cells"][(regime, H)]
devs = [d for d in DEV_BINS_ORDER if any(k[0] == d for k in data)]
vixs = [v for v in VIX_BINS_ORDER if any(k[1] == v for k in data)]
is_wr = metric == "勝率"
z, txt, tip = [], [], []
for vb in vixs:
    zr, tr, hr = [], [], []
    for db in devs:
        c = data.get((db, vb))
        here = (db == dev_bin and vb == vix_bin)
        if not c or c["n"] < MIN_N:
            zr.append(None)
            tr.append("—")
            hr.append(f"VIX {nice(vb)} × 乖離 {nice(db)}<br>樣本不足（n={c['n'] if c else 0}），不顯示")
            continue
        zr.append(c["wr"] if is_wr else c["mae_med"])
        tr.append(f"<b>{c['wr']:.0f}%</b><br><span style='font-size:11px'>n={c['n']}</span>" if is_wr
                  else f"<b>{c['mae_med']:.1f}%</b><br><span style='font-size:11px'>n={c['n']}</span>")
        hr.append(
            ("<b>◎ 目前所在格</b><br>" if here else "")
            + f"VIX {nice(vb)} × 乖離 {nice(db)}（{REG_TXT[regime]}，{horizon}）<br>"
            + f"勝率 {c['wr']:.1f}%　平均報酬 {c['avg']:+.2f}%<br>"
            + f"獲利時平均 {c['avg_win']:+.2f}%　虧損時平均 {c['avg_loss']:+.2f}%<br>"
            + f"二項檢定 p={c['p']:.3f}{'（顯著）' if c['p'] < 0.05 else ''}<br>"
            + f"下跌深度：中位 {c['mae_med']:.1f}%　平均 {c['mae_avg']:.1f}%　最差 5% {c['mae_p95']:.1f}%<br>"
            + f"回檔 &gt;5% 佔 {c['p5']:.0f}%　&gt;10% 佔 {c['p10']:.0f}%<br>n={c['n']}（真實回測）")
    z.append(zr); txt.append(tr); tip.append(hr)

if is_wr:
    scale = [[0.0, "#C4653A"], [0.5, "#E8D5B0"], [1.0, "#1E6F66"]]
    zmin, zmax, ctitle = 30, 90, "勝率"
else:   # 下跌深度：越負越暖赭
    scale = [[0.0, "#C4653A"], [0.5, "#E8D5B0"], [1.0, "#1E6F66"]]
    zmin, zmax, ctitle = -12, 0, "MAE 中位"

fig = go.Figure()
# 底層：每格先鋪灰色，樣本不足的格子就是灰底
fig.add_trace(go.Heatmap(z=[[0] * len(devs) for _ in vixs], x=devs, y=vixs, showscale=False,
                         colorscale=[[0, "#1c2533"], [1, "#1c2533"]], xgap=3, ygap=3, hoverinfo="skip"))
fig.add_trace(go.Heatmap(
    z=z, x=devs, y=vixs, text=txt, texttemplate="%{text}", textfont=dict(size=14),
    customdata=tip, hovertemplate="%{customdata}<extra></extra>",
    colorscale=scale, zmin=zmin, zmax=zmax, xgap=3, ygap=3, showscale=False))
# 目前列／欄淡底＋目前格橙框（準星）
if dev_bin in devs and vix_bin in vixs:
    xi, yi = devs.index(dev_bin), vixs.index(vix_bin)
    band = dict(type="rect", line=dict(width=0), fillcolor="rgba(245,158,11,0.10)", layer="above")
    fig.add_shape(**band, x0=-0.5, x1=len(devs) - 0.5, y0=yi - 0.5, y1=yi + 0.5)
    fig.add_shape(**band, x0=xi - 0.5, x1=xi + 0.5, y0=-0.5, y1=len(vixs) - 0.5)
    fig.add_shape(type="rect", x0=xi - 0.47, x1=xi + 0.47, y0=yi - 0.47, y1=yi + 0.47,
                  line=dict(color="#f59e0b", width=4), layer="above")
fig.update_xaxes(title=dict(text="橫軸　EMA60 乖離率", font=dict(size=14, color="#cbd5e1")), side="top",
                 tickvals=devs, ticktext=[nice(d) for d in devs], tickfont=dict(size=13, color="#cbd5e1"),
                 showgrid=False, zeroline=False, fixedrange=True)
fig.update_yaxes(title=dict(text="縱軸　VIX 恐慌指數", font=dict(size=14, color="#cbd5e1")), autorange="reversed",
                 tickvals=vixs, ticktext=[nice(v) for v in vixs], tickfont=dict(size=13, color="#cbd5e1"),
                 showgrid=False, zeroline=False, fixedrange=True)
fig.update_layout(height=110 + 58 * len(vixs), margin=dict(l=10, r=10, t=70, b=10),
                  paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                  hoverlabel=dict(bgcolor="#0b141e", bordercolor="#334155", font=dict(size=13, color="#e2e8f0")),
                  font=dict(family="sans-serif"))

_grad = "linear-gradient(90deg,#C4653A,#E8D5B0,#1E6F66)"
_lg = ("勝率 30% 以下 → 60% → 90% 以上" if is_wr else "下跌深度中位 −12% 以下 → −6% → 0%")
html(f"""
<div class="wr-panel" style="padding-bottom:6px">
  <div class="wr-h2">{idx_name} · {REG_TXT[regime]} · {horizon}{metric}</div>
  <div class="wr-legend">
    <span class="wr-grad" style="background:{_grad}"></span><span>{_lg}</span>
    <span><span class="wr-box"></span> 目前格</span>
    <span><span class="wr-na"></span> 樣本不足（n&lt;{MIN_N}）</span>
    <span>游標停在格子上看細項</span>
  </div>
  <div class="wr-swipe">← 左右滑動看完整橫軸 →</div>
</div>""")
st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key="wr_heat")
fig_m = go.Figure(fig)
fig_m.update_layout(width=900)
st.plotly_chart(fig_m, width=900, config={"displayModeBar": False}, key="wr_heat_m")

# ── 目前格子一覽（只填已載入的指數）──────────────────────────────────
_strip = []
for name, t in INDEXES.items():
    lv = Q.get(t)
    on = " on" if t == ticker else ""
    if lv is None:
        _strip.append(f'<div class="wr-cell{on}"><div class="wr-cell-t">{name}</div><div class="wr-cell-s">行情載入失敗</div></div>')
        continue
    reg = "上" if lv["above"] else "下"
    where = f'{REG_TXT[reg]} · 乖離 {nice(lv["dev_bin"])} · VIX {nice(vix_bin)}'
    if t in st.session_state["wr_loaded"]:
        mm = M if t == ticker else load_matrix(t, _week_key())   # 已在快取裡，不會重算
        cc = mm["cells"][(reg, H)].get((lv["dev_bin"], vix_bin))
        val = (f'{horizon}勝率 <b style="color:{wr_col(cc["wr"])}">{cc["wr"]:.0f}%</b>，'
               f'下跌深度中位 <b style="color:#e0895a">{cc["mae_med"]:.1f}%</b>（n={cc["n"]}）'
               if cc and cc["n"] >= MIN_N else "樣本不足")
    else:
        val = "切換到這個指數後才載入回測"
    _strip.append(f'<div class="wr-cell{on}"><div class="wr-cell-t">{name}（{t}）</div>'
                  f'<div class="wr-cell-s">{where}</div><div class="wr-cell-s" style="margin-top:4px">{val}</div></div>')
html(f"""<div class="wr-panel"><div class="wr-h2" style="margin-bottom:10px">各指數目前所在格子（年線狀態各自自動判定）</div>
         <div class="wr-strip">{''.join(_strip)}</div></div>""")

# ── 說明（預設收合）──────────────────────────────────────────────────
with st.expander("統計說明與注意事項（勝率與下跌深度僅供參考，過去統計不代表未來表現）"):
    st.markdown(
        f"""
勝率與下跌深度僅供參考，過去統計不代表未來表現；請留意樣本數、樣本重疊與存活者偏差。

① **勝率**：進場後 21 個交易日（1 個月）／63 個交易日（3 個月）收盤價高於進場價的比例。

② **下跌深度（MAE）**：進場後同一期間內，收盤價相對進場價的最大跌幅；以收盤價計算，未含盤中低點，實際可能更深。大字為中位數，游標提示另有平均、最差 5% 與回檔 >5%／>10% 的比例。

③ **樣本重疊**：相鄰交易日的未來報酬高度重疊（不是獨立事件），實際信賴區間比 n 看起來更寬。

④ **n < {MIN_N} 的格子**不著色、不顯示數字，避免把雜訊當訊號。

⑤ **存活者偏差**：各指數成分股隨時間更換。

⑥ **月份切面**與條件格子是不同的統計：只分年線上／下，不分乖離與 VIX。

⑦ **趨勢摘要的「全體勝率」**：不看任何條件，在 {idx_name}（{ticker}）歷史上任何一天收盤買進、持有{horizon}後是賺錢的比例。目前是 **{TB['wr']:.0f}%**（{TB['n']:,} 個交易日；價格含息；最近{horizon}還看不到結果，不計入）。

它是比較的基準線：美股長期向上，隨便挑一天買也有這個機率賺錢，所以判斷某個位置好不好，要看勝率有沒有**高於虛線**，而不是有沒有超過五成。這是回測期間的平均，該期間美股整體大漲，未來不一定一樣好；「賺」只看期末收盤是否高於進場價，不管中途跌多深，中途回檔請看下跌深度。

⑧ **回測區間**：{idx_name}（{ticker}）{M['start']} ～ {M['end']}；各指數起點依 ETF 上市日不同，SOXX 最晚（2001 年）。年線（EMA260）需約一年資料暖身，早期數值僅供參考。

**各指數特性**：S&P 500 年化波動約 15%，乖離 ±5% 為核心區間；Nasdaq 100 約 20%，±10% 常見；
道瓊約 13%，波動最小、超過 ±8% 的格子樣本偏少；費半約 30% 以上，乖離可達 ±15%，深度負乖離時反彈與續跌都更劇烈。
""")

st.caption(f"數據來源：Yahoo Finance（yfinance）｜ {idx_name}（{ticker}）回測 {M['start']} ～ {M['end']}，每週更新 ｜ "
           f"即時行情每小時更新，最近一次更新於 {Q['fetched_at']}（臺北時間），收盤截至 {live['as_of']}（美東）"
           + ("｜＊Yahoo 日線尚未入帳，最新收盤以盤中最後成交價補上" if Q.get("filled") else ""))
