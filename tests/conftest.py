import pytest
import json
import os
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.scraper import WebScraper


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_html():
    return """
    <html>
    <head><title>Test Page</title></head>
    <body>
        <h1>Welcome to Example</h1>
        <p>Some meaningful text here.</p>
        <a href="https://example.com/page1">Page 1</a>
        <a href="/page2">Page 2</a>
        <a href="#section">Skip</a>
        <a href="javascript:void(0)">JS Link</a>
        <img src="https://example.com/logo.png" alt="Logo" width="200" height="100">
        <img src="/banner.jpg" alt="Banner">
        <img src="" alt="No src">
        <table>
            <tr><th>Name</th><th>Value</th></tr>
            <tr><td>A</td><td>1</td></tr>
            <tr><td>B</td><td>2</td></tr>
        </table>
    </body>
    </html>
    """


@pytest.fixture
def scraper():
    return WebScraper(max_retries=1, default_timeout=5)
