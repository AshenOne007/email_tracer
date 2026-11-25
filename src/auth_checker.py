import dns.resolver
resolver = dns.resolver.Resolver()
resolver.nameservers = ["8.8.8.8", "1.1.1.1"]
import re
from src.parser import parse_header

def extract_domain(header_value):
  if not header_value or header_value == "Missing":
    return None

  match = re.search(r"@([A-Za-z0-9.-]+)", header_value)
  if match:
    return match.group(1).lower()
  return None

def parse_auth_results(auth_header):
  results = {"spf": "none", "dkim": "none", "dmarc": "none"}
  if not auth_header or auth_header == "Missing":
    return results

  text = auth_header.lower()
  for check in ["spf","dkim","dmarc"]:
    match = re.search(rf"\b{check}=([a-z]+)", text)
    if match:
      results[check] = match.group(1)
  return results

def get_spf_record(domain):
  if not domain:
    return "Not Found"
  try:
    answers = resolver.resolve(domain, "TXT")
    for rdata in answers:
      record = rdata.to_text().replace('" "', '').strip('"')
      if record.startswith("v=spf1"):
        return record
    return "Not Found"
  except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
    return "Not Found"
  except Exception as e:
    return f"Lookup Error:  {e}"

def get_dmarc_record(domain):
  if not domain:
    return "Not Found"
  try:
    answers = resolver.resolve(f"_dmarc.{domain}", "TXT")
    for rdata in answers:
      record = rdata.to_text().replace('" "', '').strip('"')
      if record.startswith("v=DMARC1"):
        return record
    return "Not Found"
  except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
    return "Not Found"
  except Exception as e:
    return f"Lookup Error:  {e}"

def check_email_auth(file_path):
  headers = parse_header(file_path)
  from_domain = extract_domain(headers["from"])
  return_path_domain = extract_domain(headers["return_path"])

  return {
    "from_domain": from_domain,
    "return_path_domain": return_path_domain,
    "domain_mismatch": from_domain != return_path_domain,
    "auth_status": parse_auth_results(headers["auth_results"]),
    "spf_record": get_spf_record(from_domain),
    "dmarc_record": get_dmarc_record(from_domain),
  }

if __name__ == "__main__":
  for sample in ["samples/sample1.eml", "samples/sample2.eml"]:
    print(f"\n--- {sample} ---")
    report = check_email_auth(sample)
    for key, value in report.items():
      print(f"{key}: {value}")