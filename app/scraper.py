import json
import logging
import time
from urllib.parse import urlparse, urljoin
from datetime import datetime
from typing import Any

import cloudscraper
import requests
from bs4 import BeautifulSoup

from .config import settings
from .utils import validate_url, get_base_url, build_filename, ensure_output_dir

logger = logging.getLogger(__name__)


class ScrapingError(Exception):
    pass


class TimeoutError(ScrapingError):
    pass


class ConnectionError(ScrapingError):
    pass


class WebScraper:
    def __init__(
        self,
        max_retries: int | None = None,
        default_timeout: int | None = None,
    ):
        self.max_retries = max_retries or settings.MAX_RETRIES
        self.default_timeout = default_timeout or settings.DEFAULT_TIMEOUT
        self.scraper = cloudscraper.create_scraper(
            browser={
                "browser": "chrome",
                "platform": "windows",
                "mobile": False,
            }
        )
        self.base_url: str | None = None

    def get_page_content(self, url: str, timeout: int | None = None) -> str:
        if not validate_url(url):
            raise ValueError("Invalid URL format")

        self.base_url = get_base_url(url)
        timeout = timeout or self.default_timeout
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Fetching {url} (attempt {attempt}/{self.max_retries})")
                response = self.scraper.get(url, timeout=timeout)
                response.raise_for_status()
                return response.text
            except requests.exceptions.Timeout as e:
                last_error = e
                logger.warning(f"Timeout on attempt {attempt}: {e}")
                if attempt < self.max_retries:
                    time.sleep(2 ** (attempt - 1))
            except requests.exceptions.ConnectionError as e:
                last_error = e
                logger.warning(f"Connection error on attempt {attempt}: {e}")
                if attempt < self.max_retries:
                    time.sleep(2 ** (attempt - 1))
            except requests.exceptions.HTTPError as e:
                status = e.response.status_code if e.response else "unknown"
                raise ScrapingError(f"HTTP {status} error fetching {url}") from e
            except Exception as e:
                last_error = e
                logger.error(f"Unexpected error on attempt {attempt}: {e}")
                if attempt >= self.max_retries:
                    raise ScrapingError(f"Failed to fetch {url}: {e}") from e
                time.sleep(2 ** (attempt - 1))

        raise ScrapingError(f"Failed after {self.max_retries} retries: {last_error}")

    def extract_data(self, html_content: str, data_types: list[str]) -> dict[str, Any]:
        soup = BeautifulSoup(html_content, "html.parser")
        data: dict[str, Any] = {}

        if "text" in data_types:
            data["text"] = self._extract_text(soup)

        if "links" in data_types:
            data["links"] = self._extract_links(soup)

        if "images" in data_types:
            data["images"] = self._extract_images(soup)

        if "tables" in data_types:
            data["tables"] = self._extract_tables(soup)

        return data

    def _extract_text(self, soup: BeautifulSoup) -> list[str]:
        texts: list[str] = []
        for text in soup.stripped_strings:
            text = text.strip()
            if (
                len(text) > 1
                and text not in texts
                and not text.startswith(("©", "»", "|"))
                and not any(char in text for char in ["›", "»", "|"])
            ):
                texts.append(text)
        return texts

    def _extract_links(self, soup: BeautifulSoup) -> list[dict[str, str]]:
        links: list[dict[str, str]] = []
        seen_urls: set[str] = set()
        for a in soup.find_all("a"):
            href = a.get("href", "").strip()
            if href and not href.startswith(("#", "javascript:", "tel:", "mailto:")):
                if not href.startswith(("http://", "https://")):
                    href = urljoin(self.base_url, href)
                if href in seen_urls:
                    continue
                seen_urls.add(href)
                links.append({
                    "href": href,
                    "text": a.get_text(strip=True) or "[No Text]",
                })
        return links

    def _extract_images(self, soup: BeautifulSoup) -> list[dict[str, str]]:
        images: list[dict[str, str]] = []
        seen_srcs: set[str] = set()
        for img in soup.find_all("img"):
            src = img.get("src", "").strip()
            if not src:
                continue
            if not src.startswith(("http://", "https://")):
                src = urljoin(self.base_url, src)
            if src in seen_srcs:
                continue
            seen_srcs.add(src)
            images.append({
                "src": src,
                "alt": img.get("alt", "").strip() or "[No Alt]",
                "width": img.get("width", ""),
                "height": img.get("height", ""),
            })
        return images

    def _extract_tables(self, soup: BeautifulSoup) -> list[dict[str, Any]]:
        tables: list[dict[str, Any]] = []
        for table in soup.find_all("table"):
            table_data: list[list[str]] = []
            headers: list[str] = []

            th_rows = table.find_all("tr", recursive=False)
            for th_row in th_rows:
                th_cells = th_row.find_all(["th"])
                if th_cells:
                    headers = [cell.get_text(strip=True) for cell in th_cells]
                    break

            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if cols:
                    row_data = [col.get_text(strip=True) for col in cols]
                    if any(cell for cell in row_data):
                        table_data.append(row_data)

            if table_data:
                tables.append({"headers": headers, "data": table_data})
        return tables

    def save_to_json(self, data: dict[str, Any], url: str, output_dir: str | None = None) -> str:
        output_dir = output_dir or settings.OUTPUT_DIR
        ensure_output_dir(output_dir)
        filepath = build_filename(url, output_dir)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved scraped data to {filepath}")
        return filepath

    def scrape(self, url: str, data_types: list[str], timeout: int | None = None) -> dict[str, Any]:
        html_content = self.get_page_content(url, timeout=timeout)
        return self.extract_data(html_content, data_types)
