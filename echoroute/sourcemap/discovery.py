"""
Source map discovery.

Finds the sourceMappingURL comment at the end of a JS file, then either
decodes an inline base64 map or fetches an external .map file.
"""

import base64
import json
import re

import requests
from urllib.parse import urljoin

from .parser import SourceMapParser

SOURCE_MAP_COMMENT = re.compile(r"//[#@]\s*sourceMappingURL=(\S+)")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) EchoRoute/0.1"
}
TIMEOUT = 10


def find_source_map_url(js_content):
    """Find the sourceMappingURL comment in JS content, if present."""
    matches = SOURCE_MAP_COMMENT.findall(js_content)
    if not matches:
        return None
    return matches[-1]


def load_source_map(js_url, js_content):
    """
    Locate and load the source map for a given JS file.

    Returns a SourceMapParser instance, or None if no map is found or it
    fails to load.
    """
    map_ref = find_source_map_url(js_content)
    if not map_ref:
        return None

    try:
        if map_ref.startswith("data:application/json"):
            b64_data = map_ref.split(",", 1)[1]
            raw = base64.b64decode(b64_data).decode("utf-8", errors="replace")
            return SourceMapParser(json.loads(raw))

        map_url = urljoin(js_url, map_ref)
        response = requests.get(map_url, headers=HEADERS, timeout=TIMEOUT, verify=False)
        if response.status_code == 200:
            return SourceMapParser(response.json())

    except (requests.RequestException, ValueError, json.JSONDecodeError, IndexError):
        return None

    return None
