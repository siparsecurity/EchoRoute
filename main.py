"""
EchoRoute entry point.

Pipeline: subdomain list -> crawler -> parser -> sourcemap resolver -> normalizer -> output
"""

import argparse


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


def main():
    parser = build_parser()
    args = parser.parse_args()

    print(f"[*] EchoRoute starting against targets in {args.list}")
    print("[!] Pipeline not implemented yet. This is the version 0.1 pre alpha scaffold.")


if __name__ == "__main__":
    main()
