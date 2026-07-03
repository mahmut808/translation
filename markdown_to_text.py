#!/usr/bin/env python3
import sys
import urllib.request
import urllib.error
import re
from bs4 import BeautifulSoup
import markdown

def clean_markdown_and_html(content):
    """
    Converts markdown to HTML, then strips all HTML tags to leave only plain text.
    """
    # 1. Convert Markdown to HTML
    # We use the markdown library which handles all standard markdown syntax.
    # We enable some extensions like extra (tables, footnotes, etc.) to handle more markdown features.
    html = markdown.markdown(content, extensions=['extra', 'codehilite', 'toc'])
    
    # 2. Use BeautifulSoup to strip HTML tags and get clean text
    soup = BeautifulSoup(html, 'html.parser')
    
    # Get text
    text = soup.get_text()
    
    # Clean up any leftover markdown-like characters or extra whitespace
    # (e.g., multiple consecutive newlines)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()

def fetch_url(url):
    """
    Fetches the content of a URL.
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req) as response:
            charset = response.headers.get_content_charset() or 'utf-8'
            return response.read().decode(charset, errors='ignore')
    except urllib.error.URLError as e:
        print(f"Error fetching URL: {e}", file=sys.stderr)
        sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 markdown_to_text.py <URL> [output_file]")
        sys.exit(1)
        
    url = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    print(f"Fetching content from: {url}...")
    raw_content = fetch_url(url)
    
    print("Extracting plain text (removing Markdown and HTML)...")
    clean_text = clean_markdown_and_html(raw_content)
    
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(clean_text)
        print(f"Cleaned text saved successfully to: {output_file}")
    else:
        print("\n--- Cleaned Text ---")
        print(clean_text)
        print("--------------------")

if __name__ == "__main__":
    main()
