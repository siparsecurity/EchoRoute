"""
EchoRoute entry point.

Pipeline: subdomain list -> crawler -> extractor -> sourcemap resolver -> normalizer -> output
"""

import argparse
import sys

from echoroute.crawler.crawler import crawl_targets
from echoroute.parser.extractor import extract_from_files
from echoroute.sourcemap.resolver import resolve_candidates
from echoroute.normalizer.normalizer import normalize
from echoroute.output.writer import build_report, write_report


def build_parser():
    parser = argparse.ArgumentParser(
        prog="echoroute",
        description="Reconstruct real API endpoints from minified JS using source map decoding.",
    )
    parser.add_argument(
        "-l", "--list",
        required=True,
        help="Path to a file containing target subdomains, one per line (e.g. ShadowMap output)",
    )
    parser.add_argument(
        "-o", "--output",
        default="echoroute_report.json",
        help="Path to write the JSON output report (default: echoroute_report.json)",
    )
    return parser


def load_targets(path):
    with open(path) as f:
        return [line.strip() for line in f if line.strip()]


def main():
    parser = build_parser()
    args = parser.parse_args()

    try:
        targets = load_targets(args.list)
    except OSError as e:
        print(f"[!] Could not read target list: {e}")
        sys.exit(1)

    print(f"[*] EchoRoute starting against {len(targets)} target(s)")

    print("[*] Stage 1/5: crawling targets for JS files...")
    js_files = crawl_targets(targets)
    print(f"    found {len(js_files)} JS file(s)")

    print("[*] Stage 2/5: extracting candidate endpoints...")
    candidates = extract_from_files(js_files)
    print(f"    found {len(candidates)} candidate endpoint(s)")

    print("[*] Stage 3/5: resolving source maps...")
    resolved = resolve_candidates(js_files, candidates)
    mapped_count = sum(1 for c in resolved if c.get("source_map_available"))
    print(f"    source maps available for {mapped_count} candidate(s)")

    print("[*] Stage 4/5: normalizing and scoring...")
    final_endpoints = normalize(resolved)
    print(f"    {len(final_endpoints)} unique endpoint(s) after dedup")

    print("[*] Stage 5/5: writing report...")
    report = build_report(targets, final_endpoints)
    write_report(report, args.output)
    print(f"[+] Done. Report written to {args.output}")


if __name__ == "__main__":
    main()
