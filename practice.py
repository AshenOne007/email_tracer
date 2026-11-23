file_path="samples/sample1.eml"

with open(file_path, "r", errors="ignore", encoding="utf-8") as file:
  for line in file:
    clean_line=line.strip()
    if clean_line.startswith("From:") or clean_line.startswith("Subject:") or clean_line.startswith("Received:"):
      print(clean_line)