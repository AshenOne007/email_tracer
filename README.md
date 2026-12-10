# Email Routing Forensics & Threat Tracer

An interactive cybersecurity forensics web application built in Python and Streamlit that analyzes raw `.eml` email files, verifies sender authentication via live DNS lookups, scores spoofing/phishing risk, and maps the email's physical server relay path across the globe.

## Live Demo
> **[Launch Email Routing Forensics & Threat Tracer](https://email-forensics-tracer.streamlit.app)**

## Key Features
* **RFC-Compliant Header Parsing (`src/parser.py`):** Decodes MIME/Base64 headers (`From`, `To`, `Return-Path`, `Subject`, `Date`, `Authentication-Results`) and reconstructs chronological public IP hops (`Origin → Relays → Destination`) by reversing `Received:` headers and filtering out private/loopback IPs.
* **Authentication & Spoofing Verification (`src/auth_checker.py`):** Extracts SPF, DKIM, and DMARC header verdicts, detects `From` vs. `Return-Path` domain mismatches, and queries live DNS `TXT` records (`v=spf1` and `_dmarc.<domain>`) using public DNS resolvers (`8.8.8.8`, `1.1.1.1`).
* **IP Geolocation & 0–100 Threat Risk Engine (`src/geo_scorer.py`):** Resolves each public mail server IP via `ip-api.com` (country, city, ISP, coordinates) and computes a transparent, rule-based risk score (`Low` / `Medium` / `High`) with plain-English explanations for every flag triggered.
* **Interactive Hop Route Map (`src/map_builder.py`):** Renders an interactive Leaflet/Folium map with color-coded pins (Green = Origin, Blue = Intermediate Relay, Red = Final Relay), forensic popup cards, and a connecting route line.
* **Streamlit Forensics Dashboard (`app.py`):** Drag-and-drop `.eml` uploader plus 1-click built-in sample emails for instant testing and live demonstrations.

## Project Structure
```text
email_tracer/
├── app.py                  # Streamlit web dashboard
├── requirements.txt        # Python dependencies for local & cloud deployment
├── .gitignore              # Excludes venv/, __pycache__/, and OS metadata
├── README.md               # Project documentation
├── samples/                # Sanitized .eml test emails
│   ├── sample1.eml
│   └── sample2.eml
└── src/
    ├── __init__.py
    ├── parser.py           # Header decoding & public IP hop extraction
    ├── auth_checker.py     # SPF/DKIM/DMARC & live DNS verification
    ├── geo_scorer.py       # IP geolocation client & 0–100 risk engine
    └── map_builder.py      # Interactive Folium hop route map