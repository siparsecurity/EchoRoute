"""
Source map VLQ decoder and parser.

Source maps encode the mapping between generated (minified) code positions
and original source positions using Base64 VLQ (Variable Length Quantity)
strings. This module decodes that encoding so EchoRoute can recover real
file paths and identifier names from a minified JS bundle.

Spec reference: https://sourcemaps.info/spec.html
"""

import json

BASE64_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_CHAR_TO_INT = {c: i for i, c in enumerate(BASE64_CHARS)}

_CONTINUATION_BIT = 0x20
_VALUE_MASK = 0x1F


def decode_vlq(segment):
    """
    Decode a single Base64 VLQ segment string into a list of signed integers.

    Each field in a mapping segment is VLQ encoded back to back with no
    separator, the continuation bit on each character tells the decoder
    where one field ends and the next begins.
    """
    results = []
    shift = 0
    value = 0

    for char in segment:
        if char not in _CHAR_TO_INT:
            raise ValueError(f"Invalid VLQ character: {char!r}")

        digit = _CHAR_TO_INT[char]
        continuation = digit & _CONTINUATION_BIT
        digit &= _VALUE_MASK
        value += digit << shift

        if continuation:
            shift += 5
        else:
            negate = value & 1
            value >>= 1
            results.append(-value if negate else value)
            value = 0
            shift = 0

    return results


class SourceMapParser:
    """
    Parses a source map v3 JSON document and exposes decoded mappings,
    so callers can look up the original file and name for a given
    generated line and column in the minified bundle.
    """

    def __init__(self, raw_map):
        if isinstance(raw_map, (str, bytes)):
            raw_map = json.loads(raw_map)

        self.version = raw_map.get("version")
        self.sources = raw_map.get("sources", [])
        self.sources_content = raw_map.get("sourcesContent", [])
        self.names = raw_map.get("names", [])
        self._mappings_raw = raw_map.get("mappings", "")
        self.mappings = self._parse_mappings(self._mappings_raw)

    def _parse_mappings(self, mappings_str):
        """
        Decode the full mappings string into a list of lines, each
        containing a list of mapping entries.

        Per the source map spec: generatedColumn resets to 0 at the
        start of each line. sourceIndex, originalLine, originalColumn,
        and nameIndex are cumulative across the entire mappings string.
        """
        lines = mappings_str.split(";")

        gen_col = 0
        source_idx = 0
        orig_line = 0
        orig_col = 0
        name_idx = 0

        decoded_lines = []

        for line in lines:
            gen_col = 0
            entries = []

            if line:
                for segment in line.split(","):
                    if not segment:
                        continue

                    fields = decode_vlq(segment)
                    gen_col += fields[0]

                    entry = {"generated_column": gen_col}

                    if len(fields) >= 4:
                        source_idx += fields[1]
                        orig_line += fields[2]
                        orig_col += fields[3]
                        entry["source"] = self.sources[source_idx] if source_idx < len(self.sources) else None
                        entry["original_line"] = orig_line
                        entry["original_column"] = orig_col

                    if len(fields) == 5:
                        name_idx += fields[4]
                        entry["name"] = self.names[name_idx] if name_idx < len(self.names) else None

                    entries.append(entry)

            decoded_lines.append(entries)

        return decoded_lines

    def original_files(self):
        """Return the list of original, unminified source file paths."""
        return list(self.sources)

    def all_names(self):
        """Return every original identifier name recovered from the map."""
        return list(self.names)
