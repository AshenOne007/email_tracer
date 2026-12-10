import time
import requests
from email import policy
from email.parser import BytesParser
from src.parser import extract_ip_hops, parse_header
from src.auth_checker import check_email_auth

def geolocate_ip(ip):
  url = f"http://ip-api.com/json/{ip}"
  try:
    response = requests.get(url, timeout=5)
    data = response.json()

    if data.get("status") == "success":
      return{
        "ip":ip,
        "country": data.get("country", "Unknown"),
        "lat": data.get("lat"),
        "city": data.get("city"),
        "isp": data.get("isp"),
        "lon": data.get("lon")
      }
    return{ "ip":ip, "country": "Lookup Failed","city": "Unknown","isp": "Unknown","lat":"None","lon":"None" }
  except requests.RequestException as e:
    return{ "ip":ip, "country": f"Error: {e}","city": "Unknown","isp": "Unknown","lat":None,"lon":None }

def geolocate_hops(file_path):
  hops = extract_ip_hops(file_path)
  results = []
  for ip in hops:
    results.append(geolocate_ip(ip))
    time.sleep(1.5)
  return results

PHISHING_KEYWORDS = [
  "urgent",
  "verify your account",
  "confirm your identity",
  "unauthorized login",
  "password reset",
  "act now",
  "immediately",
]

def get_body_text(file_path):
  with open(file_path, "rb") as f:
    msg = BytesParser(policy=policy.default).parse(f)
  body = msg.get_body(preferencelist=("plain",))
  if body:
    return body.get_content()
  return ""

def calculate_risk_score(file_path):
  headers = parse_header(file_path)
  auth = check_email_auth(file_path)
  hops = extract_ip_hops(file_path)
  text_to_scan = (headers["subject"] + " " + get_body_text(file_path)).lower()

  score = 0
  reasons = []

  status = auth["auth_status"]
  if status["spf"] == "fail":
    score += 25
    reasons.append("SPF authentication failed (+25)")

  if auth["spf_record"] == "Not Found":
    score += 10
    reasons.append("No live SPF DNS record found (+10)")
  if auth["dmarc_record"] == "Not Found":
    score += 10
    reasons.append("No live DMARC DNS record found (+10)")

  if auth["domain_mismatch"]:
    score += 15
    reasons.append(f"Domain mismatch: {auth['from_domain']} vs {auth['return_path_domain']} (+15)")

  matched = [word for word in PHISHING_KEYWORDS if word in text_to_scan]
  if matched:
    score += 15
    reasons.append(f"Suspicious keywords found: {', '.join(matched)} (+15)")

  score = min(score, 100)
  if score >= 60:
    level = "High"
  elif score >= 30:
    level = "Medium"
  else:
    level = "Low"

  return {"score": score, "risk_level": level, "reasons": reasons}

if __name__ == "__main__":
  for sample in ["samples/sample1.eml", "samples/sample2.eml"]:
    print(f"\n--- Analysis for {sample} ---")
    for hop in geolocate_hops(sample):
      print(hop)

    risk = calculate_risk_score(sample)
    print(f"Risk Score: {risk['score']}/100 ({risk['risk_level']})")
    for reason in risk ["reasons"]:
      print(f" -{reason}")