import streamlit as st
import mysql.connector
import folium
from streamlit_folium import st_folium
import pandas as pd
import time
import random
from datetime import datetime

import os
from dotenv import load_dotenv
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
}

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="UrbanFlow",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM CSS — industrial/utilitarian dark theme
# ============================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Barlow:wght@300;400;600;700&family=Barlow+Condensed:wght@700;900&display=swap');

/* ---- Base ---- */
html, body, [class*="css"] {
    font-family: 'Barlow', sans-serif;
    background-color: #0a0c10;
    color: #c8d0dc;
}
.main { background-color: #0a0c10; }
section[data-testid="stSidebar"] {
    background: #0d1017;
    border-right: 1px solid #1e2530;
}

/* ---- Header ---- */
.uf-header {
    display: flex;
    align-items: baseline;
    gap: 16px;
    padding: 0 0 24px 0;
    border-bottom: 2px solid #f97316;
    margin-bottom: 28px;
}
.uf-logo {
    font-family: 'Barlow Condensed', sans-serif;
    font-size: 2.4rem;
    font-weight: 900;
    letter-spacing: 0.05em;
    color: #fff;
    text-transform: uppercase;
}
.uf-logo span { color: #f97316; }
.uf-subtitle {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.75rem;
    color: #4a5568;
    letter-spacing: 0.12em;
    text-transform: uppercase;
}

/* ---- Metric cards ---- */
.metric-row { display: flex; gap: 16px; margin-bottom: 28px; }
.metric-card {
    flex: 1;
    background: #111620;
    border: 1px solid #1e2530;
    border-top: 3px solid #f97316;
    padding: 18px 22px;
    border-radius: 4px;
}
.metric-card.green  { border-top-color: #22c55e; }
.metric-card.red    { border-top-color: #ef4444; }
.metric-card.blue   { border-top-color: #3b82f6; }
.metric-label {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: #4a5568;
    margin-bottom: 6px;
}
.metric-value {
    font-family: 'Barlow Condensed', sans-serif;
    font-size: 2rem;
    font-weight: 700;
    color: #fff;
    line-height: 1;
}
.metric-sub {
    font-size: 0.72rem;
    color: #4a5568;
    margin-top: 4px;
}

/* ---- Section titles ---- */
.uf-section {
    font-family: 'Barlow Condensed', sans-serif;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: #f97316;
    margin: 24px 0 12px 0;
    display: flex;
    align-items: center;
    gap: 8px;
}
.uf-section::after {
    content: '';
    flex: 1;
    height: 1px;
    background: #1e2530;
}

/* ---- Alert badges ---- */
.alert-alta {
    background: #2d1515;
    border-left: 3px solid #ef4444;
    padding: 10px 14px;
    border-radius: 0 4px 4px 0;
    margin-bottom: 8px;
    font-size: 0.85rem;
}
.alert-media {
    background: #1e1a10;
    border-left: 3px solid #f59e0b;
    padding: 10px 14px;
    border-radius: 0 4px 4px 0;
    margin-bottom: 8px;
    font-size: 0.85rem;
}
.alert-placa {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.75rem;
    color: #6b7280;
    margin-bottom: 2px;
}

/* ---- Dataframe ---- */
.dataframe { background: #111620 !important; }
[data-testid="stDataFrame"] { border: 1px solid #1e2530; border-radius: 4px; }

/* ---- Tabs ---- */
[data-testid="stTabs"] button {
    font-family: 'Barlow Condensed', sans-serif;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    font-size: 0.85rem;
    color: #4a5568;
}
[data-testid="stTabs"] button[aria-selected="true"] { color: #f97316; }

/* ---- Sidebar ---- */
.sidebar-label {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: #4a5568;
    margin: 16px 0 4px 0;
}
.status-dot {
    display: inline-block;
    width: 8px; height: 8px;
    border-radius: 50%;
    margin-right: 6px;
    animation: pulse 1.5s infinite;
}
.status-dot.live { background: #22c55e; }
.status-dot.paused { background: #6b7280; animation: none; }
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}

/* ---- Selectbox / button ---- */
div[data-testid="stSelectbox"] label,
div[data-testid="stSlider"] label { color: #6b7280 !important; font-size: 0.8rem !important; }
.stButton button {
    background: #111620;
    border: 1px solid #1e2530;
    color: #c8d0dc;
    font-family: 'Barlow Condensed', sans-serif;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    width: 100%;
    transition: all 0.15s;
}
.stButton button:hover { border-color: #f97316; color: #f97316; }

/* ---- Map container ---- */
.map-container {
    border: 1px solid #1e2530;
    border-radius: 4px;
    overflow: hidden;
}

/* ---- Live ticker ---- */
.ticker {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.7rem;
    color: #22c55e;
    letter-spacing: 0.08em;
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# DB
# ============================================================
@st.cache_resource
def get_connection():
    return mysql.connector.connect(
        **DB_CONFIG
    )

def db_cursor():
    conn = get_connection()
    if not conn.is_connected():
        conn.reconnect(attempts=3, delay=1)
    return conn, conn.cursor(dictionary=True)

# ============================================================
# QUERIES
# ============================================================
@st.cache_data(ttl=5)
def get_veiculos():
    conn, cur = db_cursor()
    cur.execute("""
        SELECT v.id, v.placa, v.modelo, v.status, m.nome AS motorista
        FROM veiculos v
        LEFT JOIN motoristas m ON v.motorista_id = m.id
    """)
    data = cur.fetchall(); cur.close(); return data

@st.cache_data(ttl=5)
def get_posicoes():
    conn, cur = db_cursor()
    cur.execute("""
        SELECT v.id AS veiculo_id, v.placa, m.nome AS motorista,
               p.latitude, p.longitude, p.velocidade,
               p.combustivel, p.motor_ligado, p.criado_em
        FROM veiculos v
        JOIN viagens vg ON v.id = vg.veiculo_id AND vg.data_fim IS NULL
        JOIN posicoes_gps p ON vg.id = p.viagem_id
        LEFT JOIN motoristas m ON v.motorista_id = m.id
        ORDER BY p.id DESC
        LIMIT 500
    """)
    data = cur.fetchall(); cur.close(); return data

@st.cache_data(ttl=5)
def get_alertas():
    conn, cur = db_cursor()
    cur.execute("""
        SELECT a.id, a.tipo, a.mensagem, a.criticidade, a.criado_em, v.placa
        FROM alertas a
        JOIN veiculos v ON a.veiculo_id = v.id
        ORDER BY a.id DESC
        LIMIT 100
    """)
    data = cur.fetchall(); cur.close(); return data

@st.cache_data(ttl=10)
def get_stats():
    conn, cur = db_cursor()
    cur.execute("SELECT COUNT(*) AS total FROM posicoes_gps")
    gps = cur.fetchone()["total"]
    cur.execute("SELECT COUNT(*) AS total FROM alertas WHERE DATE(criado_em) = CURDATE()")
    alerts_hoje = cur.fetchone()["total"]
    cur.execute("SELECT AVG(velocidade) AS media FROM posicoes_gps WHERE criado_em >= NOW() - INTERVAL 5 MINUTE")
    row = cur.fetchone()
    vel_media = round(row["media"], 1) if row["media"] else 0
    cur.execute("SELECT COUNT(*) AS total FROM viagens WHERE data_fim IS NULL")
    viagens_ativas = cur.fetchone()["total"]
    cur.close()
    return gps, alerts_hoje, vel_media, viagens_ativas

# ============================================================
# HELPERS
# ============================================================
VEHICLE_COLORS = {1: "#f97316", 2: "#3b82f6", 3: "#22c55e"}

def vehicle_color(vid):
    return VEHICLE_COLORS.get(vid, "#a855f7")

# ============================================================
# SESSION STATE
# ============================================================
if "running" not in st.session_state:
    st.session_state.running = True
if "follow_vehicle" not in st.session_state:
    st.session_state.follow_vehicle = None

# ============================================================
# FETCH DATA
# ============================================================
veiculos  = get_veiculos()
posicoes  = get_posicoes()
alertas   = get_alertas()

try:
    gps_total, alerts_hoje, vel_media, viagens_ativas = get_stats()
except:
    gps_total = alerts_hoje = vel_media = viagens_ativas = 0

# Organize positions
latest  = {}
history = {}
for p in posicoes:
    vid = p["veiculo_id"]
    history.setdefault(vid, []).append(p)
    if vid not in latest:
        latest[vid] = p

# ============================================================
# SIDEBAR
# ============================================================
with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 20px 0;">
        <div style="font-family:'Barlow Condensed',sans-serif;font-size:1.6rem;
                    font-weight:900;color:#fff;letter-spacing:0.05em;">
            URBAN<span style="color:#f97316;">FLOW</span>
        </div>
        <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                    color:#4a5568;letter-spacing:0.15em;">FLEET CONTROL SYSTEM v1.0</div>
    </div>
    """, unsafe_allow_html=True)

    # Live status
    is_live = st.session_state.running
    dot_class = "live" if is_live else "paused"
    status_text = "LIVE" if is_live else "PAUSED"
    st.markdown(f"""
    <div style="margin-bottom:16px;">
        <span class="status-dot {dot_class}"></span>
        <span style="font-family:'Share Tech Mono',monospace;font-size:0.7rem;
                     color:{'#22c55e' if is_live else '#6b7280'};">{status_text}</span>
        <span style="font-family:'Share Tech Mono',monospace;font-size:0.65rem;
                     color:#2d3748;margin-left:8px;">{datetime.now().strftime('%H:%M:%S')}</span>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("▶ START"):
            st.session_state.running = True
    with col_b:
        if st.button("⏸ PAUSE"):
            st.session_state.running = False

    st.markdown('<div class="sidebar-label">Refresh Rate</div>', unsafe_allow_html=True)
    refresh = st.selectbox("", [10, 30, 60], index=1,
                           format_func=lambda x: f"{x}s",
                           label_visibility="collapsed")

    st.markdown('<div class="sidebar-label">Follow Vehicle</div>', unsafe_allow_html=True)
    vehicle_options = {"— None —": None}
    for v in veiculos:
        vehicle_options[f"{v['placa']}  ·  {v['motorista']}"] = v["id"]

    selected_label = st.selectbox("", list(vehicle_options.keys()),
                                  label_visibility="collapsed")
    st.session_state.follow_vehicle = vehicle_options[selected_label]

    st.divider()

    # Fleet status in sidebar
    st.markdown('<div class="sidebar-label">Fleet Status</div>', unsafe_allow_html=True)
    for v in veiculos:
        vid = v["id"]
        p   = latest.get(vid)
        if p:
            vel = p["velocidade"]
            color = vehicle_color(vid)
            st.markdown(f"""
            <div style="background:#111620;border:1px solid #1e2530;border-left:3px solid {color};
                        padding:8px 12px;border-radius:0 4px 4px 0;margin-bottom:8px;">
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.7rem;color:{color};">
                    {v['placa']}
                </div>
                <div style="font-size:0.8rem;color:#c8d0dc;">{v['motorista']}</div>
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.65rem;color:#4a5568;margin-top:2px;">
                    {vel} km/h · {p['combustivel']}% comb
                </div>
            </div>
            """, unsafe_allow_html=True)

# ============================================================
# MAIN CONTENT
# ============================================================

# Header
st.markdown("""
<div class="uf-header">
    <div class="uf-logo">URBAN<span>FLOW</span></div>
    <div class="uf-subtitle">// Fleet Intelligence Platform · Real-time monitoring</div>
</div>
""", unsafe_allow_html=True)

# Metric cards
alerts_alta = sum(1 for a in alertas if a["criticidade"] == "alta")
st.markdown(f"""
<div class="metric-row">
    <div class="metric-card blue">
        <div class="metric-label">Active Vehicles</div>
        <div class="metric-value">{len(veiculos)}</div>
        <div class="metric-sub">{viagens_ativas} trips in progress</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">GPS Points</div>
        <div class="metric-value">{gps_total:,}</div>
        <div class="metric-sub">total recorded</div>
    </div>
    <div class="metric-card green">
        <div class="metric-label">Avg Speed</div>
        <div class="metric-value">{vel_media}</div>
        <div class="metric-sub">km/h · last 5 min</div>
    </div>
    <div class="metric-card red">
        <div class="metric-label">Alerts Today</div>
        <div class="metric-value">{alerts_hoje}</div>
        <div class="metric-sub">{alerts_alta} critical</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Tabs
tab_map, tab_alerts, tab_fleet, tab_analytics = st.tabs([
    "🗺️  MAP",
    "🚨  ALERTS",
    "🚌  FLEET",
    "📊  ANALYTICS"
])

# ====== MAP ======
with tab_map:
    if latest:
        follow_id = st.session_state.follow_vehicle

        if follow_id and follow_id in latest:
            center_lat = float(latest[follow_id]["latitude"])
            center_lon = float(latest[follow_id]["longitude"])
            zoom = 15
        else:
            center_lat = sum(float(v["latitude"]) for v in latest.values()) / len(latest)
            center_lon = sum(float(v["longitude"]) for v in latest.values()) / len(latest)
            zoom = 13

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom,
            tiles="CartoDB dark_matter"
        )

        for vid, p in latest.items():
            color   = vehicle_color(vid)
            lat     = float(p["latitude"])
            lon     = float(p["longitude"])
            is_fol  = (vid == follow_id)

            # Route trail
            coords = [
                (float(x["latitude"]), float(x["longitude"]))
                for x in history[vid][:80]
            ]
            if len(coords) > 1:
                folium.PolyLine(
                    coords[::-1],
                    color=color,
                    weight=5 if is_fol else 2,
                    opacity=0.9 if is_fol else 0.5,
                    dash_array=None if is_fol else "6 4"
                ).add_to(m)

            # Vehicle marker
            icon_html = f"""
            <div style="
                background:{color};
                width:34px;height:34px;
                border-radius:50% 50% 50% 0;
                transform:rotate(-45deg);
                border:3px solid #fff;
                box-shadow:0 2px 8px rgba(0,0,0,0.6);
                display:flex;align-items:center;justify-content:center;
            ">
                <span style="transform:rotate(45deg);font-size:14px;">🚌</span>
            </div>"""

            folium.Marker(
                [lat, lon],
                popup=folium.Popup(f"""
                    <div style="font-family:monospace;font-size:12px;min-width:160px;">
                        <b style="color:{color};">{p['placa']}</b><br>
                        👤 {p['motorista']}<br>
                        ⚡ <b>{p['velocidade']} km/h</b><br>
                        ⛽ {p['combustivel']}%<br>
                        🕐 {str(p['criado_em'])[-8:]}
                    </div>
                """, max_width=200),
                icon=folium.DivIcon(html=icon_html, icon_size=(34, 34), icon_anchor=(17, 34))
            ).add_to(m)

        st_folium(m, height=580, use_container_width=True)

        if follow_id:
            fv = next((v for v in veiculos if v["id"] == follow_id), None)
            if fv:
                st.markdown(f"""
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.7rem;
                            color:#f97316;padding:8px 0;">
                    🎯 FOLLOWING: {fv['placa']} · {fv['motorista']}
                </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align:center;padding:80px 0;color:#2d3748;">
            <div style="font-size:3rem;">📡</div>
            <div style="font-family:'Share Tech Mono',monospace;font-size:0.8rem;
                        letter-spacing:0.1em;margin-top:12px;">NO GPS DATA RECEIVED YET</div>
            <div style="font-size:0.75rem;margin-top:6px;">Start the simulator to begin tracking</div>
        </div>
        """, unsafe_allow_html=True)

# ====== ALERTS ======
with tab_alerts:
    if alertas:
        # Summary row
        alta  = [a for a in alertas if a["criticidade"] == "alta"]
        media = [a for a in alertas if a["criticidade"] != "alta"]

        c1, c2 = st.columns([1, 3])
        with c1:
            st.markdown(f"""
            <div style="background:#2d1515;border:1px solid #7f1d1d;border-radius:4px;
                        padding:16px;text-align:center;margin-bottom:12px;">
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.65rem;
                            color:#ef4444;letter-spacing:0.1em;">CRITICAL</div>
                <div style="font-family:'Barlow Condensed',sans-serif;font-size:2.5rem;
                            font-weight:700;color:#ef4444;">{len(alta)}</div>
            </div>
            <div style="background:#1e1a10;border:1px solid #78350f;border-radius:4px;
                        padding:16px;text-align:center;">
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.65rem;
                            color:#f59e0b;letter-spacing:0.1em;">WARNING</div>
                <div style="font-family:'Barlow Condensed',sans-serif;font-size:2.5rem;
                            font-weight:700;color:#f59e0b;">{len(media)}</div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown('<div class="uf-section">Recent Alerts</div>', unsafe_allow_html=True)
            for a in alertas[:20]:
                css_class = "alert-alta" if a["criticidade"] == "alta" else "alert-media"
                icon = "🚨" if a["criticidade"] == "alta" else "⚠️"
                ts = str(a["criado_em"])
                st.markdown(f"""
                <div class="{css_class}">
                    <div class="alert-placa">{a['placa']} · {a['tipo']} · {ts}</div>
                    <div>{icon} {a['mensagem']}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown('<div class="uf-section">Full Alert Log</div>', unsafe_allow_html=True)
        df_alertas = pd.DataFrame(alertas)
        df_alertas["criado_em"] = df_alertas["criado_em"].astype(str)
        st.dataframe(df_alertas, use_container_width=True, hide_index=True)
    else:
        st.markdown("""
        <div style="text-align:center;padding:60px 0;color:#2d3748;">
            <div style="font-size:2.5rem;">✅</div>
            <div style="font-family:'Share Tech Mono',monospace;font-size:0.75rem;
                        margin-top:10px;letter-spacing:0.1em;">NO ALERTS REGISTERED</div>
        </div>
        """, unsafe_allow_html=True)

# ====== FLEET ======
with tab_fleet:
    st.markdown('<div class="uf-section">Vehicle Registry</div>', unsafe_allow_html=True)

    for v in veiculos:
        vid = v["id"]
        p   = latest.get(vid)
        color = vehicle_color(vid)

        col_info, col_live = st.columns([2, 3])
        with col_info:
            st.markdown(f"""
            <div style="background:#111620;border:1px solid #1e2530;border-top:2px solid {color};
                        border-radius:4px;padding:16px;margin-bottom:12px;">
                <div style="font-family:'Barlow Condensed',sans-serif;font-size:1.4rem;
                            font-weight:700;color:{color};letter-spacing:0.05em;">{v['placa']}</div>
                <div style="font-size:0.9rem;color:#c8d0dc;margin:4px 0;">{v['modelo']}</div>
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.7rem;color:#4a5568;">
                    👤 {v['motorista']}<br>
                    STATUS: <span style="color:{'#22c55e' if v['status']=='ativo' else '#6b7280'};">
                        {v['status'].upper()}
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col_live:
            if p:
                vel      = float(p["velocidade"])
                comb     = float(p["combustivel"])
                vel_pct  = min(vel / 120 * 100, 100)
                comb_color = "#22c55e" if comb > 30 else "#f59e0b" if comb > 15 else "#ef4444"
                vel_color  = "#ef4444" if vel > 80 else "#f59e0b" if vel > 60 else "#22c55e"

                st.markdown(f"""
                <div style="background:#111620;border:1px solid #1e2530;
                            border-radius:4px;padding:16px;margin-bottom:12px;">
                    <div style="display:flex;gap:24px;margin-bottom:12px;">
                        <div>
                            <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                                        color:#4a5568;letter-spacing:0.1em;">SPEED</div>
                            <div style="font-family:'Barlow Condensed',sans-serif;font-size:1.6rem;
                                        font-weight:700;color:{vel_color};">{vel:.0f} <span style="font-size:0.8rem;color:#4a5568;">km/h</span></div>
                        </div>
                        <div>
                            <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                                        color:#4a5568;letter-spacing:0.1em;">FUEL</div>
                            <div style="font-family:'Barlow Condensed',sans-serif;font-size:1.6rem;
                                        font-weight:700;color:{comb_color};">{comb:.0f}<span style="font-size:0.8rem;color:#4a5568;">%</span></div>
                        </div>
                        <div>
                            <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                                        color:#4a5568;letter-spacing:0.1em;">ENGINE</div>
                            <div style="font-size:1.4rem;">{'🟢' if p['motor_ligado'] else '🔴'}</div>
                        </div>
                    </div>
                    <div style="margin-bottom:6px;">
                        <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                                    color:#4a5568;margin-bottom:4px;">SPEED</div>
                        <div style="background:#0a0c10;border-radius:2px;height:6px;">
                            <div style="width:{vel_pct}%;background:{vel_color};height:6px;border-radius:2px;transition:width 0.3s;"></div>
                        </div>
                    </div>
                    <div>
                        <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                                    color:#4a5568;margin-bottom:4px;">FUEL</div>
                        <div style="background:#0a0c10;border-radius:2px;height:6px;">
                            <div style="width:{comb}%;background:{comb_color};height:6px;border-radius:2px;"></div>
                        </div>
                    </div>
                    <div style="font-family:'Share Tech Mono',monospace;font-size:0.6rem;
                                color:#2d3748;margin-top:10px;">
                        📍 {float(p['latitude']):.6f}, {float(p['longitude']):.6f}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="background:#111620;border:1px solid #1e2530;border-radius:4px;
                            padding:16px;margin-bottom:12px;color:#2d3748;
                            font-family:'Share Tech Mono',monospace;font-size:0.7rem;">
                    NO TELEMETRY DATA
                </div>
                """, unsafe_allow_html=True)

    st.markdown('<div class="uf-section">Raw Fleet Data</div>', unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(veiculos), use_container_width=True, hide_index=True)

# ====== ANALYTICS ======
with tab_analytics:
    if posicoes:
        df = pd.DataFrame(posicoes)
        df["velocidade"]  = df["velocidade"].astype(float)
        df["combustivel"] = df["combustivel"].astype(float)
        df["criado_em"]   = pd.to_datetime(df["criado_em"])

        col1, col2 = st.columns(2)

        with col1:
            st.markdown('<div class="uf-section">Speed by Vehicle</div>', unsafe_allow_html=True)
            speed_data = df.groupby("placa")["velocidade"].mean().reset_index()
            speed_data.columns = ["Vehicle", "Avg Speed (km/h)"]
            st.bar_chart(speed_data.set_index("Vehicle"))

        with col2:
            st.markdown('<div class="uf-section">Fuel by Vehicle</div>', unsafe_allow_html=True)
            fuel_data = df.groupby("placa")["combustivel"].mean().reset_index()
            fuel_data.columns = ["Vehicle", "Avg Fuel (%)"]
            st.bar_chart(fuel_data.set_index("Vehicle"))

        st.markdown('<div class="uf-section">Speed Timeline</div>', unsafe_allow_html=True)
        df_sorted = df.sort_values("criado_em")
        chart_data = df_sorted.pivot_table(
            index="criado_em", columns="placa", values="velocidade", aggfunc="mean"
        ).ffill()
        st.line_chart(chart_data)

        st.markdown('<div class="uf-section">Raw Telemetry</div>', unsafe_allow_html=True)
        df_display = df.copy()
        df_display["criado_em"] = df_display["criado_em"].astype(str)
        st.dataframe(df_display, use_container_width=True, hide_index=True)
    else:
        st.markdown("""
        <div style="text-align:center;padding:60px 0;color:#2d3748;">
            <div style="font-size:2.5rem;">📊</div>
            <div style="font-family:'Share Tech Mono',monospace;font-size:0.75rem;
                        margin-top:10px;letter-spacing:0.1em;">NO DATA FOR ANALYTICS YET</div>
        </div>
        """, unsafe_allow_html=True)

# ============================================================
# LIVE LOOP
# ============================================================
if st.session_state.running:
    time.sleep(refresh)
    st.rerun()
