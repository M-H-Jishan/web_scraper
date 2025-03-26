import cloudscraper
from bs4 import BeautifulSoup
import json
from urllib.parse import urlparse, urljoin
import os
from datetime import datetime

class WebScraper:
    def __init__(self):
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'mobile': False
            }
        )
        self.base_url = None

    def validate_url(self, url):
        """Validate if the URL is properly formatted"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False

    def get_page_content(self, url):
        """Get page content using cloudscraper"""
        if not self.validate_url(url):
            raise ValueError("Invalid URL format")

        self.base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
        
        response = self.scraper.get(url)
        response.raise_for_status()
        return response.text

    def extract_data(self, html_content, data_types):
        """Extract specified data types from HTML content"""
        soup = BeautifulSoup(html_content, 'html.parser')
        data = {}

        if 'text' in data_types:
            # Extract meaningful text while avoiding duplicates and menu items
            texts = []
            for text in soup.stripped_strings:
                text = text.strip()
                if (len(text) > 1 and 
                    text not in texts and 
                    not text.startswith(('©', '»', '|')) and
                    not any(char in text for char in ['›', '»', '|'])):
                    texts.append(text)
            data['text'] = texts

        if 'links' in data_types:
            links = []
            seen_urls = set()
            for a in soup.find_all('a'):
                href = a.get('href', '').strip()
                if href and not href.startswith(('#', 'javascript:', 'tel:', 'mailto:')):
                    # Make relative URLs absolute
                    if not href.startswith(('http://', 'https://')):
                        href = urljoin(self.base_url, href)
                    
                    # Skip if we've seen this URL before
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)
                    
                    links.append({
                        'href': href,
                        'text': a.get_text(strip=True) or '[No Text]'
                    })
            data['links'] = links

        if 'tables' in data_types:
            tables = []
            for table in soup.find_all('table'):
                table_data = []
                headers = []
                
                # Try to find table headers
                th_rows = table.find_all('tr', recursive=False)
                for th_row in th_rows:
                    th_cells = th_row.find_all(['th'])
                    if th_cells:
                        headers = [cell.get_text(strip=True) for cell in th_cells]
                        break
                
                # Process table rows
                rows = table.find_all('tr')
                for row in rows:
                    cols = row.find_all(['td', 'th'])
                    if cols:
                        row_data = [col.get_text(strip=True) for col in cols]
                        if any(cell for cell in row_data):  # Only add non-empty rows
                            table_data.append(row_data)
                
                if table_data:
                    tables.append({
                        'headers': headers,
                        'data': table_data
                    })
            data['tables'] = tables

        return data

    def save_to_json(self, data, url):
        """Save scraped data to a JSON file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        domain = urlparse(url).netloc.replace(".", "_")
        filename = f"scraped_data_{domain}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return filename

def main():
    scraper = WebScraper()
    
    try:
        print("\n=== Web Scraper ===")
        url = input("Enter the website URL to scrape: ").strip()
        
        print("\nAvailable data types to scrape:")
        print("1. text")
        print("2. images")
        print("3. links")
        print("4. tables")
        
        data_types_input = input("\nEnter the numbers of data types to scrape (comma-separated, e.g., 1,2,3): ").strip()
        data_types = []
        type_map = {
            '1': 'text',
            '2': 'images',
            '3': 'links',
            '4': 'tables'
        }
        
        for num in data_types_input.split(','):
            if num.strip() in type_map:
                data_types.append(type_map[num.strip()])

        print("\nStarting scraping process...")
        html_content = scraper.get_page_content(url)
        scraped_data = scraper.extract_data(html_content, data_types)
        output_file = scraper.save_to_json(scraped_data, url)
        
        print(f"\nScraping completed successfully!")
        print(f"Data saved to: {output_file}")

    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")

if __name__ == "__main__":
    main()
