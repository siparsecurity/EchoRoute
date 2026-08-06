"""
Tests for echoroute/sourcemap/parser.py

Covers decode_vlq in isolation using round trip encoding, and
SourceMapParser against a small handcrafted source map v3 document
with known cumulative deltas.
"""

import pytest

from echoroute.sourcemap.parser import BASE64_CHARS, decode_vlq, SourceMapParser


# ---------------------------------------------------------------------------
# Local VLQ encoder, used only to build test input. This is intentionally a
# separate implementation from decode_vlq so the tests are not just checking
# the decoder against itself.
# ---------------------------------------------------------------------------

def _encode_vlq_value(value):
    raw = (-value << 1) | 1 if value < 0 else (value << 1)
    chars = []
    while True:
        digit = raw & 0x1F
        raw >>= 5
        if raw > 0:
            digit |= 0x20
        chars.append(BASE64_CHARS[digit])
        if raw == 0:
            break
    return "".join(chars)


def _encode_vlq(values):
    return "".join(_encode_vlq_value(v) for v in values)


# ---------------------------------------------------------------------------
# decode_vlq
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "values",
    [
        [0],
        [1],
        [-1],
        [15],
        [-15],
        [16],
        [-16],
        [1000],
        [-1000],
        [1000000],
        [0, 0, 0, 0],
        [4, 0, 0, 4, 0],
        [-4, 5, -100, 3],
    ],
)
def test_decode_vlq_round_trip(values):
    segment = _encode_vlq(values)
    assert decode_vlq(segment) == values


def test_decode_vlq_invalid_character_raises():
    with pytest.raises(ValueError):
        decode_vlq("!!!")


def test_decode_vlq_empty_segment_returns_empty_list():
    assert decode_vlq("") == []


# ---------------------------------------------------------------------------
# SourceMapParser
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_raw_map():
    """
    Two generated lines.

    Line 1:
      segment a: fields [0, 0, 0, 0]        -> gen_col 0, source 0, orig 0:0, no name
      segment b: fields [4, 0, 0, 4, 0]     -> gen_col 4, source 0, orig 0:4, name 0 "foo"

    Line 2:
      segment a: fields [0, 1, 1, -4]       -> gen_col 0, source 1, orig 1:0, no name
      segment b: fields [2, 0, 0, 0, 1]     -> gen_col 2, source 1, orig 1:0, name 1 "bar"
    """
    line1 = ",".join([_encode_vlq([0, 0, 0, 0]), _encode_vlq([4, 0, 0, 4, 0])])
    line2 = ",".join([_encode_vlq([0, 1, 1, -4]), _encode_vlq([2, 0, 0, 0, 1])])
    mappings = ";".join([line1, line2])

    return {
        "version": 3,
        "sources": ["src/app.js", "src/utils.js"],
        "sourcesContent": [],
        "names": ["foo", "bar"],
        "mappings": mappings,
    }


def test_parser_reads_top_level_fields(sample_raw_map):
    parser = SourceMapParser(sample_raw_map)
    assert parser.version == 3
    assert parser.original_files() == ["src/app.js", "src/utils.js"]
    assert parser.all_names() == ["foo", "bar"]


def test_parser_accepts_json_string(sample_raw_map):
    import json
    parser = SourceMapParser(json.dumps(sample_raw_map))
    assert parser.original_files() == ["src/app.js", "src/utils.js"]


def test_parser_line_count(sample_raw_map):
    parser = SourceMapParser(sample_raw_map)
    assert len(parser.mappings) == 2


def test_parser_line1_entries(sample_raw_map):
    parser = SourceMapParser(sample_raw_map)
    line1 = parser.mappings[0]
    assert len(line1) == 2

    entry_a, entry_b = line1

    assert entry_a["generated_column"] == 0
    assert entry_a["source"] == "src/app.js"
    assert entry_a["original_line"] == 0
    assert entry_a["original_column"] == 0
    assert "name" not in entry_a

    assert entry_b["generated_column"] == 4
    assert entry_b["source"] == "src/app.js"
    assert entry_b["original_line"] == 0
    assert entry_b["original_column"] == 4
    assert entry_b["name"] == "foo"


def test_parser_line2_entries_and_cumulative_deltas(sample_raw_map):
    """
    Line 2 checks that source_idx, original_line, original_column, and
    name_idx carry over across lines as running totals, while
    generated_column resets to 0 at the start of the new line.
    """
    parser = SourceMapParser(sample_raw_map)
    line2 = parser.mappings[1]
    assert len(line2) == 2

    entry_a, entry_b = line2

    assert entry_a["generated_column"] == 0
    assert entry_a["source"] == "src/utils.js"
    assert entry_a["original_line"] == 1
    assert entry_a["original_column"] == 0
    assert "name" not in entry_a

    assert entry_b["generated_column"] == 2
    assert entry_b["source"] == "src/utils.js"
    assert entry_b["original_line"] == 1
    assert entry_b["original_column"] == 0
    assert entry_b["name"] == "bar"


def test_parser_empty_mappings_string():
    raw_map = {
        "version": 3,
        "sources": [],
        "names": [],
        "mappings": "",
    }
    parser = SourceMapParser(raw_map)
    assert parser.mappings == [[]]


def test_parser_defaults_when_fields_missing():
    """version/sources/names/mappings should all default safely if absent."""
    parser = SourceMapParser({})
    assert parser.version is None
    assert parser.sources == []
    assert parser.names == []
    assert parser.mappings == [[]]


def test_parser_source_index_out_of_range_is_none():
    # source delta pushes source_idx to 5, but sources only has one entry
    raw_map = {
        "version": 3,
        "sources": ["only.js"],
        "names": [],
        "mappings": _encode_vlq([0, 5, 0, 0]),
    }
    parser = SourceMapParser(raw_map)
    entry = parser.mappings[0][0]
    assert entry["source"] is None


def test_parser_name_index_out_of_range_is_none():
    # name delta pushes name_idx to 3, but names only has one entry
    raw_map = {
        "version": 3,
        "sources": ["a.js"],
        "names": ["only_name"],
        "mappings": _encode_vlq([0, 0, 0, 0, 3]),
    }
    parser = SourceMapParser(raw_map)
    entry = parser.mappings[0][0]
    assert entry["name"] is None


def test_parser_segment_without_source_fields():
    """A segment with only 1 field (generated_column) is valid per spec,
    used for generated code with no corresponding original position."""
    raw_map = {
        "version": 3,
        "sources": ["a.js"],
        "names": [],
        "mappings": _encode_vlq([7]),
    }
    parser = SourceMapParser(raw_map)
    entry = parser.mappings[0][0]
    assert entry == {"generated_column": 7}
