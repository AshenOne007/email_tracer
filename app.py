import os
import tempfile
import streamlit as st

from streamlit_folium import st_folium
from src.parser import parse_header
from src.auth_checker import check_email_auth
from src.geo_scorer import geolocate_hops,calculate_risk_score
from src.map_builder import build_route_map

st.set_page_config(page_title="Email Routing Forensics Tracer", page_icon="", layout="wide")

@st.cache_data(show_spinner=False)
def analyze_email(file_bytes):
  """Write raw uploaded bytes to a temporary .eml file and run all forensic modules."""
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

st.title("Email Routing Forensics & Threat Tracer")
st.caption("Upload a raw `.eml` file or load a built in sample to inspect headers, verify SPF/DKIM/DMARC, score spoofing risk and trace IP hops.")

st.sidebar.header("1. Load an Email (.eml)")
uploaded_file = st.sidebar.file_uploader("Drag and drop a .eml file file", type=["eml"])

st.sidebar.markdown("---")
st.sidebar.subheader("Or try a Built-in Sample")

if st.sidebar.button("Load Sample 1 (Udemy)", use_container_width=True):
  with open("samples/sample1.eml", "rb") as f:
    st.session_state["email_bytes"] = f.read()
    st.session_state["email_name"] = "sample1.eml (Udemy)"

if st.sidebar.button("Load Sample 2 (NVIDIA - 2 Hops)", use_container_width=True):
  with open("samples/sample2.eml", "rb") as f:
    st.session_state["email_bytes"] = f.read()
    st.session_state["email_name"] = "sample2.eml (NVIDIA)"

if uploaded_file is not None:
  file_bytes = uploaded_file.getvalue()
  file_name = uploaded_file.name
elif "email_bytes" in st.session_state:
  file_bytes = st.session_state["email_bytes"]
  file_name = st.session_state["email_name"]
else:
  file_bytes = None
  file_name = None

if file_bytes is None:
  st.info("Upload a `.eml` file or click a built_in sample button in the left sidebar to begin forensic analysis")
  st.stop()

st.subheader(f"Analyzing: `{file_name}`")

with st.spinner("Parsing headers, running live DNS lookups and geolocating IP hops...."):
  headers, auth, hops, risk = analyze_email(file_bytes)

score = risk["score"]
level = risk["risk_level"]

col_score, col_reasons = st.columns([1,2])
with col_score:
  st.metric(label="Threat Risk Score", value=f"{score}/100", delta=f"{level} Risk", delta_color="inverse")
  if level == "High":
    st.error("High Risk - Strong phishing or spoofing indicators detected.")
  elif level == "Medium":
    st.warning("Medium Risk - Suspicious anomalies found; verify sender carefully.")
  else:
    st.success("Low Risk - No major spoofing or phishing threats detected")

with col_reasons:
  st.markdown("**Risk Breakdown:**")
  if risk["reasons"]:
    for reason in risk["reasons"]:
      st.markdown(f"- {reason}")
  else:
    st.markdown("- No risk flags triggered")

st.divider()

st.subheader("Email Authentication & Domain Alignment")
status = auth["auth_status"]
c1, c2, c3 = st.columns(3)
c1.metric("SPF Status", status["spf"].upper())
c2.metric("DKIM Status", status["dkim"].upper())
c3.metric("DMARC Status", status["dmarc"].upper())

with st.expander("View Live DNS Records & Domain Alignment Details"):
  st.write(f"**From Domain:** `{auth['from_domain']}`")
  st.write(f"**Return-Path Domain:** `{auth['return_path_domain']}`")
  st.write(f"**Domain Mismatch:** `{auth['domain_mismatch']}`")
  st.write(f"**Live SPF DNS Record:** `{auth['spf_record']}`")
  st.write(f"**Live DMARC DNS Record:** `{auth['dmarc_record']}`")

st.divider()

st.subheader("Geographic Server Hop Route")
route_map = build_route_map(hops)
st_folium(route_map, use_container_width=True, height=500, returned_objects=[])

st.subheader("Public IP Relay Hop Route (Origin -> Destination)")
if hops:
  st.dataframe(hops, use_container_width=True)
else:
  st.warning("No public IP hops were found in this email's Received headers. ")

with st.expander("View Extracted Core Email Headers"):
  st.json(headers)

