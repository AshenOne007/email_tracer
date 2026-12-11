import html
import os
import tempfile

import streamlit as st
from streamlit_folium import st_folium

from src.auth_checker import check_email_auth
from src.geo_scorer import calculate_risk_score, geolocate_hops
from src.map_builder import build_route_map
from src.parser import parse_header

st.set_page_config(
    page_title="Email Routing Forensics Tracer",
    page_icon="▪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Monochrome Theme + Subtle Live Wallpaper CSS ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');

    :root {
        --bg: #070709;
        --glass: rgba(17, 17, 21, 0.72);
        --glass-strong: rgba(20, 20, 25, 0.86);
        --border: rgba(255, 255, 255, 0.08);
        --border-hover: rgba(255, 255, 255, 0.22);
        --text: #F4F4F5;
        --subtle: #A1A1AA;
        --muted: #71717A;
        --warn: #D4A373;
        --danger: #C94A4A;
        --danger-soft: #E07A7A;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--text);
    }

/* Live Monochrome Wallpaper Canvas */
    .stApp {
        background-color: #09090B;
        background-image:
            radial-gradient(circle at 20% 25%, rgba(255, 255, 255, 0.11) 0%, transparent 45%),
            radial-gradient(circle at 80% 75%, rgba(180, 185, 200, 0.10) 0%, transparent 45%),
            linear-gradient(rgba(255, 255, 255, 0.05) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255, 255, 255, 0.05) 1px, transparent 1px);
        background-size: 160% 160%, 160% 160%, 44px 44px, 44px 44px;
        animation: liveWallpaper 20s ease-in-out infinite alternate;
    }

    @keyframes liveWallpaper {
        0% {
            background-position: 0% 0%, 100% 100%, 0px 0px, 0px 0px;
        }
        50% {
            background-position: 80% 35%, 20% 65%, 22px 22px, 22px 22px;
        }
        100% {
            background-position: 100% 80%, 0% 20%, 44px 44px, 44px 44px;
        }
    }

    /* Main Content Spacing */
    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1220px !important;
    }

    /* Hide default Streamlit clutter (keep sidebar toggle intact) */
    #MainMenu, footer, [data-testid="stDecoration"] {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Frosted Dark Sidebar */
    section[data-testid="stSidebar"] {
        background: rgba(10, 10, 13, 0.84) !important;
        backdrop-filter: blur(14px);
        border-right: 1px solid var(--border);
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 2rem !important;
    }

    /* Typography */
    .label-xs {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: var(--muted);
    }

    /* Landing Hero */
    .hero-wrap {
        text-align: center;
        padding: 3.2rem 1rem 1.8rem 1rem;
    }
    .hero-tag {
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        color: var(--subtle);
        border: 1px solid var(--border);
        background: var(--glass);
        padding: 5px 12px;
        border-radius: 999px;
        margin-bottom: 18px;
    }
    .hero-title {
        font-size: 2.35rem;
        font-weight: 600;
        letter-spacing: -0.03em;
        color: var(--text);
        margin: 0 0 10px 0;
        line-height: 1.15;
    }
    .hero-sub {
        font-size: 0.98rem;
        color: var(--subtle);
        max-width: 560px;
        margin: 0 auto;
        line-height: 1.6;
    }

    /* Styled Centered Dropzone */
    [data-testid="stFileUploaderDropzone"] {
        background: var(--glass) !important;
        backdrop-filter: blur(14px);
        border: 1px dashed rgba(255, 255, 255, 0.22) !important;
        border-radius: 12px !important;
        padding: 2.2rem 1.5rem !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        gap: 10px !important;
        transition: border-color 0.2s ease, background-color 0.2s ease;
    }
    [data-testid="stFileUploaderDropzone"] > div,
    [data-testid="stFileUploaderDropzoneInstructions"] {
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        margin: 0 auto !important;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: rgba(255, 255, 255, 0.45) !important;
        background: rgba(24, 24, 30, 0.82) !important;
    }

    /* Clean left-aligned sidebar sample buttons */
    section[data-testid="stSidebar"] div.stButton > button {
        justify-content: flex-start !important;
        text-align: left !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        padding: 0.65rem 0.95rem !important;
    }

    /* Frosted Cards */
    .panel-card {
        background: var(--glass);
        backdrop-filter: blur(12px);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 18px 20px;
        height: 100%;
    }
    .panel-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 14px;
    }

    /* Risk Score Meter */
    .score-num {
        font-family: 'JetBrains Mono', monospace;
        font-size: 40px;
        font-weight: 600;
        line-height: 1;
        letter-spacing: -0.03em;
    }
    .score-denom {
        font-family: 'JetBrains Mono', monospace;
        font-size: 15px;
        color: var(--muted);
        margin-left: 4px;
    }
    .meter-track {
        width: 100%;
        height: 6px;
        background: rgba(255, 255, 255, 0.08);
        border-radius: 3px;
        overflow: hidden;
        margin: 14px 0 10px 0;
    }
    .meter-fill {
        height: 100%;
        border-radius: 3px;
    }

    /* Muted Status Pills */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 500;
        letter-spacing: 0.08em;
        padding: 3px 9px;
        border-radius: 4px;
        text-transform: uppercase;
        border: 1px solid var(--border);
        background: rgba(255, 255, 255, 0.04);
        color: #E4E4E7;
    }
    .pill-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
    }
    .pill-low .pill-dot { background: #E4E4E7; }
    .pill-med { border-color: rgba(212, 163, 115, 0.35); color: #D4A373; background: rgba(212, 163, 115, 0.08); }
    .pill-med .pill-dot { background: #D4A373; }
    .pill-high { border-color: rgba(201, 74, 74, 0.4); color: #E07A7A; background: rgba(201, 74, 74, 0.1); }
    .pill-high .pill-dot { background: #C94A4A; }

    /* Rows & Lists */
    .meta-row {
        display: flex;
        flex-direction: column;
        gap: 2px;
        padding: 8px 0;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }
    .meta-row:last-child { border-bottom: none; padding-bottom: 0; }
    .meta-val {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12.5px;
        color: var(--text);
        word-break: break-word;
    }

    .auth-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 9px 0;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }
    .auth-row:last-child { border-bottom: none; }
    .auth-name {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: var(--subtle);
    }

    .signal-row {
        background: var(--glass);
        border: 1px solid var(--border);
        border-radius: 7px;
        padding: 11px 14px;
        margin-bottom: 8px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12.5px;
        color: #E4E4E7;
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .dns-box {
        background: rgba(7, 7, 9, 0.75);
        border: 1px solid var(--border);
        border-radius: 6px;
        padding: 10px 12px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: #D4D4D8;
        word-break: break-all;
        margin: 6px 0 14px 0;
    }

    /* Hop Cards */
    .hop-card {
        background: var(--glass);
        backdrop-filter: blur(10px);
        border: 1px solid var(--border);
        border-left: 2px solid #52525B;
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .hop-origin { border-left-color: #F4F4F5; }
    .hop-final { border-left-color: #C94A4A; }
    .hop-ip {
        font-family: 'JetBrains Mono', monospace;
        font-size: 14px;
        font-weight: 600;
        color: var(--text);
        margin: 4px 0 2px 0;
    }
    .hop-sub {
        font-size: 12.5px;
        color: var(--subtle);
    }
    .hop-coords {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        color: var(--muted);
        margin-top: 5px;
    }

    /* Buttons & Tabs */
    div.stButton > button {
        background: var(--glass) !important;
        color: var(--text) !important;
        border: 1px solid var(--border) !important;
        border-radius: 7px !important;
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 12px !important;
        padding: 0.55rem 0.9rem !important;
        transition: border-color 0.18s ease, background-color 0.18s ease !important;
    }
    div.stButton > button:hover {
        border-color: var(--border-hover) !important;
        background: var(--glass-strong) !important;
    }
    [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid var(--border);
    }
    button[data-baseweb="tab"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 12px !important;
        letter-spacing: 0.08em !important;
        color: var(--muted) !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--text) !important;
    }
    [data-baseweb="tab-highlight"] {
        background-color: #F4F4F5 !important;
    }
    iframe {
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- Helpers ---
def esc(val, fallback="—"):
    if val is None or str(val).strip() == "":
        return fallback
    return html.escape(str(val))


def get_header(headers, key):
    for k, v in headers.items():
        if k.lower() == key.lower():
            return v
    return "—"


def pill_html(text, variant="low"):
    cls = {"low": "pill-low", "med": "pill-med", "high": "pill-high"}.get(variant, "pill-low")
    return f'<span class="pill {cls}"><span class="pill-dot"></span>{esc(text)}</span>'


def auth_variant(val):
    v = str(val).lower()
    if v == "pass":
        return "low"
    if v in ("fail", "softfail", "temperror", "permerror"):
        return "high"
    return "med"


@st.cache_data(show_spinner=False)
def analyze_email(file_bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".eml") as tmp:
        tmp.write(file_bytes)
        temp_path = tmp.name

    try:
        headers = parse_header(temp_path)
        auth = check_email_auth(temp_path)
        hops = geolocate_hops(temp_path)
        risk = calculate_risk_score(temp_path)
        return headers, auth, hops, risk
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


# --- Session State Setup ---
if "upload_key" not in st.session_state:
    st.session_state["upload_key"] = 0

SAMPLE_CASES = [
    ("Sample 1 · Udemy", "sample1.eml (Udemy)", "samples/sample1.eml"),
    ("Sample 2 · NVIDIA (2 Hops)", "sample2.eml (NVIDIA)", "samples/sample2.eml"),
    ("Sample 3 · Spoofed Alert", "sample3.eml (Spoofed Alert)", "samples/sample3.eml"),
]

# --- Sidebar: Built-In Samples ONLY ---
with st.sidebar:
    st.markdown('<div class="label-xs" style="margin-bottom: 12px;">BUILT-IN SAMPLES</div>', unsafe_allow_html=True)
    for btn_label, display_name, path in SAMPLE_CASES:
        if os.path.exists(path):
            if st.button(btn_label, use_container_width=True):
                with open(path, "rb") as f:
                    st.session_state["email_bytes"] = f.read()
                    st.session_state["email_name"] = display_name
                st.rerun()

file_bytes = st.session_state.get("email_bytes")
file_name = st.session_state.get("email_name")

# --- FIRST PAGE: Centered Dropzone (When Nothing Is Loaded) ---
if not file_bytes:
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-tag">EMAIL ROUTING FORENSICS</div>
            <h1 class="hero-title" style="text-align: center;">Trace &amp; Verify Raw Emails</h1>
            <p class="hero-sub" style="text-align: center; max-width: 520px; margin: 0 auto;">
                Drop a raw <code>.eml</code> file below to inspect headers, verify SPF/DKIM/DMARC,
                score spoofing risk, and map server hops — or pick a sample in the sidebar.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([1, 2.2, 1])
    with center_col:
        uploaded = st.file_uploader(
            "Drop your .eml file here",
            type=["eml"],
            key=f"uploader_{st.session_state['upload_key']}",
            label_visibility="collapsed",
        )
        if uploaded is not None:
            st.session_state["email_bytes"] = uploaded.getvalue()
            st.session_state["email_name"] = uploaded.name
            st.rerun()

    st.stop()

# --- RESULTS VIEW ---
top_left, top_right = st.columns([3.5, 1])
with top_left:
    st.markdown(
        f"""
        <div style="padding-top: 6px;">
            <span class="label-xs">ANALYZING TARGET</span>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 16px; font-weight: 600; margin-top: 2px;">
                {esc(file_name)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top_right:
    if st.button("← Analyze Another", use_container_width=True):
        st.session_state.pop("email_bytes", None)
        st.session_state.pop("email_name", None)
        st.session_state["upload_key"] += 1
        st.rerun()

st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

with st.spinner("Tracing headers, checking live DNS, and mapping IP hops..."):
    headers, auth, hops, risk = analyze_email(file_bytes)

score = int(risk.get("score", 0))
level = str(risk.get("risk_level", "Low"))
reasons = risk.get("reasons", [])
auth_status = auth.get("auth_status", {})
mismatch = bool(auth.get("domain_mismatch", False))

if level.lower() == "high":
    level_variant, bar_color = "high", "#C94A4A"
    verdict_note = "Strong spoofing or phishing indicators detected."
elif level.lower() == "medium":
    level_variant, bar_color = "med", "#D4A373"
    verdict_note = "Suspicious anomalies found; verify sender carefully."
else:
    level_variant, bar_color = "low", "#E4E4E7"
    verdict_note = "No major spoofing or phishing threats detected."

# --- Summary Strip ---
c1, c2, c3 = st.columns([1.05, 1.55, 1.0])

with c1:
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-header">
                <span class="label-xs">RISK SCORE</span>
                {pill_html(f"{level} RISK", level_variant)}
            </div>
            <div>
                <span class="score-num">{score:02d}</span>
                <span class="score-denom">/ 100</span>
            </div>
            <div class="meter-track">
                <div class="meter-fill" style="width: {min(max(score, 4), 100)}%; background: {bar_color};"></div>
            </div>
            <div style="font-size: 12.5px; color: #A1A1AA; line-height: 1.45;">
                {esc(verdict_note)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-header">
                <span class="label-xs">ENVELOPE SUMMARY</span>
                <span class="label-xs">{len(hops)} PUBLIC HOP{"S" if len(hops) != 1 else ""}</span>
            </div>
            <div class="meta-row">
                <span class="label-xs">SUBJECT</span>
                <span class="meta-val">{esc(get_header(headers, "Subject"))}</span>
            </div>
            <div class="meta-row">
                <span class="label-xs">FROM</span>
                <span class="meta-val">{esc(get_header(headers, "From"))}</span>
            </div>
            <div class="meta-row">
                <span class="label-xs">RETURN-PATH</span>
                <span class="meta-val">{esc(get_header(headers, "Return-Path"))}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c3:
    spf_val = str(auth_status.get("spf", "none")).upper()
    dkim_val = str(auth_status.get("dkim", "none")).upper()
    dmarc_val = str(auth_status.get("dmarc", "none")).upper()
    align_label = "MISMATCH" if mismatch else "ALIGNED"

    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-header">
                <span class="label-xs">AUTHENTICATION</span>
            </div>
            <div class="auth-row">
                <span class="auth-name">SPF</span>
                {pill_html(spf_val, auth_variant(spf_val))}
            </div>
            <div class="auth-row">
                <span class="auth-name">DKIM</span>
                {pill_html(dkim_val, auth_variant(dkim_val))}
            </div>
            <div class="auth-row">
                <span class="auth-name">DMARC</span>
                {pill_html(dmarc_val, auth_variant(dmarc_val))}
            </div>
            <div class="auth-row">
                <span class="auth-name">DOMAIN</span>
                {pill_html(align_label, "high" if mismatch else "low")}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

# --- Clean 3-Tab Workspace ---
tab_map, tab_audit, tab_headers = st.tabs(["ROUTE MAP", "RISK & DNS", "RAW HEADERS"])

with tab_map:
    map_col, hops_col = st.columns([1.8, 1.0], gap="large")

    with map_col:
        try:
            route_map = build_route_map(hops)
        except TypeError:
            route_map = build_route_map(hops)

        st_folium(
            route_map,
            use_container_width=True,
            height=460,
            returned_objects=[],
            key=f"map_{file_name}",
        )

    with hops_col:
        st.markdown(
            f'<div class="label-xs" style="margin-bottom: 12px;">HOP PATH · ORIGIN → FINAL RELAY</div>',
            unsafe_allow_html=True,
        )
        if hops:
            for idx, hop in enumerate(hops, start=1):
                if idx == 1:
                    role, card_cls = "ORIGIN", "hop-origin"
                elif idx == len(hops):
                    role, card_cls = "FINAL RELAY", "hop-final"
                else:
                    role, card_cls = "RELAY", ""

                lat, lon = hop.get("lat"), hop.get("lon")
                coord_str = f"{lat:.4f}, {lon:.4f}" if lat is not None and lon is not None else "No coordinates"

                st.markdown(
                    f"""
                    <div class="hop-card {card_cls}">
                        <div class="label-xs">HOP {idx:02d} // {role}</div>
                        <div class="hop-ip">{esc(hop.get('ip'))}</div>
                        <div class="hop-sub">{esc(hop.get('city'))}, {esc(hop.get('country'))}</div>
                        <div class="hop-sub" style="color: #71717A; font-size: 12px;">{esc(hop.get('isp'))}</div>
                        <div class="hop-coords">{coord_str}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div class="panel-card"><span class="label-xs">NO PUBLIC IPS</span><p style="color:#A1A1AA; font-size:13px; margin-top:8px;">No public IPv4 hops were found in the Received headers.</p></div>',
                unsafe_allow_html=True,
            )

with tab_audit:
    left_col, right_col = st.columns([1.05, 1.0], gap="large")

    with left_col:
        st.markdown('<div class="label-xs" style="margin-bottom: 12px;">RISK BREAKDOWN</div>', unsafe_allow_html=True)
        if reasons:
            for idx, reason in enumerate(reasons, start=1):
                st.markdown(
                    f'<div class="signal-row"><span style="color: {bar_color}; font-weight: 600;">[{idx:02d}]</span><span>{esc(reason)}</span></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div class="signal-row"><span style="color:#E4E4E7;">[OK]</span><span>No risk flags triggered.</span></div>',
                unsafe_allow_html=True,
            )

    with right_col:
        st.markdown('<div class="label-xs" style="margin-bottom: 12px;">LIVE DNS &amp; DOMAIN ALIGNMENT</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="panel-card" style="height: auto;">
                <div class="meta-row">
                    <span class="label-xs">FROM DOMAIN</span>
                    <span class="meta-val">{esc(auth.get('from_domain'))}</span>
                </div>
                <div class="meta-row">
                    <span class="label-xs">RETURN-PATH DOMAIN</span>
                    <span class="meta-val">{esc(auth.get('return_path_domain'))}</span>
                </div>
                <div style="margin-top: 14px;">
                    <div class="label-xs">SPF TXT RECORD</div>
                    <div class="dns-box">{esc(auth.get('spf_record'), 'No live SPF record found.')}</div>
                    <div class="label-xs">DMARC TXT RECORD</div>
                    <div class="dns-box" style="margin-bottom: 0;">{esc(auth.get('dmarc_record'), 'No live DMARC record found.')}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

with tab_headers:
    rows = [{"Header": str(k), "Value": str(v)} for k, v in headers.items()]
    st.dataframe(rows, use_container_width=True, hide_index=True)