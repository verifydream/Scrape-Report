"""Scrapy integration — run spiders from Python, return structured items."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field

from scrapy.crawler import CrawlerProcess
from scrapy import Spider, Request
from scrapy.http import HtmlResponse

logger = logging.getLogger(__name__)


@dataclass
class ScrapeItem:
    url: str
    data: dict
    raw_html: str = ""


class ConfigSpider(Spider):
    """Generic spider that follows URLs from a YAML config and extracts via CSS selectors."""

    name = "config_spider"
    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "DOWNLOAD_DELAY": 2,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
        "CONCURRENT_REQUESTS": 4,
        "HTTPCACHE_ENABLED": False,
        "LOG_LEVEL": "WARNING",
        # ponytail: enable HTTPCACHE_ENABLED for dev to avoid hammering targets
    }

    def __init__(self, urls: list[str], selectors: dict[str, str], *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.urls = urls
        self.selectors = selectors
        self.items: list[ScrapeItem] = []

    def start_requests(self):
        for url in self.urls:
            yield Request(url, callback=self.parse, dont_filter=True)

    def parse(self, response: HtmlResponse):
        data = {}
        for field_name, css in self.selectors.items():
            extracted = response.css(css).getall()
            data[field_name] = extracted[0] if len(extracted) == 1 else extracted
        raw = response.text[:50_000]  # cap raw HTML storage
        self.items.append(ScrapeItem(url=response.url, data=data, raw_html=raw))
        self.logger.info("Scraped %s — fields: %s", response.url, list(data.keys()))


def run_scrape(urls: list[str], selectors: dict[str, str]) -> list[ScrapeItem]:
    """Run a scrape synchronously and return collected items."""
    spider = ConfigSpider(urls=urls, selectors=selectors)
    process = CrawlerProcess(spider.custom_settings)
    process.crawl(spider)
    process.start()  # blocks until done
    return spider.items


def run_scrape_to_dict(urls: list[str], selectors: dict[str, str]) -> list[dict]:
    """Run scrape and return items as plain dicts (JSON-serialisable)."""
    items = run_scrape(urls, selectors)
    return [{"url": it.url, "data": it.data, "raw_html": it.raw_html} for it in items]
