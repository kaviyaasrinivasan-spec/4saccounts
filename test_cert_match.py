import re
import json

def normalize_name(n):
    return re.sub(r'[^A-Z0-9]', '', n.upper())

certs = {
    "WANHAI LINES": {
        "expiry_date": "2027-06-02",
        "filename": "WANHAI_LINES_2027-06-02.pdf",
        "status": "ACTIVE"
    }
}

test_names = ["WANHAI LINES", "WANHAI LINES LTD", "WANHAI", "WANHAI LINES (I) PVT LTD"]

for name in test_names:
    norm_customer = normalize_name(name)
    found = False
    for cert_name, c_data in certs.items():
        norm_cert = normalize_name(cert_name)
        if norm_cert in norm_customer or norm_customer in norm_cert:
            print(f"Match found for '{name}': {cert_name}")
            found = True
            break
    if not found:
        print(f"No match for '{name}'")
