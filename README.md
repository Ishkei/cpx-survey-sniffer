CPX Survey Network Sniffer

Usage
1) Activate venv
   source .venv/bin/activate
2) Run the sniffer with your CPX URL (opens Chromium by default headless)
   python sniff.py --url 'https://offers.cpx-research.com/index.php?app_id=27806&ext_user_id=533055960609193994_1246050346233757798'
3) Output
   - network_dump.jsonl: one JSON per line with url, method, status, headers, and body (when JSON)
   - cpx_cookies.json: cookies persisted for the domain

Notes
- Use non-headless mode with --headed to watch interactions.
- Start/Next clicks are generic; refine selectors as needed.
