# Web Scraper

A versatile Python web scraper that extracts various types of data from websites and saves them in JSON format.

## Features

- Extract multiple types of data:
  - Text content
  - Images (with src and alt attributes)
  - Links (with href and text)
  - Tables
- Support for JavaScript-rendered websites using Selenium
- Error handling for failed requests and invalid URLs
- Simple command-line interface
- JSON output with timestamp

## Installation

1. Clone this repository
2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the script:
```bash
python web_scraper.py
```

Follow the prompts to:
1. Enter the website URL
2. Select the types of data to scrape
3. Specify if JavaScript rendering is needed

The scraped data will be saved in a JSON file named `scraped_data_[domain]_[timestamp].json`

## Requirements

- Python 3.6+
- Chrome browser (for JavaScript rendering with Selenium)
- Internet connection

## Dependencies

- requests
- beautifulsoup4
- selenium
- webdriver-manager
