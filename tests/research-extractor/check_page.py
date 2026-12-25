"""Runs inside the image, in CI only: Chromium still opens a page the way the worker does, with every request answered here."""
import asyncio
from playwright.async_api import async_playwright

PAGE = """<!doctype html><title>Harbor news</title><p id=a>loading</p>
<script>document.getElementById('a').textContent = 'Harbor Bridge closed on March ' + (1 + 2)</script>"""


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=[
            "--no-sandbox", "--disable-dev-shm-usage", "--disable-background-networking"])
        print("Chromium", browser.version)
        context = await browser.new_context(service_workers="block", accept_downloads=False)

        async def answer(route):
            await route.fulfill(status=200, headers={"content-type": "text/html"}, body=PAGE)
        await context.route("**/*", answer)
        page = await context.new_page()
        await page.goto("https://example.com/", wait_until="domcontentloaded", timeout=20000)
        text = await page.locator("body").inner_text(timeout=3000)
        assert await page.title() == "Harbor news" and "Harbor Bridge closed on March 3" in text, text
        await context.close()
        await browser.close()

asyncio.run(asyncio.wait_for(main(), 60))
print("web page: read, with its script run")
