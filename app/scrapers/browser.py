from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from playwright.async_api import Browser, Page, async_playwright

from app.config import Settings


@asynccontextmanager
async def managed_browser(settings: Settings) -> AsyncIterator[Browser]:
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=settings.playwright_headless)
    try:
        yield browser
    finally:
        await browser.close()
        await playwright.stop()


async def new_page(browser: Browser, settings: Settings) -> Page:
    context = await browser.new_context(user_agent=settings.user_agent, viewport={"width": 1440, "height": 1000})
    page = await context.new_page()
    page.set_default_timeout(20_000)
    return page
