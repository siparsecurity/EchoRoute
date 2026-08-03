"""
JS crawler.

Given a target URL, fetches the page, finds every linked and inline
<script> tag, resolves relative paths, and downloads the JS content.
"""

import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) EchoRoute/0.1"
}

TIMEOUT = 10


def normalize_target(target):
    """Make sure a target string has a scheme, default to https."""
    target = target.strip()
    if not target:
        return None
    if not target.startswith("http://") and not target.startswith("https://"):
        target = f"https://{target}"
    return target


def find_js_urls(base_url, html):
    """Extract every script src URL from an HTML page, resolved to absolute URLs."""
    soup = BeautifulSoup(html, "html.parser")
    urls = set()

    for tag in soup.find_all("script"):
        src = tag.get("src")
        if src:
            urls.add(urljoin(base_url, src))

    return urls


def fetch_url(url):
    """Fetch a URL and return its text content, or None on failure."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT, verify=False)
        if response.status_code == 200:
            return response.text
    except requests.RequestException:
        return None
    return None


def crawl_target(target):
    """
    Crawl a single target: fetch the page, find JS files, download each one.

    Returns a list of dicts: {"url": js_url, "content": js_text}
    """
    base_url = normalize_target(target)
    if not base_url:
        return []

    html = fetch_url(base_url)
    if html is None:
        return []

    js_urls = find_js_urls(base_url, html)
    results = []

    for js_url in js_urls:
        content = fetch_url(js_url)
        if content:
            results.append({"url": js_url, "content": content})

    return results


def crawl_targets(targets):
    """Crawl a list of targets, returning a flat list of downloaded JS files."""
    all_js_files = []
    for target in targets:
        all_js_files.extend(crawl_target(target))
    return all_js_files
