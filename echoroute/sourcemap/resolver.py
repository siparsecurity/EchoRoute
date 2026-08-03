"""
Source map resolver.

Takes candidate endpoints found in generated (minified) JS and, where a
source map is available, resolves each one to its real original file and
nearest recovered identifier name.
"""

from .discovery import load_source_map


def find_original_location(sourcemap, gen_line, gen_col):
    """
    Find the mapping entry that covers a given generated line and column.

    Walks the decoded mappings for that line and returns the last entry
    whose generated_column is at or before gen_col, since a mapping entry
    covers everything up to the next one.
    """
    if gen_line >= len(sourcemap.mappings):
        return None

    best = None
    for entry in sourcemap.mappings[gen_line]:
        if entry["generated_column"] <= gen_col:
            best = entry
        else:
            break

    return best


def resolve_candidates(js_files, candidates):
    """
    Enrich candidate endpoints with real source file and name info where
    a source map is available for their originating JS file.

    Loads each unique source map once and reuses it across all candidates
    from that file, instead of refetching per candidate.
    """
    sourcemap_cache = {}
    content_by_url = {f["url"]: f["content"] for f in js_files}

    for candidate in candidates:
        url = candidate["source_url"]

        if url not in sourcemap_cache:
            content = content_by_url.get(url, "")
            sourcemap_cache[url] = load_source_map(url, content)

        sourcemap = sourcemap_cache[url]
        candidate["source_map_available"] = sourcemap is not None
        candidate["original_file"] = None
        candidate["original_name"] = None

        if sourcemap:
            location = find_original_location(sourcemap, candidate["line"], candidate["column"])
            if location:
                candidate["original_file"] = location.get("source")
                candidate["original_name"] = location.get("name")

    return candidates
