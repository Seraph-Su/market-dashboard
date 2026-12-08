import streamlit as st
st.set_page_config(layout="wide")  # 直接打開本頁網址時也維持寬版
import datetime as dt
import html as _h
import json
import os
import re

# ═══════════════════════════════════════════════════════════════════
# 📶 52 週新高＆新低（2026-12-08 新增）
#   範圍：市值 > $10 億的全部美股、上市滿一年（252 個交易日）。
#   判定：收盤價創最近 252 個交易日新高／新低。
#   資料：GitHub Actions 每個交易日收盤後跑 sync_highs_lows.py，寫進 data/highs_lows.json；
#         本頁只讀檔，所以打開很快，但不是盤中即時（看的是最近一個收盤日）。
#   標記：🦖 怪物股＝半年漲幅 ≥150%（與怪物股選股器同一門檻）；👑 領頭股＝S&P 500 市值前 8 大。
# ═══════════════════════════════════════════════════════════════════
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "highs_lows.json")

st.markdown("""
<style>
  html { font-size: 20px; }
  body, .stApp, [data-testid="stAppViewContainer"] { font-size: 1rem; line-height: 1.65; }
  [data-testid="stMarkdownContainer"] p { font-size: 1rem; line-height: 1.65; }
  [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label { font-size: 1rem !important; }
  [data-testid="stRadio"] label p, [data-testid="stCheckbox"] label p { font-size: 1rem !important; }
  [data-baseweb="select"] div, [data-baseweb="tab"] p { font-size: 1.05rem; }
  [data-testid="stCaptionContainer"] p { font-size: 0.92rem !important; }
  [data-testid="stSidebar"] * { font-size: 1rem; }
  .block-container { padding-top: 3.4rem; padding-bottom: 1rem; }

  .hl-top   { display:flex; align-items:baseline; flex-wrap:wrap; gap:8px 20px; margin-bottom:4px; }
  .hl-h1    { font-size:1.75rem; font-weight:800; color:#f1f5f9; }
  .hl-meta  { color:#94a3b8; font-size:1rem; }
  .hl-panel { background:#0e1824; border:1px solid #1e2b3a; border-radius:14px; padding:14px 18px 16px; margin-bottom:4px; }
  .hl-h2    { font-size:1.15rem; font-weight:700; color:#e2e8f0; margin-bottom:10px; }
  .hl-kpis  { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; }
  .hl-kpi   { background:#0b141e; border:1px solid #1f2c3b; border-radius:12px; padding:12px 16px; }
  .hl-kpi-l { color:#cbd5e1; font-size:1rem; }
  .hl-kpi-v { font-size:1.9rem; font-weight:800; line-height:1.3; }
  .hl-kpi-s { color:#94a3b8; font-size:0.9rem; }
  .hl-secs  { display:grid; grid-template-columns:repeat(auto-fit,minmax(360px,1fr)); gap:14px; }
  .hl-row   { display:grid; grid-template-columns:9.5em minmax(0,1fr) 2.6em; gap:10px; align-items:center;
              font-size:0.95rem; color:#cbd5e1; margin:5px 0; }
  .hl-row b { height:14px; border-radius:4px; display:block; }
  .hl-row span:last-child { text-align:right; font-weight:700; }
  .hl-wrap  { max-height:640px; overflow:auto; border:1px solid #1e2b3a; border-radius:12px; }
  table.hl  { border-collapse:collapse; width:100%; min-width:900px; }
  table.hl th { position:sticky; top:0; z-index:1; background:#0f1a27; color:#94a3b8; font-size:0.88rem;
                font-weight:600; text-align:right; white-space:nowrap; padding:10px 12px; border-bottom:1px solid #1e2b3a; }
  table.hl td { font-size:0.98rem; color:#cbd5e1; text-align:right; white-space:nowrap; padding:8px 12px;
                border-bottom:1px solid #152131; }
  table.hl th.l, table.hl td.l { text-align:left; }
  table.hl td.l { white-space:normal; }
  table.hl tr:hover td { background:#111c2a; }
  table.hl a { color:#f1f5f9; font-weight:800; text-decoration:none; }
  table.hl a:hover { color:#4ade80; }
  .hl-name  { color:#94a3b8; font-size:0.85rem; max-width:13em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; display:block; }
  .hl-ind   { color:#64748b; font-size:0.85rem; }
  .tag      { display:inline-block; white-space:nowrap; padding:1px 8px; border-radius:8px; font-size:0.85rem; font-weight:700; margin-right:4px; }
  .tag-m    { background:#3b1d5e; color:#d8b4fe; }
  .tag-l    { background:#3a2c05; color:#facc15; }
</style>
""", unsafe_allow_html=True)


def html(s):
    s = re.sub(r'>\s+<', '><', s.strip())
    s = re.sub(r'\s*\n\s*', ' ', s).replace('$', '&#36;')
    st.markdown(s, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load(mtime: float) -> dict:      # mtime 變了（排程推新檔）→ 快取自動失效
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


SECTOR_ZH = {
    "Technology": "科技", "Healthcare": "醫療保健", "Financial Services": "金融",
    "Consumer Cyclical": "非必需消費", "Consumer Defensive": "必需消費", "Industrials": "工業",
    "Energy": "能源", "Basic Materials": "原物料", "Real Estate": "房地產", "Utilities": "公用事業",
    "Communication Services": "通訊服務", "": "未分類",
}
GREEN, RED = "#4ade80", "#f87171"

# ── 讀資料 ────────────────────────────────────────────────────────
if not os.path.exists(DATA):
    st.markdown("## 📶 52 週新高＆新低")
    st.info("資料還沒產生。請到 GitHub → Actions →「52 週新高＆新低」按 Run workflow，"
            "跑完（約 10～20 分鐘）網站會自動更新。之後每個交易日收盤後會自動跑。")
    st.stop()
D = load(os.path.getmtime(DATA))
rows, dates, leaders = D["rows"], D["dates"], set(D.get("leaders", []))
mom_th = D.get("mom_th", 150.0)

# ── 頂列 ─────────────────────────────────────────────────────────
_age = (dt.date.today() - dt.date.fromisoformat(D["as_of"])).days
html(f"""
<div class="hl-top">
  <span class="hl-h1">📶 52 週新高＆新低</span>
  <span class="hl-meta">資料日期 {D['as_of']}（收盤）｜ 掃描 {D['scanned']:,} 檔：市值 &gt; ${D['min_cap_b'] * 10:.0f} 億、上市滿一年的美股</span>
</div>""")
if _age > 4:
    st.warning(f"⚠️ 資料已經 {_age} 天沒更新（最後一個收盤日 {D['as_of']}），請到 GitHub → Actions 查看「52 週新高＆新低」排程是否失敗。")

# ── 篩選 ─────────────────────────────────────────────────────────
f1, f2, f3, f4 = st.columns([1.6, 1, 1, 1.1], vertical_alignment="bottom")
with f1:
    span = st.radio("期間", ["今天", "近 5 個交易日", "近 10 個交易日"], horizontal=True, index=0)
with f2:
    min_cap = st.selectbox("最低市值", [1, 2, 5, 10, 50, 200], index=0, format_func=lambda x: f"${x}B 以上")
with f3:
    sort_by = st.selectbox("排序", ["市值", "半年漲幅", "當日漲跌"], index=0)
with f4:
    only_tag = st.checkbox("只看 🦖 怪物股／👑 領頭股", value=False)

N = {"今天": 1, "近 5 個交易日": 5, "近 10 個交易日": 10}[span]
N = min(N, len(dates))


def is_monster(r):
    return r.get("mom6") is not None and r["mom6"] >= mom_th


def tags(r):
    out = ""
    if is_monster(r):
        out += '<span class="tag tag-m" title="半年漲幅 ≥150%">🦖 怪物股</span>'
    if r["t"] in leaders:
        out += '<span class="tag tag-l" title="S&amp;P 500 市值前 8 大">👑 領頭股</span>'
    return out


def pick(kind):
    sel = [r for r in rows if any(d < N for d in r[kind]) and r["cap"] >= min_cap]
    if only_tag:
        sel = [r for r in sel if is_monster(r) or r["t"] in leaders]
    key = {"市值": lambda r: -r["cap"],
           "半年漲幅": lambda r: -(r["mom6"] if r["mom6"] is not None else -1e9),
           "當日漲跌": lambda r: -r["chg1"] if kind == "hi" else r["chg1"]}[sort_by]
    return sorted(sel, key=key)


H, L = pick("hi"), pick("lo")

# ── 摘要 ─────────────────────────────────────────────────────────
_span_txt = "今天" if N == 1 else f"近 {N} 個交易日內"
_net = len(H) - len(L)
_mh, _lh = sum(1 for r in H if is_monster(r)), sum(1 for r in H if r["t"] in leaders)
html(f"""
<div class="hl-panel">
  <div class="hl-h2">{_span_txt}（{dates[-N]}{' ～ ' + dates[-1] if N > 1 else ''}）</div>
  <div class="hl-kpis">
    <div class="hl-kpi"><div class="hl-kpi-l">創 52 週新高</div>
      <div class="hl-kpi-v" style="color:{GREEN}">{len(H)} 檔</div>
      <div class="hl-kpi-s">其中 🦖 {_mh} 檔、👑 {_lh} 檔</div></div>
    <div class="hl-kpi"><div class="hl-kpi-l">創 52 週新低</div>
      <div class="hl-kpi-v" style="color:{RED}">{len(L)} 檔</div>
      <div class="hl-kpi-s">其中 👑 {sum(1 for r in L if r['t'] in leaders)} 檔</div></div>
    <div class="hl-kpi"><div class="hl-kpi-l">新高 − 新低</div>
      <div class="hl-kpi-v" style="color:{GREEN if _net >= 0 else RED}">{_net:+d}</div>
      <div class="hl-kpi-s">{'新高多於新低，廣度偏強' if _net > 0 else '新低多於新高，廣度偏弱' if _net < 0 else '新高與新低持平'}</div></div>
  </div>
</div>""")

# ── 產業分布 ─────────────────────────────────────────────────────
def sector_bars(sel, color):
    cnt = {}
    for r in sel:
        k = SECTOR_ZH.get(r.get("sector", ""), r.get("sector") or "未分類")
        cnt[k] = cnt.get(k, 0) + 1
    if not cnt:
        return '<div class="hl-kpi-s">沒有股票</div>'
    top = max(cnt.values())
    return "".join(
        f'<div class="hl-row"><span>{_h.escape(k)}</span>'
        f'<b style="width:{max(v / top * 100, 3):.0f}%;background:{color}"></b><span>{v}</span></div>'
        for k, v in sorted(cnt.items(), key=lambda kv: -kv[1]))

html(f"""
<div class="hl-panel">
  <div class="hl-h2">產業分布</div>
  <div class="hl-secs">
    <div><div class="hl-kpi-l" style="margin-bottom:6px;color:{GREEN};font-weight:700">新高 {len(H)} 檔</div>{sector_bars(H, GREEN)}</div>
    <div><div class="hl-kpi-l" style="margin-bottom:6px;color:{RED};font-weight:700">新低 {len(L)} 檔</div>{sector_bars(L, RED)}</div>
  </div>
</div>""")

# ── 清單 ─────────────────────────────────────────────────────────
def when(days):
    d = min(days)
    return "今天" if d == 0 else f"{d} 日前"


def table(sel, kind):
    if not sel:
        return '<div class="hl-kpi-s" style="padding:12px 4px">這段期間沒有符合條件的股票。</div>'
    dist_lbl = "距 52 週高點" if kind == "hi" else "距 52 週低點"
    head = ("<tr><th class='l'>股票</th><th class='l'>標記</th><th class='l'>產業</th><th>市值</th><th>收盤</th>"
            f"<th>當日漲跌</th><th>{dist_lbl}</th><th>半年漲幅</th><th title='以交易日計'>最近一次</th><th title='所選期間內創新高（低）的天數'>次數</th></tr>")
    body = []
    for r in sel:
        t = _h.escape(r["t"])
        dist = r["from_hi"] if kind == "hi" else r["from_lo"]
        cc = GREEN if r["chg1"] >= 0 else RED
        mom = f'{r["mom6"]:+.0f}%' if r["mom6"] is not None else "—"
        sec = SECTOR_ZH.get(r.get("sector", ""), r.get("sector") or "未分類")
        n_in = sum(1 for d in r[kind] if d < N)
        body.append(
            f"<tr><td class='l'><a href='https://finance.yahoo.com/quote/{t}' target='_blank'>{t}</a>"
            f"<span class='hl-name'>{_h.escape(r['name'])}</span></td>"
            f"<td class='l'>{tags(r)}</td>"
            f"<td class='l'>{_h.escape(sec)}<br><span class='hl-ind'>{_h.escape(r.get('industry') or '')}</span></td>"
            f"<td>${r['cap']:,.1f}B</td><td>${r['px']:,.2f}</td>"
            f"<td style='color:{cc}'>{r['chg1']:+.2f}%</td><td>{dist:+.1f}%</td><td>{mom}</td>"
            f"<td>{when([d for d in r[kind] if d < N])}</td><td>{n_in}</td></tr>")
    return f"<div class='hl-wrap'><table class='hl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"


tab_h, tab_l = st.tabs([f"🟢 新高 {len(H)} 檔", f"🔴 新低 {len(L)} 檔"])
with tab_h:
    html(table(H, "hi"))
with tab_l:
    html(table(L, "lo"))

st.caption(f"判定：收盤價創最近 {D['lookback']} 個交易日（52 週）新高／新低；上市未滿一年不列入。"
           f"🦖 怪物股＝半年漲幅 ≥{mom_th:.0f}%；👑 領頭股＝S&P 500 市值前 8 大。"
           "點股票代碼開啟 Yahoo Finance。資料每個交易日收盤後由 GitHub 排程更新，非盤中即時。")
