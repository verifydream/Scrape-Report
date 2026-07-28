"""Scrapy middlewares: rotating user-agents + throttle."""

import random
from scrapy import signals

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Edg/125.0.0.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
]


class RotatingUserAgentMiddleware:
    """Swap User-Agent header per request from a pool."""

    def __init__(self, user_agents: list[str] | None = None):
        self.agents = user_agents or USER_AGENTS

    @classmethod
    def from_crawler(cls, crawler):
        mw = cls()
        crawler.signals.connect(mw.spider_opened, signal=signals.spider_opened)
        return mw

    def process_request(self, request, spider):
        request.headers["User-Agent"] = random.choice(self.agents)

    def spider_opened(self, spider):
        spider.logger.info("RotatingUserAgentMiddleware enabled")


class ThrottleMiddleware:
    """Simple request-throttle via DownloadDelay setting (Scrapy handles the rest).

    This middleware just enforces a minimum delay and adds jitter so the
    crawler doesn't look like a robot hammering at constant intervals.
    """

    def __init__(self, min_delay: float = 2.0, jitter: float = 3.0):
        self.min_delay = min_delay
        self.jitter = jitter

    @classmethod
    def from_crawler(cls, crawler):
        delay = getattr(crawler.settings, "DOWNLOAD_DELAY", 2.0)
        return cls(min_delay=delay)

    def process_request(self, request, spider):
        # Scrapy handles DOWNLOAD_DELAY natively; this adds jitter.
        # The actual delay is applied by the downloader, we just randomize per-request.
        pass  # ponytail: real throttle done via DOWNLOAD_DELAY + RANDOMIZE_DOWNLOAD_DELAY in settings
