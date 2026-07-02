from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealthCheck:
    def test_health_check(self):
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"
        assert "version" in res.json()


class TestScrapeEndpoint:
    @patch("app.main.scraper")
    def test_scrape_success(self, mock_scraper):
        mock_scraper.scrape.return_value = {
            "text": ["Hello"],
            "links": [{"href": "https://example.com", "text": "Link"}],
            "images": [{"src": "https://example.com/img.png", "alt": "Img"}],
            "tables": [{"headers": ["A"], "data": [["1"]]}],
        }
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": ["text", "links", "images", "tables"],
        })
        assert res.status_code == 200
        data = res.json()
        assert "data" in data
        assert "metadata" in data
        assert data["metadata"]["url"] == "https://example.com"
        assert data["metadata"]["counts"]["text"] == 1
        assert data["metadata"]["counts"]["links"] == 1

    @patch("app.main.scraper")
    def test_scrape_invalid_url(self, mock_scraper):
        res = client.post("/api/scrape", json={
            "url": "not-a-url",
            "data_types": ["text"],
        })
        assert res.status_code == 422  # Pydantic validation error

    @patch("app.main.scraper")
    def test_scrape_invalid_timeout(self, mock_scraper):
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": ["text"],
            "timeout": 0,
        })
        assert res.status_code == 422

    @patch("app.main.scraper")
    def test_scrape_timeout_too_high(self, mock_scraper):
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": ["text"],
            "timeout": 200,
        })
        assert res.status_code == 422

    @patch("app.main.scraper")
    def test_scrape_empty_data_types(self, mock_scraper):
        mock_scraper.scrape.return_value = {}
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": [],
        })
        assert res.status_code == 200

    @patch("app.main.scraper")
    def test_scrape_scraping_error(self, mock_scraper):
        from app.scraper import ScrapingError
        mock_scraper.scrape.side_effect = ScrapingError("Failed to fetch")
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": ["text"],
        })
        assert res.status_code == 502

    @patch("app.main.scraper")
    def test_scrape_value_error(self, mock_scraper):
        mock_scraper.scrape.side_effect = ValueError("Bad URL")
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": ["text"],
        })
        assert res.status_code == 400

    @patch("app.main.scraper")
    def test_scrape_internal_error(self, mock_scraper):
        mock_scraper.scrape.side_effect = RuntimeError("Unexpected")
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
            "data_types": ["text"],
        })
        assert res.status_code == 500

    @patch("app.main.scraper")
    def test_scrape_default_data_types(self, mock_scraper):
        mock_scraper.scrape.return_value = {"text": ["a"], "links": [], "images": [], "tables": []}
        res = client.post("/api/scrape", json={
            "url": "https://example.com",
        })
        assert res.status_code == 200
        mock_scraper.scrape.assert_called_once_with(
            "https://example.com",
            ["text", "links", "images", "tables"],
            timeout=30,
        )


class TestScrapeFileEndpoint:
    @patch("app.main.scraper")
    def test_scrape_file_success(self, mock_scraper):
        mock_scraper.scrape.return_value = {"text": ["Hello"]}
        mock_scraper.save_to_json.return_value = "output/scraped_data_example_com_20250702_180000.json"
        res = client.post("/api/scrape/file", json={
            "url": "https://example.com",
            "data_types": ["text"],
        })
        assert res.status_code == 200
        data = res.json()
        assert "filename" in data
        assert "filepath" in data
        assert data["metadata"]["url"] == "https://example.com"

    @patch("app.main.scraper")
    def test_scrape_file_scraping_error(self, mock_scraper):
        from app.scraper import ScrapingError
        mock_scraper.scrape.side_effect = ScrapingError("Failed")
        res = client.post("/api/scrape/file", json={
            "url": "https://example.com",
            "data_types": ["text"],
        })
        assert res.status_code == 502


class TestSwaggerDocs:
    def test_docs_accessible(self):
        res = client.get("/docs")
        assert res.status_code == 200

    def test_openapi_schema(self):
        res = client.get("/openapi.json")
        assert res.status_code == 200
        schema = res.json()
        assert schema["info"]["title"] == "Web Scraper API"
