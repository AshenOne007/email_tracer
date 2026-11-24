
from email import policy
from email.parser import BytesParser
import re
import ipaddress

def parse_header(file_path):
  with open(file_path, "rb") as f:
    msg = BytesParser(policy=policy.default).parse(f)

  headers = {
     "from": msg.get("From", "Missing"),
      "to": msg.get("To", "Missing"),
      "return_path": msg.get("Return-Path", "Missing"),
      "subject": msg.get("Subject", "Missing"),
      "date": msg.get("Date", "Missing"),
      "auth_results": msg.get("Authentication-Results", "Missing"),
  }
  return headers

def extract_ip_hops(file_path):
  with open(file_path, "rb") as f:
    msg = BytesParser(policy=policy.default).parse(f)

  received_headers = msg.get_all("Received",[])
  received_headers.reverse()

  ip_pattern = r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"
  public_ips = []

  for header in received_headers:
    found_ips = re.findall(ip_pattern, header)
    for ip in found_ips:
      try:
        ip_obj = ipaddress.ip_address(ip)
      except ValueError:
        continue

      if not ip_obj.is_private and not ip_obj.is_loopback:
        if ip not in public_ips:
          public_ips.append(ip)

  return public_ips

if __name__ == "__main__":
  for sample in ["samples/sample1.eml", "samples/sample2.eml"]:
    print(f"\n--- Testing {sample} ---")
    hops = extract_ip_hops(sample)
    print("Public IP Hops (Origin to Destination):", hops)

    result = parse_header(sample)
    for key, value in result.items():
      print(f"{key}: {value}")
