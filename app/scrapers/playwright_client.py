from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from playwright.async_api import Browser, BrowserContext, async_playwright

from app.config import Settings


@asynccontextmanager
async def browser_context(settings: Settings) -> AsyncIterator[BrowserContext]:
    """Create an isolated browser context with conservative defaults."""

    playwright = await async_playwright().start()
    browser: Browser | None = None
    try:
        browser = await playwright.chromium.launch(headless=settings.browser_headless)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            ),
            viewport={"width": 1440, "height": 1100},
            locale="en-US",
        )
        context.set_default_timeout(settings.scrape_timeout_ms)
        yield context
        await context.close()
    finally:
        if browser is not None:
            await browser.close()
        await playwright.stop()
