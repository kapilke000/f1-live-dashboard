import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import random
import math
import time

st.set_page_config(
    page_title="F1 Live — Monaco GP",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Dark luxury CSS ───────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stApp {
    background: #07070f !important;
    color: #e8e8f0 !important;
}
.stApp { background: #07070f !important; }

/* Hide clutter */
#MainMenu, footer, header, .stDeployButton { visibility: hidden; }
.block-container { padding: 1.5rem 2rem 2rem 2rem !important; max-width: 100% !important; }

/* Remove default metric borders */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, rgba(255,255,255,0.04) 0%, rgba(255,255,255,0.01) 100%) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 10px !important;
    padding: 14px 18px !important;
}
[data-testid="stMetricLabel"] {
    font-family: 'Rajdhani', sans-serif !important;
    font-size: 11px !important;
    letter-spacing: 3px !important;
    color: #444 !important;
    text-transform: uppercase !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Orbitron', monospace !important;
    font-size: 20px !important;
    font-weight: 700 !important;
    color: #f0f0ff !important;
}
[data-testid="stMetricDelta"] { display: none; }

/* Divider */
hr { border-color: rgba(225,6,0,0.2) !important; margin: 0.6rem 0 !important; }

/* Dataframe */
[data-testid="stDataFrame"] {
    border-radius: 10px !important;
    overflow: hidden !important;
    border: 1px solid rgba(255,255,255,0.06) !important;
}
.stDataFrame th {
    background: #111120 !important;
    color: #555 !important;
    font-family: 'Rajdhani', sans-serif !important;
    letter-spacing: 2px !important;
    font-size: 11px !important;
    text-transform: uppercase !important;
}
.stDataFrame td {
    font-family: 'Rajdhani', sans-serif !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    color: #ccc !important;
    background: #0c0c18 !important;
}

/* Buttons */
.stButton > button {
    font-family: 'Orbitron', monospace !important;
    font-size: 11px !important;
    font-weight: 700 !important;
    letter-spacing: 2px !important;
    border-radius: 6px !important;
    border: 1px solid rgba(225,6,0,0.5) !important;
    background: rgba(225,6,0,0.12) !important;
    color: #ff4444 !important;
    transition: all 0.2s !important;
    padding: 10px 20px !important;
}
.stButton > button:hover {
    background: rgba(225,6,0,0.28) !important;
    border-color: #E10600 !important;
    color: white !important;
}

/* Toggle */
.stToggle { font-family: 'Rajdhani', sans-serif !important; color: #555 !important; }
[data-testid="stToggleSwitch"] > div { background: rgba(225,6,0,0.3) !important; }

/* Captions */
.stCaption { font-family: 'Rajdhani', sans-serif !important; color: #333 !important; letter-spacing: 2px !important; font-size: 11px !important; }

/* Section headers */
h2, h3 { font-family: 'Orbitron', monospace !important; font-size: 13px !important; letter-spacing: 3px !important; color: #333 !important; font-weight: 700 !important; }
</style>
""", unsafe_allow_html=True)

# ── Data ──────────────────────────────────────────────────────────────────────
DRIVERS = [
    {"code": "VER", "color": "#3671C6", "team": "Red Bull"},
    {"code": "NOR", "color": "#FF8000", "team": "McLaren"},
    {"code": "LEC", "color": "#E8002D", "team": "Ferrari"},
    {"code": "HAM", "color": "#27F4D2", "team": "Mercedes"},
    {"code": "RUS", "color": "#27F4D2", "team": "Mercedes"},
    {"code": "ALO", "color": "#358C75", "team": "Aston Martin"},
    {"code": "PIA", "color": "#FF8000", "team": "McLaren"},
    {"code": "SAI", "color": "#E8002D", "team": "Ferrari"},
    {"code": "PER", "color": "#3671C6", "team": "Red Bull"},
    {"code": "ALB", "color": "#64C4FF", "team": "Williams"},
]
TYRE_CLR = {"S": "#E10600", "M": "#F5C400", "H": "#CCCCCC"}
TYRE_TXT = {"S": "⬤ S", "M": "⬤ M", "H": "⬤ H"}
TYRES    = ["S", "M", "H"]

# ── Session Init ──────────────────────────────────────────────────────────────
if "lap" not in st.session_state:
    st.session_state.lap     = 32
    st.session_state.order   = list(range(len(DRIVERS)))
    st.session_state.tyres   = [random.choice(TYRES) for _ in DRIVERS]
    st.session_state.gaps    = [0.0] + [round(random.uniform(0.3, 18), 1) for _ in range(len(DRIVERS)-1)]
    st.session_state.fastest = round(28 + random.uniform(0, 5), 3)
    st.session_state.leader  = "VER"
    st.session_state.gap_hist = {d["code"]: [random.uniform(0, 15)] for d in DRIVERS}
    st.session_state.stints  = {}
    for d in DRIVERS[:6]:
        total = 78; stints = []; remaining = total
        seq = random.sample(TYRES, k=random.randint(2, 3))
        for i, t in enumerate(seq):
            laps = remaining if i == len(seq)-1 else min(
                random.randint(10, max(11, remaining - 10*(len(seq)-i-1))),
                remaining - (len(seq)-i-1)*5
            )
            stints.append({"tyre": t, "laps": laps}); remaining -= laps
        st.session_state.stints[d["code"]] = stints

def shuffle_race():
    random.shuffle(st.session_state.order)
    st.session_state.gaps = [0.0] + [round(random.uniform(0.1, 20), 1) for _ in range(len(DRIVERS)-1)]
    st.session_state.lap     = min(st.session_state.lap + 1, 78)
    st.session_state.fastest = round(28 + random.uniform(0, 5), 3)
    st.session_state.leader  = DRIVERS[st.session_state.order[0]]["code"]
    for j in range(len(DRIVERS)):
        if random.random() < 0.08:
            st.session_state.tyres[j] = random.choice(TYRES)
    for d in DRIVERS:
        h = st.session_state.gap_hist[d["code"]]
        h.append(round(max(0, h[-1] + random.uniform(-2, 2)), 2))
        if len(h) > 20: h.pop(0)

s = st.session_state

# ══════════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════════
hA, hB, hC = st.columns([2, 5, 2])
with hA:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;padding:8px 0;">
      <span style="font-family:'Orbitron',monospace;font-size:36px;font-weight:900;
                   color:#E10600;text-shadow:0 0 30px rgba(225,6,0,0.6);">F1</span>
      <div style="width:3px;height:40px;background:linear-gradient(#E10600,transparent);border-radius:2px;"></div>
      <span style="font-family:'Rajdhani',sans-serif;font-size:11px;color:#333;
                   letter-spacing:3px;line-height:1.4;">FORMULA<br>ONE</span>
    </div>
    """, unsafe_allow_html=True)

with hB:
    st.markdown("""
    <div style="text-align:center;padding:6px 0;">
      <div style="font-family:'Orbitron',monospace;font-size:28px;font-weight:900;
                  color:#f0f0ff;letter-spacing:4px;line-height:1;">CIRCUIT DE MONACO</div>
      <div style="font-family:'Rajdhani',sans-serif;font-size:12px;color:#444;
                  letter-spacing:5px;margin-top:4px;">MONACO GRAND PRIX  ·  RACE</div>
    </div>
    """, unsafe_allow_html=True)

with hC:
    st.markdown("""
    <div style="display:flex;justify-content:flex-end;align-items:center;height:100%;padding:8px 0;">
      <div style="background:rgba(225,6,0,0.15);border:1px solid rgba(225,6,0,0.5);
                  border-radius:6px;padding:8px 16px;text-align:center;">
        <div style="font-family:'Orbitron',monospace;font-size:11px;font-weight:700;
                    color:#E10600;letter-spacing:3px;animation:pulse 2s infinite;">● LIVE</div>
        <div style="font-family:'Rajdhani',sans-serif;font-size:10px;color:#555;
                    letter-spacing:2px;margin-top:2px;">BROADCAST</div>
      </div>
    </div>
    <style>@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.4}}</style>
    """, unsafe_allow_html=True)

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# STATS ROW
# ══════════════════════════════════════════════════════════════════════════════
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("🏁  LAP",          f"{s.lap} / 78",    delta=None)
m2.metric("🥇  LEADER",       s.leader,             delta=None)
m3.metric("⚡  FASTEST LAP",  f"1:{s.fastest:.3f}", delta=None)
m4.metric("🟢  RACE STATUS",  "GREEN FLAG",          delta=None)
m5.metric("📍  CIRCUIT",      "Monte Carlo",         delta=None)

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# TRACK  +  LEADERBOARD
# ══════════════════════════════════════════════════════════════════════════════
col_t, col_l = st.columns([3, 1])

with col_t:
    st.markdown("### 🗺️  TRACK MAP")
    N = 500

    def mpt(t):
        a = t * 2 * math.pi
        r = (1.0
             + math.cos(a)     * 0.30
             + math.cos(a*2)   * 0.15
             + math.cos(a*3)   * 0.08
             + math.sin(a*2)   * 0.12)
        x = math.cos(a)*r + math.sin(a*4)*0.06
        y = math.sin(a)*r*0.60 + math.cos(a*3)*0.04
        return x, y

    pts = [mpt(i/N) for i in range(N+1)]
    tx  = [p[0] for p in pts]
    ty  = [p[1] for p in pts]

    fig_track = go.Figure()

    # Outer glow layers
    for w, op in [(32, 0.04), (24, 0.07), (18, 0.10)]:
        fig_track.add_trace(go.Scatter(
            x=tx, y=ty, mode="lines",
            line=dict(color=f"rgba(100,150,255,{op})", width=w),
            hoverinfo="none", showlegend=False
        ))
    # Tarmac
    fig_track.add_trace(go.Scatter(
        x=tx, y=ty, mode="lines",
        line=dict(color="#1e1e2e", width=20),
        hoverinfo="none", showlegend=False
    ))
    # Asphalt texture layer
    fig_track.add_trace(go.Scatter(
        x=tx, y=ty, mode="lines",
        line=dict(color="#252535", width=16),
        hoverinfo="none", showlegend=False
    ))
    # White kerb
    fig_track.add_trace(go.Scatter(
        x=tx, y=ty, mode="lines",
        line=dict(color="rgba(200,200,220,0.35)", width=1.5),
        hoverinfo="none", showlegend=False
    ))
    # Red centre
    fig_track.add_trace(go.Scatter(
        x=tx[::3], y=ty[::3], mode="lines",
        line=dict(color="rgba(225,6,0,0.2)", width=1, dash="dot"),
        hoverinfo="none", showlegend=False
    ))

    # Cars with glow rings
    for i, d in enumerate(DRIVERS):
        pos = (i / len(DRIVERS) + random.uniform(-0.05, 0.05)) % 1.0
        idx = int(pos * N) % N
        cx, cy = pts[idx]
        c = d["color"]
        r2, g2, b2 = int(c[1:3],16), int(c[3:5],16), int(c[5:7],16)

        # Glow ring
        fig_track.add_trace(go.Scatter(
            x=[cx], y=[cy], mode="markers",
            marker=dict(size=22, color=f"rgba({r2},{g2},{b2},0.15)"),
            hoverinfo="none", showlegend=False
        ))
        # Car dot
        fig_track.add_trace(go.Scatter(
            x=[cx], y=[cy],
            mode="markers+text",
            marker=dict(size=13, color=c,
                        line=dict(color="rgba(255,255,255,0.9)", width=1.5)),
            text=[d["code"]],
            textposition="top right",
            textfont=dict(size=9, color="rgba(240,240,255,0.85)", family="Rajdhani"),
            name=d["code"],
            hovertemplate=f"<b style='font-family:Rajdhani'>{d['code']}</b><br>{d['team']}<extra></extra>",
            showlegend=False,
        ))

    # S/F line
    sf = mpt(0)
    fig_track.add_shape(type="line",
        x0=sf[0]-0.01, y0=sf[1]-0.09, x1=sf[0]+0.01, y1=sf[1]+0.09,
        line=dict(color="#E10600", width=3))
    fig_track.add_annotation(x=sf[0]+0.05, y=sf[1],
        text="S/F", font=dict(size=9, color="#E10600", family="Rajdhani"),
        showarrow=False)

    fig_track.update_layout(
        paper_bgcolor="#07070f",
        plot_bgcolor="#07070f",
        margin=dict(l=10, r=10, t=10, b=10),
        height=420,
        xaxis=dict(visible=False, range=[-1.85, 2.0]),
        yaxis=dict(visible=False, scaleanchor="x", scaleratio=1),
    )
    st.plotly_chart(fig_track, use_container_width=True, config={"displayModeBar": False})

with col_l:
    st.markdown("### 🏆  RACE ORDER")
    medals = ["🥇", "🥈", "🥉"]
    rows = []
    for rank, j in enumerate(s.order):
        d   = DRIVERS[j]
        gap = "LEADER" if rank == 0 else f"+{s.gaps[rank]}s"
        t   = s.tyres[j]
        pos = medals[rank] if rank < 3 else f" {rank+1}"
        rows.append({
            "":       pos,
            "Driver": d["code"],
            "Gap":    gap,
            "T":      TYRE_TXT[t],
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True, height=420,
        column_config={
            "":       st.column_config.TextColumn("",       width=30),
            "Driver": st.column_config.TextColumn("Driver", width=60),
            "Gap":    st.column_config.TextColumn("Gap",    width=90),
            "T":      st.column_config.TextColumn("Tyre",   width=55),
        })

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# BOTTOM ROW: TYRE STRATEGY  +  GAP CHART
# ══════════════════════════════════════════════════════════════════════════════
col_s, col_g = st.columns([1, 1])

with col_s:
    st.markdown("### 🛞  TYRE STRATEGY")
    fig_str = go.Figure()
    for d in DRIVERS[:6]:
        stints = s.stints.get(d["code"], [])
        total  = sum(x["laps"] for x in stints) or 1
        x0 = 0
        for stint in stints:
            w = stint["laps"]
            fig_str.add_trace(go.Bar(
                y=[d["code"]], x=[w], base=x0,
                orientation="h",
                marker=dict(
                    color=TYRE_CLR[stint["tyre"]],
                    line=dict(color="#07070f", width=2)
                ),
                text=f"  {stint['tyre']} {stint['laps']}L",
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(
                    size=11, family="Rajdhani",
                    color="white" if stint["tyre"]=="S" else "#111"
                ),
                hovertemplate=f"{d['code']}: {stint['tyre']} tyre — {stint['laps']} laps<extra></extra>",
                showlegend=False,
            ))
            x0 += w

    fig_str.update_layout(
        barmode="stack",
        paper_bgcolor="#07070f",
        plot_bgcolor="#0c0c18",
        height=280,
        margin=dict(l=0, r=20, t=10, b=40),
        bargap=0.35,
        xaxis=dict(
            title=dict(text="LAPS", font=dict(family="Rajdhani", size=10, color="#333")),
            color="#333", gridcolor="rgba(255,255,255,0.04)",
            range=[0, 82], tickfont=dict(family="Rajdhani", size=10),
        ),
        yaxis=dict(
            color="#aaa", tickfont=dict(family="Orbitron", size=10, color="#aaa"),
            gridcolor="rgba(255,255,255,0.03)",
        ),
        font=dict(family="Rajdhani"),
    )
    st.plotly_chart(fig_str, use_container_width=True, config={"displayModeBar": False})

with col_g:
    st.markdown("### 📈  GAP TO LEADER")
    fig_gap = go.Figure()
    top5 = [DRIVERS[j] for j in s.order[:5]]
    for d in top5:
        h = s.gap_hist[d["code"]]
        c = d["color"]
        fig_gap.add_trace(go.Scatter(
            y=h,
            mode="lines+markers",
            name=d["code"],
            line=dict(color=c, width=2.5, shape="spline"),
            marker=dict(size=5, color=c, line=dict(color="#07070f", width=1)),
            hovertemplate=f"<b>{d['code']}</b>: %{{y:.2f}}s<extra></extra>",
        ))

    fig_gap.update_layout(
        paper_bgcolor="#07070f",
        plot_bgcolor="#0c0c18",
        height=280,
        margin=dict(l=0, r=20, t=10, b=40),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(family="Orbitron", size=9, color="#888"),
            orientation="h", y=1.05,
        ),
        xaxis=dict(
            title=dict(text="LAST 20 LAPS", font=dict(family="Rajdhani", size=10, color="#333")),
            color="#333", gridcolor="rgba(255,255,255,0.04)",
            tickfont=dict(family="Rajdhani", size=10),
        ),
        yaxis=dict(
            title=dict(text="GAP (s)", font=dict(family="Rajdhani", size=10, color="#333")),
            color="#333", gridcolor="rgba(255,255,255,0.04)",
            tickfont=dict(family="Rajdhani", size=10),
        ),
    )
    st.plotly_chart(fig_gap, use_container_width=True, config={"displayModeBar": False})

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# CONTROLS
# ══════════════════════════════════════════════════════════════════════════════
b1, b2, _ = st.columns([1.2, 1.2, 5])
with b1:
    if st.button("🔄  NEXT LAP", use_container_width=True):
        shuffle_race()
        st.rerun()
with b2:
    auto = st.toggle("⏱  AUTO REFRESH")

if auto:
    time.sleep(1.5)
    shuffle_race()
    st.rerun()
    