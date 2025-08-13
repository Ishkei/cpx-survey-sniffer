import asyncio
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict

from playwright.async_api import async_playwright, Page

OUT = Path("network_dump.jsonl")
COOKIES = Path("cpx_cookies.json")

CPX_URL_DEFAULT = "https://offers.cpx-research.com/index.php?app_id=27806&ext_user_id=533055960609193994_1246050346233757798"

async def save_jsonl(record: Dict[str, Any]) -> None:
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

async def run(url: str, headed: bool = False):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=not headed)
        ctx = await browser.new_context()

        if COOKIES.exists():
            await ctx.add_cookies(json.loads(COOKIES.read_text()))

        page = await ctx.new_page()

        page.on(
            "response",
            lambda resp: asyncio.create_task(log_response(resp)),
        )

        # Also capture new pages/popups (router redirects often open new tabs)
        ctx.on(
            "page",
            lambda p: asyncio.create_task(attach_listeners_to_page(p)),
        )

        await page.goto(url, wait_until="domcontentloaded")
        await human_pause()

        # Generic first clicks; adjust per site as needed
        candidates = [
            'text="Start"',
            'button:has-text("Start")',
            'text="Continue"',
            'button:has-text("Continue")',
            'text="Begin"',
        ]
        for sel in candidates:
            try:
                await page.click(sel, timeout=1000)
                await human_pause()
                break
            except Exception:
                pass

        # Wait longer to capture router traffic
        await page.wait_for_timeout(12000)

        # Save cookies
        cookies = await ctx.cookies()
        COOKIES.write_text(json.dumps(cookies, indent=2))

        await browser.close()

async def human_pause():
    await asyncio.sleep(random.uniform(0.6, 1.8))

async def log_response(resp):
    try:
        ctype = (resp.headers or {}).get("content-type", "")
        body: Any = None
        if "application/json" in ctype:
            try:
                body = await resp.json()
            except Exception:
                body = await resp.text()
        # Some CPX endpoints respond with text/html but actually contain JSON-ish content
        # Capture small text bodies for live-api to aid analysis
        if body is None:
            try:
                if "live-api.cpx-research.com" in resp.url:
                    text = await resp.text()
                    # Avoid dumping huge assets
                    if len(text) <= 200000:
                        body = text
            except Exception:
                pass
        # Try to capture request body for POST/PUT
        req = resp.request
        req_payload = None
        try:
            if req.method in {"POST", "PUT", "PATCH"}:
                req_payload = req.post_data
        except Exception:
            req_payload = None

        rec = {
            "url": resp.url,
            "status": resp.status,
            "method": req.method,
            "request_headers": req.headers,
            "response_headers": resp.headers,
            "request_body": req_payload,
            "is_json": "application/json" in ctype,
            "body": body,
        }
        await save_jsonl(rec)
    except Exception:
        pass

async def attach_listeners_to_page(page: Page) -> None:
    page.on(
        "response",
        lambda resp: asyncio.create_task(log_response(resp)),
    )

if __name__ == "__main__":
    url = CPX_URL_DEFAULT
    headed = "--headed" in sys.argv
    for i, arg in enumerate(sys.argv):
        if arg == "--url" and i + 1 < len(sys.argv):
            url = sys.argv[i + 1]
    asyncio.run(run(url, headed))
