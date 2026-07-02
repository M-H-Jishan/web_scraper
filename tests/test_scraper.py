import json
import os
import pytest
from unittest.mock import patch, MagicMock

from app.scraper import WebScraper, ScrapingError
from app.utils import validate_url, get_base_url, build_filename, ensure_output_dir


class TestUrlValidation:
    def test_valid_url(self):
        assert validate_url("https://example.com") is True

    def test_valid_url_with_path(self):
        assert validate_url("https://example.com/page/path") is True

    def test_invalid_url_no_scheme(self):
        assert validate_url("example.com") is False

    def test_invalid_url_no_netloc(self):
        assert validate_url("https:///path") is False

    def test_invalid_url_empty(self):
        assert validate_url("") is False

    def test_get_base_url(self):
        assert get_base_url("https://example.com/page/path") == "https://example.com"


class TestTextExtraction:
    def test_extract_text(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["text"])
        assert "text" in data
        assert "Welcome to Example" in data["text"]
        assert "Some meaningful text here." in data["text"]

    def test_text_no_duplicates(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["text"])
        # Check no duplicates
        assert len(data["text"]) == len(set(data["text"]))

    def test_text_excludes_short_strings(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["text"])
        for text in data["text"]:
            assert len(text) > 1


class TestLinkExtraction:
    def test_extract_links(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["links"])
        assert "links" in data
        hrefs = [link["href"] for link in data["links"]]
        assert "https://example.com/page1" in hrefs
        assert "https://example.com/page2" in hrefs

    def test_links_skip_anchors_and_js(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["links"])
        hrefs = [link["href"] for link in data["links"]]
        assert "#section" not in hrefs
        assert "javascript:void(0)" not in hrefs

    def test_links_no_duplicates(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["links"])
        hrefs = [link["href"] for link in data["links"]]
        assert len(hrefs) == len(set(hrefs))

    def test_links_have_text(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["links"])
        for link in data["links"]:
            assert "text" in link
            assert len(link["text"]) > 0


class TestImageExtraction:
    def test_extract_images(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["images"])
        assert "images" in data
        assert len(data["images"]) == 2  # third img has empty src, skipped

    def test_image_has_src_and_alt(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["images"])
        for img in data["images"]:
            assert "src" in img
            assert "alt" in img

    def test_image_relative_url_resolved(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["images"])
        srcs = [img["src"] for img in data["images"]]
        assert "https://example.com/banner.jpg" in srcs

    def test_image_dimensions(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["images"])
        logo = [img for img in data["images"] if "logo" in img["src"]][0]
        assert logo["width"] == "200"
        assert logo["height"] == "100"

    def test_images_no_duplicates(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["images"])
        srcs = [img["src"] for img in data["images"]]
        assert len(srcs) == len(set(srcs))


class TestTableExtraction:
    def test_extract_tables(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["tables"])
        assert "tables" in data
        assert len(data["tables"]) == 1

    def test_table_headers(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["tables"])
        assert data["tables"][0]["headers"] == ["Name", "Value"]

    def test_table_data_rows(self, scraper, sample_html):
        scraper.base_url = "https://example.com"
        data = scraper.extract_data(sample_html, ["tables"])
        assert len(data["tables"][0]["data"]) >= 3  # header row + 2 data rows


class TestSaveToJson:
    def test_save_to_json(self, scraper, tmp_path):
        url = "https://example.com"
        data = {"text": ["hello"], "links": []}
        filepath = scraper.save_to_json(data, url, output_dir=str(tmp_path))
        assert os.path.exists(filepath)
        with open(filepath) as f:
            loaded = json.load(f)
        assert loaded == data

    def test_save_creates_output_dir(self, scraper, tmp_path):
        output_dir = str(tmp_path / "subdir" / "deep")
        filepath = scraper.save_to_json({"text": []}, "https://example.com", output_dir=output_dir)
        assert os.path.exists(filepath)


class TestScraperFetch:
    @patch("app.scraper.cloudscraper")
    def test_get_page_content_success(self, mock_cloudscraper):
        mock_instance = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "<html>test</html>"
        mock_response.raise_for_status.return_value = None
        mock_instance.create_scraper.return_value.get.return_value = mock_response
        mock_cloudscraper.create_scraper.return_value = mock_instance.create_scraper.return_value

        scraper = WebScraper(max_retries=1)
        scraper.scraper = mock_instance.create_scraper.return_value
        result = scraper.get_page_content("https://example.com")
        assert result == "<html>test</html>"

    @patch("app.scraper.cloudscraper")
    def test_get_page_content_invalid_url(self, mock_cloudscraper):
        scraper = WebScraper(max_retries=1)
        with pytest.raises(ValueError, match="Invalid URL"):
            scraper.get_page_content("not-a-url")

    @patch("app.scraper.cloudscraper")
    def test_get_page_content_http_error(self, mock_cloudscraper):
        import requests
        mock_instance = MagicMock()
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
            "404 Not Found", response=mock_response
        )
        mock_response.status_code = 404
        mock_instance.get.return_value = mock_response

        scraper = WebScraper(max_retries=1)
        scraper.scraper = mock_instance
        with pytest.raises(ScrapingError, match="HTTP 404"):
            scraper.get_page_content("https://example.com")
