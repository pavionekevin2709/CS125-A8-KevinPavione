# scraper.py
# Assignment 8: Ethical Web Scraper for books.toscrape.com
# Extracts book title, price, rating, and availability from multiple pages

import requests
from bs4 import BeautifulSoup
import time
import csv
from datetime import datetime
import os
import sys

# Configuration
BASE_URL = "http://books.toscrape.com/"
HEADERS = {
    "User-Agent": "EducationalScraper/1.0 (for class assignment; contact: student@example.edu)"
}
DELAY = 1  # seconds between page requests
MIN_ITEMS = 50
MIN_PAGES = 3

def check_robots_txt():
    """Check robots.txt and report findings."""
    robots_url = BASE_URL + "robots.txt"
    print("Checking robots.txt...", end=" ")
    try:
        resp = requests.get(robots_url, headers=HEADERS, timeout=10)
        if resp.status_code == 404:
            print("OK (no robots.txt found – common for practice sites)")
            return True
        elif resp.status_code == 200:
            if "Disallow: /" in resp.text or "Disallow: /catalogue" in resp.text:
                print("WARNING: scraping appears disallowed")
                return False
            else:
                print("OK (no disallow rules for main content)")
                return True
        else:
            print(f"Unexpected status: {resp.status_code}")
            return False
    except Exception as e:
        print(f"Error checking robots.txt: {e}")
        return False

def get_soup(url):
    """Fetch page and return BeautifulSoup object with error handling."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.exceptions.RequestException as e:
        print(f"  Failed to fetch {url}: {e}")
        return None

def extract_book_data(book_article):
    """Extract title, price, rating, availability from one book <article>."""
    if not book_article:
        return None

    # Title
    title_tag = book_article.h3.a
    title = title_tag["title"].strip() if title_tag and "title" in title_tag.attrs else "N/A"

    # Price
    price_tag = book_article.find("p", class_="price_color")
    price = price_tag.get_text(strip=True) if price_tag else "N/A"

    # Rating (star-rating class like "star-rating Three")
    rating_tag = book_article.find("p", class_="star-rating")
    rating = rating_tag["class"][1] if rating_tag and len(rating_tag["class"]) > 1 else "N/A"

    # Availability (instock availability)
    avail_tag = book_article.find("p", class_="instock availability")
    availability = avail_tag.get_text(strip=True) if avail_tag else "N/A"

    return {
        "title": title,
        "price": price,
        "rating": rating,
        "availability": availability
    }

def scrape_page(soup):
    """Extract all books from current page soup."""
    books = []
    articles = soup.find_all("article", class_="product_pod")
    
    for article in articles:
        data = extract_book_data(article)
        if data:
            books.append(data)
    
    return books

def get_next_page_url(soup):
    """Find the 'next' button href or return None."""
    next_li = soup.find("li", class_="next")
    if next_li and next_li.a:
        return BASE_URL + "catalogue/" + next_li.a["href"] if "catalogue" in next_li.a["href"] else BASE_URL + next_li.a["href"]
    return None

def main():
    print("=" * 40)
    print("BOOKS TO SCRAPE - WEB SCRAPER")
    print("=" * 40)
    print(f"Target: {BASE_URL}")
    
    if not check_robots_txt():
        print("Ethical check failed. Exiting.")
        sys.exit(1)

    all_books = []
    current_url = BASE_URL + "catalogue/page-1.html" if "index.html" in BASE_URL else BASE_URL
    page_num = 1

    while True:
        print(f"\nScraping page {page_num}...")
        soup = get_soup(current_url)
        if not soup:
            break

        page_books = scrape_page(soup)
        print(f"  Found {len(page_books)} books")
        
        all_books.extend(page_books)

        next_url = get_next_page_url(soup)
        if not next_url or page_num >= MIN_PAGES + 5:  # safety limit
            if page_num < MIN_PAGES:
                print("  Warning: fewer than 3 pages available")
            break

        time.sleep(DELAY)
        current_url = next_url
        page_num += 1

    total = len(all_books)
    print("\n" + "=" * 40)
    print("SCRAPING COMPLETE")
    print("=" * 40)
    print(f"Total books scraped: {total}")
    
    if total < MIN_ITEMS:
        print(f"Warning: only {total} items collected (target was {MIN_ITEMS}+)")

    if total == 0:
        print("No data collected. Check selectors or connection.")
        return

    # Save to CSV with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"books_{timestamp}.csv"
    
    fieldnames = ["title", "price", "rating", "availability"]
    
    try:
        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_books)
        print(f"Data saved to: {filename}")
        print(f"Location: {os.path.abspath(filename)}")
    except Exception as e:
        print(f"Error saving CSV: {e}")

if __name__ == "__main__":
    main()