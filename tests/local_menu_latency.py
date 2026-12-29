"""Local-only browser latency experiment; never import into the Django application.

Run a disposable development copy on 127.0.0.1:8765 and execute this file
from a separate terminal with Playwright installed. No server changes.
"""
import asyncio
from time import perf_counter
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765"


async def local_browser_route(route):
    request = route.request
    url = urlsplit(request.url)
    # This isolated browser must not contact external or production origins.
    if (url.scheme, url.netloc) != ("http", "127.0.0.1:8765"):
        await route.abort()
        return
    if request.is_navigation_request() and url.path == "/menu/":
        delay = 5 if parse_qs(url.query).get("category") else 10
        print(f"Simulating +{delay}s browser latency on local test navigation.", flush=True)
        await asyncio.sleep(delay)
    await route.continue_()


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=False)
        try:
            context = await browser.new_context(service_workers="block")
            await context.route("**/*", local_browser_route)
            page = await context.new_page()
            await page.goto(BASE + "/?lang=fa", wait_until="domcontentloaded")
            notice = page.locator("#didi-notice button")
            if await notice.is_visible():
                await notice.click()
            start = perf_counter()
            response = await page.goto(BASE + "/menu/?lang=fa", wait_until="domcontentloaded", timeout=30000)
            assert response and response.ok, "Local menu failed"
            print(f"Menu navigation: {perf_counter() - start:.1f}s")
            first_category = page.locator(".top-category").first
            if await first_category.count():
                start = perf_counter()
                async with page.expect_navigation(wait_until="domcontentloaded", timeout=30000):
                    await first_category.click()
                print(f"Category navigation: {perf_counter() - start:.1f}s")
            else:
                print("No categories in the local test database; skipped category navigation.")
            await page.wait_for_timeout(3000)
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
