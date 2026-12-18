import os
from html import escape
from math import ceil
import unicodedata

import pandas as pd
import requests
import streamlit as st


st.set_page_config(page_title="Atlas | Catalogue & ventes", page_icon="🛍️", layout="wide")
API_URL = st.session_state.get("atlas_api_url", os.getenv("API_URL", "http://127.0.0.1:8000")).rstrip("/")

st.markdown(
    """
    <style>
      :root { --ink:#171d40; --muted:#626b89; --blue:#3849e8; --line:#e1e4f2; }
      .stApp { background:linear-gradient(135deg,#f5f6ff 0%,#f7f8fc 75%); }
      .block-container { max-width:1600px; padding:3.75rem 2.2rem 3rem; }
      header[data-testid="stHeader"] { background:transparent; }
      [data-testid="stToolbar"] { display:none; }
      section[data-testid="stSidebar"] { background:linear-gradient(155deg,#21264f 0%,#2c306e 62%,#4d5bd6 100%) !important; }
      [data-testid="stSidebarContent"] { background:transparent !important; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p, [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color:#e4e7ff !important; }
      [data-testid="stSidebar"] input { color:#171d40 !important; background:#fff !important; }
      [data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] svg { color:#fff; }
      .atlas-brand { display:flex; align-items:center; gap:12px; padding:14px 0 24px; }
      .atlas-brand strong { color:#fff; font-size:29px; letter-spacing:.06em; line-height:1; }
      .atlas-brand small { display:block; color:#b8c1f1; font-size:9px; letter-spacing:.18em; margin-top:5px; }
      .nav-label { color:#b3bce8; font-size:10px; font-weight:700; letter-spacing:.18em; margin:18px 0 12px; }
      .nav-active { display:flex; align-items:center; gap:10px; background:#626bc15c; border:1px solid #929bff38; border-radius:10px; padding:12px; color:#fff; font-size:14px; font-weight:600; margin-bottom:12px; }
      .side-status { background:#ffffff0d; border:1px solid #ffffff32; border-radius:14px; padding:6px 13px; margin:12px 0; }
      .status-row { display:flex; gap:10px; align-items:center; padding:10px 0; font-size:13px; color:#fff; }
      .status-row + .status-row { border-top:1px solid #ffffff24; }
      .status-dot { background:#43c98b; color:#fff; border-radius:50%; width:21px; height:21px; text-align:center; line-height:21px; font-weight:bold; flex-shrink:0; }
      .status-off { background:#c4713d; }
      .side-footer { border-top:1px solid #ffffff30; margin-top:20px; padding-top:18px; color:#d9dfff; font-size:13px; line-height:1.8; }
      .hero { display:flex; align-items:center; justify-content:space-between; gap:24px; position:relative; overflow:hidden; background:linear-gradient(115deg,#fff 0%,#e9edff 62%,#b6c8fa 100%); padding:26px 32px; border:1px solid #fff; border-radius:22px; box-shadow:0 12px 30px #202a7010; margin:0 0 12px; }
      .hero::before { content:''; position:absolute; right:-80px; top:5%; width:420px; height:230px; background:#859df326; border-radius:50%; transform:rotate(-23deg); }
      .hero-copy { position:relative; z-index:1; }
      .hero .eyebrow { color:#3c49bc; text-transform:uppercase; letter-spacing:.14em; font-size:11px; font-weight:750; }
      .hero h1 { color:#181e45 !important; font-size:clamp(25px,3vw,39px) !important; line-height:1.2; margin:13px 0 8px; padding:0; letter-spacing:-.04em; }
      .hero p { color:#4f597d; font-size:16px; margin:0; }
      .hero-art { flex:0 0 210px; position:relative; z-index:1; }
      .hero-art svg { width:100%; height:auto; display:block; }
      h1,h2,h3,[data-testid="stHeading"] h1,[data-testid="stHeading"] h2,[data-testid="stHeading"] h3 { color:var(--ink) !important; letter-spacing:-.035em; }
      [data-testid="stTabs"] [data-baseweb="tab-list"] { gap:20px; }
      [data-testid="stTabs"] [data-baseweb="tab"] { padding:14px 10px; font-weight:600; color:#4b5273; }
      [data-testid="stTabs"] [aria-selected="true"] { color:#3443df !important; }
      [data-testid="stTabs"] [data-baseweb="tab-highlight"] { background:#3849e8; height:3px; border-radius:5px; }
      .section-note { color:var(--muted); font-size:14px; margin:0 0 13px; }
      .section-title { display:flex; align-items:center; gap:10px; color:var(--ink); font-size:25px; font-weight:750; letter-spacing:-.035em; margin:4px 0; }
      .section-title .icon-tile { width:40px; height:40px; flex-shrink:0; }
      .panel-title { display:flex; align-items:center; gap:10px; color:var(--ink); font-size:20px; font-weight:730; letter-spacing:-.025em; margin-bottom:10px; }
      .icon-tile { width:39px; height:39px; display:grid; place-items:center; border-radius:10px; color:#4557e8; background:#e9ecff; }
      .icon-tile svg { width:22px; height:22px; }
      .kpi { display:flex; align-items:flex-start; gap:12px; position:relative; overflow:hidden; background:#fff; border:1px solid var(--line); border-radius:16px; min-height:110px; padding:16px; box-shadow:0 8px 18px #23296b09; }
      .kpi::after { content:''; position:absolute; right:-22px; bottom:-44px; width:155px; height:76px; border-radius:50%; transform:rotate(-13deg); background:linear-gradient(90deg,#cdd9ff44,#b5c5ff90); pointer-events:none; }
      .kpi-copy { min-width:0; position:relative; z-index:1; }
      .kpi-label { color:#566080; font-size:13px; margin-bottom:5px; }
      .kpi-value { font-size:clamp(19px,2.1vw,31px); line-height:1.2; color:#151a3d; font-weight:760; letter-spacing:-.045em; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
      .kpi-revenue .kpi-value { font-size:clamp(16px,1.7vw,25px); }
      .kpi-unit { font-size:11px; color:var(--muted); margin-top:3px; }
      [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"][style*="border"] { border-radius:17px !important; }
      [data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
      .atlas-table { width:100%; border-collapse:separate; border-spacing:0; overflow:hidden; border:1px solid #e1e4f2; border-radius:12px; font-size:13px; color:var(--ink); }
      .atlas-table th { text-align:left; padding:12px 10px; background:#ebedfa; color:#434c76; font-size:10px; letter-spacing:.07em; text-transform:uppercase; }
      .atlas-table td { padding:12px 10px; border-top:1px solid #e6e8f4; background:#fff; }
      .atlas-table tr:nth-child(even) td { background:#f6f7fd; }
      .atlas-table td:not(:first-child), .atlas-table th:not(:first-child) { text-align:right; }
      .stButton>button, .stFormSubmitButton>button { border-radius:10px; font-weight:650; }
      .stFormSubmitButton>button { background:#3849e8; color:white; border:0; }
      .stFormSubmitButton>button:hover { background:#2939c7; color:white; }
      div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { border-radius:10px; }
      .footer { color:#747d99; border-top:1px solid var(--line); padding-top:16px; margin-top:24px; font-size:12px; }
      @media(max-width:1100px) { .block-container { padding-left:1.25rem; padding-right:1.25rem; } .kpi { padding:12px; gap:7px; } .kpi .icon-tile { width:30px; height:30px; } .hero-art { flex-basis:150px; } }
      @media(max-width:700px) { .hero { padding:20px; } .hero-art { display:none; } .kpi-value { font-size:24px; } }

      [data-testid="stSidebar"] [role="radiogroup"] { gap:5px; }
      [data-testid="stSidebar"] [role="radiogroup"] label { border:1px solid transparent; padding:9px 11px; border-radius:10px; width:100%; }
      [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background:#777fe047; border-color:#a3aaff55; }
      [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#ffffff13; }
      .catalog-banner { background:linear-gradient(110deg,#fff,#e8edff 70%,#c9d5ff); border:1px solid #fff; border-radius:22px; padding:27px 30px; margin-bottom:8px; box-shadow:0 10px 28px #202a7010; display:flex; align-items:center; justify-content:space-between; gap:20px; }
      .catalog-banner h1 { font-size:clamp(26px,3vw,39px); padding:0; margin:8px 0; }
      .catalog-banner p { color:#566080; margin:0; }
      .catalog-banner .eyebrow { color:#3c49bc; font-size:11px; font-weight:750; letter-spacing:.14em; }
      .catalog-banner .icon-tile { width:78px; height:78px; flex-shrink:0; background:#ffffffb0; }
      .catalog-banner .icon-tile svg { width:40px; height:40px; }
      .product-art { height:134px; border-radius:12px; background:linear-gradient(145deg,#f4f5ff,#e5eaff); display:grid; place-items:center; position:relative; overflow:hidden; color:#4859cf; }
      .product-art::after { content:''; width:120px; height:120px; background:#b8c5ff44; border-radius:50%; position:absolute; right:-25px; bottom:-45px; }
      .product-art svg { width:76px; height:76px; position:relative; z-index:1; filter:drop-shadow(0 6px 6px #4557e820); }
      .product-info { padding:12px 2px 4px; }
      .product-category { font-size:10px; color:#4d59bb; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }
      .product-name { color:#171d40; font-size:17px; line-height:1.35; font-weight:750; margin:7px 0; min-height:46px; overflow-wrap:anywhere; }
      .product-brand { color:#626b89; font-size:12px; min-height:20px; }
      .product-bottom { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin:10px 0 3px; }
      .product-price { color:#2639c9; font-size:21px; font-weight:750; letter-spacing:-.035em; overflow-wrap:anywhere; }
      .product-price small { font-size:11px; font-weight:500; color:#626b89; }
      .stock-pill { border-radius:20px; padding:4px 8px; font-size:11px; font-weight:650; color:#126349; background:#e2f6ed; }
      .stock-pill.out { color:#a54337; background:#fce9e6; }
      .result-count { font-size:16px; color:#171d40; font-weight:700; padding:4px 0; }
      @media(max-width:700px) { .catalog-banner { padding:18px; } .catalog-banner .icon-tile { display:none; } }
    </style>
    """,
    unsafe_allow_html=True,
)


def http_session():
    # Keep one HTTP connection pool per browser session across Streamlit reruns.
    if "atlas_http_session" not in st.session_state:
        st.session_state["atlas_http_session"] = requests.Session()
    return st.session_state["atlas_http_session"]


def fetch_json(base_url, path, params, session):
    response = session.get(f"{base_url}{path}", params=params, timeout=5)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60, max_entries=256, show_spinner=False)
def cached_get(base_url, path, params, _session):
    return fetch_json(base_url, path, params, _session)


@st.cache_data(ttl=10, max_entries=32, show_spinner=False)
def cached_health(base_url, _session):
    return fetch_json(base_url, "/health", {}, _session)


def api_get(path, **params):
    # Include URL and all query parameters in the cache key.
    params = {key: value for key, value in sorted(params.items()) if value is not None}
    try:
        if path == "/health":
            return cached_health(API_URL, http_session())
        return cached_get(API_URL, path, params, http_session())
    except requests.RequestException as exc:
        # Exceptions are not cached; subsequent calls can recover.
        st.error(f"Impossible de joindre l’API ({API_URL}). Vérifie que FastAPI est démarré. Détail : {exc}")
        return None


def clear_read_cache():
    cached_get.clear()
    cached_health.clear()


def api_write(method, path, payload=None):
    try:
        response = http_session().request(method, f"{API_URL}{path}", json=payload, timeout=8)
        if response.status_code == 409:
            st.warning(response.json().get("detail", "Opération refusée pour préserver les références."))
            return None
        response.raise_for_status()
        clear_read_cache()
        return response.json() if response.content else {}
    except requests.HTTPError as exc:
        detail = exc.response.json().get("detail", "Vérifie les champs saisis.")
        st.error(f"Opération refusée : {detail}")
        return None
    except requests.RequestException as exc:
        st.error(f"API inaccessible : {exc}")
        return None


# Decorative icons are inline SVG: no external images or icon packages needed.
ICONS = {
    "bag": '<path d="M5 8h14l2 13H3L5 8Z"/><path d="M9 9V6a3 3 0 0 1 6 0v3"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5M3 16l9 5 9-5"/>',
    "cart": '<path d="M2 3h3l3 12h11l3-9H6"/><circle cx="9" cy="20" r="1"/><circle cx="19" cy="20" r="1"/>',
    "coins": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v5c0 4 16 4 16 0V5M4 10v5c0 4 16 4 16 0v-5M4 15v4c0 4 16 4 16 0v-4"/>',
    "chart": '<path d="M4 20V13m5 7V8m5 12V4m5 16V10" stroke-width="3"/>',
    "trend": '<path d="m3 17 6-6 4 4 8-9M15 6h6v6"/>',
    "trophy": '<path d="M8 3h8v6a4 4 0 0 1-8 0V3ZM8 5H4v3a4 4 0 0 0 4 4m8-7h4v3a4 4 0 0 1-4 4M12 13v5m-5 3h10m-7-3h4"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'
}


def icon(name):
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'


def metric(label, value, symbol, unit=""):
    revenue_class = " kpi-revenue" if unit else ""
    st.markdown(f'<div class="kpi{revenue_class}"><div class="icon-tile">{icon(symbol)}</div><div class="kpi-copy"><div class="kpi-label">{escape(label)}</div><div class="kpi-value">{escape(str(value))}</div><div class="kpi-unit">{escape(unit)}</div></div></div>', unsafe_allow_html=True)


def section_title(label, symbol, panel=False):
    css_class = "panel-title" if panel else "section-title"
    st.markdown(f'<div class="{css_class}"><div class="icon-tile">{icon(symbol)}</div>{escape(label)}</div>', unsafe_allow_html=True)


def fmt_number(value):
    return f"{value:,.0f}".replace(",", "\u202f")


with st.sidebar:
    st.markdown('''<div class="atlas-brand"><svg width="42" height="46" viewBox="0 0 44 46" aria-hidden="true"><path d="M22 2 43 40H32L22 21 11 40H0Z" fill="white"/><path d="m22 27 8 13H14Z" fill="#8598ff"/></svg><div><strong>ATLAS</strong><small>E-COMMERCE ANALYTICS</small></div></div><div class="nav-label">ESPACE DE TRAVAIL</div>''', unsafe_allow_html=True)
    page_view = st.radio("Navigation", ["Explorer les produits", "Dashboard", "Gestion des produits", "Commandes"], key="atlas_navigation", label_visibility="collapsed")
    st.markdown('<div class="nav-label">CONNEXION AUX DONNÉES</div>', unsafe_allow_html=True)
    API_URL = st.text_input("URL de l’API", value=API_URL, key="atlas_api_url").strip().rstrip("/")
    st.button("Actualiser les données", on_click=clear_read_cache, use_container_width=True)
    health = api_get("/health")
    api_ok = bool(health and health.get("api") == "ok")
    db_ok = bool(health and health.get("mongodb") == "ok")
    status_rows = ""
    for ok, label in [(api_ok, "API"), (db_ok, "MongoDB")]:
        status_rows += f'<div class="status-row"><span class="status-dot{ "" if ok else " status-off"}">{"✓" if ok else "!"}</span>{label} {"connectée" if ok and label == "API" else "connecté" if ok else "non confirmé"}</div>'
    st.markdown(f'<div class="side-status">{status_rows}</div>', unsafe_allow_html=True)
    if health:
        st.caption(f"Base : {health.get('database', 'ecommerce_db')}")
    st.markdown('<div class="side-footer"><b>Projet universitaire</b><br>MongoDB + FastAPI<br><small>Données synthétiques</small></div>', unsafe_allow_html=True)

if page_view == "Dashboard":
    st.markdown('''
    <div class="hero"><div class="hero-copy">
      <div class="eyebrow">E-commerce · Recherche &amp; intelligence commerciale</div>
      <h1>Votre catalogue, en un coup d’œil.</h1>
      <p>Explorez les produits et suivez les ventes réalisées dans un seul espace.</p>
    </div><div class="hero-art" aria-hidden="true">
    <svg viewBox="0 0 240 150" xmlns="http://www.w3.org/2000/svg">
    <defs><linearGradient id="atlasBlue" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#899eff"/><stop offset="1" stop-color="#4054d9"/></linearGradient></defs>
    <g transform="translate(105 10) rotate(5 58 48)"><rect x="4" y="7" width="116" height="91" rx="14" fill="#758be3" opacity=".27"/><rect width="116" height="91" rx="14" fill="#fff" stroke="#e4e9ff"/><rect x="18" y="50" width="15" height="24" rx="4" fill="#b9c6ff"/><rect x="39" y="37" width="15" height="37" rx="4" fill="#96a8ff"/><rect x="60" y="23" width="15" height="51" rx="4" fill="#748bf7"/><rect x="81" y="12" width="15" height="62" rx="4" fill="#5067e6"/></g>
    <g transform="translate(23 48) rotate(9 50 43)"><rect x="5" y="8" width="100" height="84" rx="16" fill="#657ce3" opacity=".3"/><rect width="100" height="84" rx="16" fill="url(#atlasBlue)" stroke="#e5ecff" stroke-width="2"/><g fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 22h9l8 32h36l8-24H32"/><circle cx="43" cy="66" r="3"/><circle cx="69" cy="66" r="3"/></g></g>
    </svg></div></div>
    ''', unsafe_allow_html=True)

if page_view == "Dashboard":
    section_title("Performance du catalogue", "chart")
    st.markdown('<div class="section-note">Les indicateurs de vente incluent uniquement les commandes livrées.</div>', unsafe_allow_html=True)
    summary = api_get("/stats/dashboard")
    if summary:
        revenue_rows = summary.get("revenue") or []
        revenue = revenue_rows[0] if revenue_rows else {"revenue": 0}
        a, b, c, d = st.columns(4)
        with a:
            metric("Produits", fmt_number(summary["products"]), "bag")
        with b:
            metric("Catégories", fmt_number(summary["categories"]), "layers")
        with c:
            metric("Commandes", fmt_number(summary["orders"]), "cart")
        with d:
            metric("Chiffre d’affaires", fmt_number(revenue.get("revenue", 0)), "coins", "Dh.")

        left, right = st.columns([1.2, 1])
        with left:
            with st.container(border=True):
                section_title("Évolution mensuelle", "trend", panel=True)
                monthly = api_get("/stats/monthly")
                if monthly:
                    frame = pd.DataFrame(monthly).set_index("month").sort_index()
                    st.area_chart(frame[["revenue"]], color="#4757ed", height=280, use_container_width=True)
                else:
                    st.info("Pas encore de ventes livrées à afficher.")
        with right:
            with st.container(border=True):
                section_title("Produits les plus vendus", "trophy", panel=True)
                popular = api_get("/stats/best-sellers", limit=5)
                if popular:
                    rows = "".join(f'<tr><td>{escape(str(item.get("name", "Produit indisponible")))}</td><td>{fmt_number(item.get("units_sold", 0))}</td><td>{fmt_number(item.get("revenue", 0))}</td></tr>' for item in popular)
                    st.markdown(f'<table class="atlas-table"><thead><tr><th>Produit</th><th>Unités vendues</th><th>CA (Dh.)</th></tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)
                else:
                    st.info("Aucune ligne de vente livrée.")

PRODUCT_ICONS = {
    "laptop": '<rect x="4" y="3" width="16" height="13" rx="2"/><path d="M2 19h20l-2 2H4z"/><path d="M8 12l3-3 2 2 3-3"/>',
    "keyboard": '<rect x="2" y="6" width="20" height="13" rx="2"/><path d="M5 10h1m3 0h1m3 0h1m3 0h2M5 13h1m3 0h1m3 0h1m3 0h2M7 16h10"/>',
    "mouse": '<rect x="6" y="2" width="12" height="20" rx="6"/><path d="M12 2v8M6 10h12"/>',
    "screen": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M12 17v4m-5 0h10"/>',
    "drive": '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="10" r="4"/><path d="m12 10 4 5M8 18h1m3 0h1"/>',
    "headphones": '<path d="M3 14v-3a9 9 0 0 1 18 0v3"/><rect x="3" y="12" width="5" height="8" rx="2"/><rect x="16" y="12" width="5" height="8" rx="2"/>',
    "phone": '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M10 5h4m-3 14h2"/>',
    "charger": '<rect x="7" y="8" width="10" height="12" rx="3"/><path d="M10 8V3m4 5V3m-2 17v2m1-11-3 4h4l-3 3"/>',
    "battery": '<rect x="5" y="4" width="14" height="18" rx="3"/><path d="M10 4V2h4v2m-1 4-4 6h5l-3 4"/>',
    "coffee": '<path d="M4 3h13v18H4zM7 7h7m-3 3v3m-4 2h7v5H7zM17 7h3v8h-3"/>',
    "vacuum": '<path d="M7 4h4l6 11m-9 5h11l2 2H6zM8 4 5 7l6 11"/>',
    "blender": '<path d="M7 3h10l-2 11H9L7 3Zm2 11h6l3 7H6l3-7Zm8-9h3v5h-4M9 1h6m-4 17h2"/>',
    "lamp": '<path d="M8 3h8l4 10H4L8 3Zm4 10v8m-5 0h10"/>',
    "kettle": '<path d="M7 8h10l2 13H5L7 8Zm2 0V5h6v3M17 10h4v7h-3M7 9 3 6l2 8"/>',
    "box": '<path d="m12 3 9 5v9l-9 5-9-5V8l9-5Zm0 10 9-5m-9 5L3 8m9 5v9M7.5 5.5l9 5"/>',
}


def product_icon(product_name):
    normalized = unicodedata.normalize("NFKD", str(product_name).lower())
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    for prefix, symbol in [("ordinateur", "laptop"), ("clavier", "keyboard"), ("souris", "mouse"), ("ecran", "screen"), ("disque", "drive"), ("casque", "headphones"), ("smartphone", "phone"), ("chargeur", "charger"), ("coque", "phone"), ("ecouteurs", "headphones"), ("batterie", "battery"), ("cafetiere", "coffee"), ("aspirateur", "vacuum"), ("mixeur", "blender"), ("lampe", "lamp"), ("bouilloire", "kettle")]:
        if normalized.startswith(prefix):
            return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{PRODUCT_ICONS[symbol]}</svg>'
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{PRODUCT_ICONS["box"]}</svg>'


def display_price(value):
    return f"{float(value):,.2f}".replace(",", "\u202f").replace(".", ",")


ATTRIBUTE_LABELS = {"brand": "Marque", "color": "Couleur", "ram_gb": "RAM (Go)", "storage_gb": "Stockage (Go)", "processor": "Processeur", "battery_mah": "Batterie (mAh)", "screen_inches": "Écran (pouces)", "switch_type": "Type de switch", "rgb": "Éclairage RGB", "power_w": "Puissance (W)", "capacity_l": "Capacité (L)", "connector": "Connecteur", "resolution": "Résolution"}


def render_product_card(item, category_names):
    name = str(item.get("name", "Produit"))
    category = category_names.get(item.get("category_id"), "Non classé")
    attrs = item.get("attributes") or {}
    brand = attrs.get("brand") or "Non renseignée"
    stock = item.get("stock", 0)
    availability = f"{stock} en stock" if stock > 0 else "Rupture de stock"
    price = display_price(item.get("price", 0))
    with st.container(border=True):
        st.markdown(f'<div class="product-art">{product_icon(name)}</div><div class="product-info"><div class="product-category">{escape(str(category))}</div><div class="product-name">{escape(name)}</div><div class="product-brand">Marque : {escape(str(brand))}</div><div class="product-bottom"><span class="product-price">{price} <small>Dh.</small></span><span class="stock-pill{ " out" if stock <= 0 else ""}">{escape(availability)}</span></div></div>', unsafe_allow_html=True)
        with st.expander("Voir les caractéristiques"):
            st.write(item.get("description") or "Aucune description renseignée.")
            lines = []
            for key, value in attrs.items():
                label = ATTRIBUTE_LABELS.get(key, key.replace("_", " ").capitalize())
                value = ("Oui" if value else "Non") if isinstance(value, bool) else str(value)
                lines.append(f"{label} : {value}")
            if not lines:
                lines.append("Aucune caractéristique supplémentaire.")
            if item.get("tags"):
                lines.append("Mots-clés : " + ", ".join(map(str, item["tags"])))
            lines.append(f"Référence : {item.get('_id', '—')}")
            # One text element instead of one Streamlit element per attribute.
            st.text("\n".join(lines))


def reset_catalog():
    for key, value in {"catalog_text": "", "catalog_category": "Toutes les catégories", "catalog_min": None, "catalog_max": None, "catalog_size": 12, "product_page": 1}.items():
        st.session_state[key] = value


def set_product_page(page):
    st.session_state.product_page = page


def render_catalog():
    st.markdown(f'<div class="catalog-banner"><div><div class="eyebrow">ATLAS · CATALOGUE</div><h1>Explorez le catalogue</h1><p>Recherchez, filtrez et consultez les caractéristiques de chaque produit.</p></div><div class="icon-tile">{icon("bag")}</div></div>', unsafe_allow_html=True)
    categories = api_get("/categories")
    if categories is None:
        return
    category_labels = {"Toutes les catégories": None}
    category_labels.update({item["name"]: item["_id"] for item in categories})
    category_names = {item["_id"]: item["name"] for item in categories}
    if st.session_state.get("catalog_category") not in category_labels:
        st.session_state.catalog_category = "Toutes les catégories"
    with st.form("catalog_search"):
        section_title("Recherche et filtres", "grid", panel=True)
        text = st.text_input("Mot-clé", key="catalog_text", placeholder="Ex. clavier, smartphone, Nova…")
        c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1])
        category = c1.selectbox("Catégorie", list(category_labels), key="catalog_category")
        min_price = c2.number_input("Prix min. (Dh.)", min_value=0.0, value=None, step=100.0, key="catalog_min", placeholder="Sans minimum")
        max_price = c3.number_input("Prix max. (Dh.)", min_value=0.0, value=None, step=100.0, key="catalog_max", placeholder="Sans maximum")
        page_size = c4.selectbox("Produits par page", [12, 24, 48], key="catalog_size")
        left, right, _ = st.columns([1.2, 1, 2])
        submitted = left.form_submit_button("Rechercher", use_container_width=True)
        reset = right.form_submit_button("Réinitialiser", on_click=reset_catalog, use_container_width=True)
    if submitted or reset:
        st.session_state.product_page = 1
    if min_price is not None and max_price is not None and min_price > max_price:
        st.warning("Le prix minimum doit être inférieur ou égal au prix maximum.")
        return
    params = {"text": text.strip() or None, "category_id": category_labels[category], "min_price": min_price, "max_price": max_price, "page_size": page_size}
    page = st.session_state.get("product_page", 1)
    result = api_get("/products", page=page, **params)
    if result is None:
        return
    total = result["total"]
    pages = max(1, ceil(total / page_size))
    if page > pages:
        page = pages
        st.session_state.product_page = page
        result = api_get("/products", page=page, **params)
        if result is None:
            return
        total = result["total"]
        pages = max(1, ceil(total / page_size))
    st.markdown(f'<div class="result-count">{fmt_number(total)} produit(s) trouvé(s)</div>', unsafe_allow_html=True)
    if not result["items"]:
        st.info("Aucun produit ne correspond à ces critères. Essayez de modifier les filtres.")
        return
    st.caption(f"Résultats {(page - 1) * page_size + 1}–{min(page * page_size, total)} sur {total} · Illustrations génériques des types de produits")
    for offset in range(0, len(result["items"]), 3):
        cols = st.columns(3)
        for col, item in zip(cols, result["items"][offset:offset+3]):
            with col:
                render_product_card(item, category_names)
    prev, current, nxt = st.columns([1, 2, 1])
    prev.button("← Précédent", disabled=page <= 1, key="catalog_prev", use_container_width=True,
                on_click=set_product_page, args=(page - 1,))
    current.markdown(f'<div style="text-align:center;padding:8px;color:#626b89">Page {page} / {pages}</div>', unsafe_allow_html=True)
    nxt.button("Suivant →", disabled=page >= pages, key="catalog_next", use_container_width=True,
               on_click=set_product_page, args=(page + 1,))


if page_view == "Explorer les produits":
    render_catalog()

if page_view == "Commandes":
    st.subheader("Suivi des commandes")
    st.markdown('<div class="section-note">Consultez les commandes synthétiques et filtrez par statut.</div>', unsafe_allow_html=True)
    status = st.selectbox("Statut de commande", ["Tous", "delivered", "pending", "cancelled"],
                          format_func=lambda value: {"Tous": "Tous les statuts", "delivered": "Livrée", "pending": "En attente", "cancelled": "Annulée"}[value])
    orders = api_get("/orders", status=None if status == "Tous" else status, page=1, page_size=25)
    if orders:
        st.caption(f"{orders['total']} commande(s)")
        if orders["items"]:
            table = [{"Numéro": item.get("order_number"), "Statut": item.get("status"),
                      "Total": item.get("total"), "Date": item.get("created_at"), "Articles": len(item.get("items", []))}
                     for item in orders["items"]]
            st.dataframe(pd.DataFrame(table), hide_index=True, use_container_width=True)
        else:
            st.info("Aucune commande pour ce statut.")

if page_view == "Gestion des produits":
    st.subheader("Gestion du catalogue")
    st.markdown('<div class="section-note">Créez ou modifiez un produit. Une suppression reste refusée lorsqu’une commande le référence.</div>', unsafe_allow_html=True)
    category_data = api_get("/categories") or []
    category_choices = {f"{item['name']}": item["_id"] for item in category_data}
    products_page = api_get("/products", page=1, page_size=100) or {"items": []}
    products_by_label = {f"{item['name']} · {item['_id']}": item for item in products_page.get("items", [])}
    if not category_choices:
        st.info("Ajoute d’abord une catégorie dans MongoDB pour créer un produit.")
    else:
        create_col, edit_col = st.columns(2)
        with create_col:
            st.markdown("### Ajouter un produit")
            with st.form("create_product_form"):
                new_name = st.text_input("Nom du produit")
                new_category = st.selectbox("Catégorie", list(category_choices))
                new_description = st.text_area("Description")
                new_price = st.number_input("Prix (Dh.)", min_value=1, value=500, step=50)
                new_stock = st.number_input("Stock", min_value=0, value=10, step=1)
                create_clicked = st.form_submit_button("Créer le produit", use_container_width=True)
            if create_clicked:
                if len(new_name.strip()) < 2:
                    st.warning("Le nom doit contenir au moins deux caractères.")
                else:
                    created = api_write("POST", "/products", {"name": new_name.strip(),
                                        "category_id": category_choices[new_category], "description": new_description,
                                        "price": new_price, "stock": new_stock})
                    if created:
                        st.success(f"Produit créé : {created['id']}")
        with edit_col:
            st.markdown("### Modifier ou supprimer")
            if products_by_label:
                selected_label = st.selectbox("Produit existant", list(products_by_label))
                selected_product = products_by_label[selected_label]
                with st.form("update_product_form"):
                    edit_name = st.text_input("Nom", value=selected_product.get("name", ""))
                    current_category_id = selected_product.get("category_id")
                    category_labels_by_id = {value: label for label, value in category_choices.items()}
                    edit_category = st.selectbox("Catégorie du produit", list(category_choices),
                                                 index=max(0, list(category_choices).index(category_labels_by_id[current_category_id]))
                                                 if current_category_id in category_labels_by_id else 0)
                    edit_description = st.text_area("Description du produit", value=selected_product.get("description", ""))
                    edit_price = st.number_input("Nouveau prix (Dh.)", min_value=1,
                                                 value=max(1, int(selected_product.get("price", 1))), step=50)
                    edit_stock = st.number_input("Nouveau stock", min_value=0,
                                                value=max(0, int(selected_product.get("stock", 0))), step=1)
                    update_clicked = st.form_submit_button("Enregistrer les changements", use_container_width=True)
                if update_clicked:
                    updated = api_write("PUT", f"/products/{selected_product['_id']}",
                                        {"name": edit_name.strip(), "category_id": category_choices[edit_category],
                                         "description": edit_description, "price": edit_price, "stock": edit_stock})
                    if updated:
                        st.success("Produit mis à jour.")
                delete_confirm = st.checkbox("Je confirme la suppression définitive", key="confirm_delete_selected")
                if st.button("Supprimer ce produit", key="delete_selected_product", disabled=not delete_confirm):
                    deleted = api_write("DELETE", f"/products/{selected_product['_id']}")
                    if deleted is not None:
                        st.success("Produit supprimé.")
            else:
                st.info("Aucun produit à modifier.")

st.markdown('<div class="footer">Atlas · Moteur de recherche et d’analyse de catalogues e-commerce · Données synthétiques</div>', unsafe_allow_html=True)
