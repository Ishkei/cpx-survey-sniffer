import json
from collections import Counter
from urllib.parse import urlparse
from pathlib import Path

DUMP = Path("network_dump.jsonl")

hosts = Counter()
paths = Counter()
json_endpoints = Counter()
api_endpoints = Counter()
api_full_urls = set()

if not DUMP.exists():
    print("network_dump.jsonl not found. Run sniff.py first.")
    raise SystemExit(1)

with DUMP.open("r", encoding="utf-8") as f:
    for line in f:
        try:
            rec = json.loads(line)
        except Exception:
            continue
        u = urlparse(rec.get("url", ""))
        host = u.netloc
        path = u.path
        hosts[host] += 1
        paths[(host, path)] += 1
        if rec.get("is_json"):
            json_endpoints[(host, path)] += 1
        # Heuristic: mark CPX live-api endpoints even if content-type isn't JSON
        if host.endswith("live-api.cpx-research.com") or "/api/" in path:
            api_endpoints[(host, path)] += 1
            api_full_urls.add(rec.get("url", ""))

print("Top hosts:")
for host, cnt in hosts.most_common(10):
    print(cnt, host)

print("\nLikely JSON endpoints:")
for (host, path), cnt in json_endpoints.most_common(20):
    print(cnt, f"https://{host}{path}")

print("\nLikely API endpoints (heuristic):")
for (host, path), cnt in api_endpoints.most_common(20):
    print(cnt, f"https://{host}{path}")

if api_full_urls:
    print("\nExample full URLs:")
    for url in sorted(api_full_urls)[:10]:
        print(url)
