"""
Endpoint extractor.

Scans JS content for strings that look like API endpoints or routes.
Uses pattern matching tuned for common API path shapes rather than a full
AST walk, which keeps it fast and dependency light for v0.1.
"""

import re

# Matches quoted strings that look like API paths: starts with /, has at
# least one more path segment, avoids matching static asset extensions.
ENDPOINT_PATTERN = re.compile(
    r"""["'`](/[a-zA-Z0-9_\-/{}.:]+)["'`]"""
)

STATIC_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".css", ".woff", ".woff2",
    ".ttf", ".ico", ".map", ".mp4", ".webp",
)


def offset_to_line_col(content, offset):
    """Convert a character offset in a string into a zero indexed line and column."""
    line = content.count("\n", 0, offset)
    last_newline = content.rfind("\n", 0, offset)
    col = offset - last_newline - 1 if last_newline != -1 else offset
    return line, col


def looks_like_endpoint(path):
    """Filter out obvious non-endpoints like static asset paths."""
    if path.lower().endswith(STATIC_EXTENSIONS):
        return False
    if len(path) < 2:
        return False
    return True


def extract_candidates(js_url, content):
    """
    Extract candidate endpoint paths from JS content.

    Returns a list of dicts: {"path": str, "line": int, "column": int,
    "source_url": js_url}
    """
    candidates = []
    seen = set()

    for match in ENDPOINT_PATTERN.finditer(content):
        path = match.group(1)
        if not looks_like_endpoint(path):
            continue

        line, col = offset_to_line_col(content, match.start(1))
        key = (path, line, col)
        if key in seen:
            continue
        seen.add(key)

        candidates.append({
            "path": path,
            "line": line,
            "column": col,
            "source_url": js_url,
        })

    return candidates


def extract_from_files(js_files):
    """Run extraction across a list of {"url": ..., "content": ...} dicts."""
    all_candidates = []
    for js_file in js_files:
        all_candidates.extend(extract_candidates(js_file["url"], js_file["content"]))
    return all_candidates
