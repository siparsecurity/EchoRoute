# EchoRoute

Reconstructs real API endpoints from minified and obfuscated JavaScript using source map decoding, turning flat bundle output into a scored, categorized attack surface map.

Part of the [Sipar Security](https://github.com/siparsecurity) tooling suite, alongside [ShadowMap](https://github.com/siparsecurity/shadowmap) and [GhostClaim](https://github.com/siparsecurity/ghostclaim).

## The problem

JS bundle parsers like LinkFinder and similar tools extract endpoints from minified code, but they stop at raw variable names and mangled paths. A minified bundle gives you garbage like `/a/b/c` instead of the real route. Nobody in this space does the harder work of reconstructing the original, readable paths.

## What EchoRoute does

EchoRoute crawls a target's JS files, parses them for candidate endpoint paths, and where a source map is available, decodes it to recover the original unminified file structure and route names. The result is a clean, deduplicated, risk scored list of real API endpoints instead of a wall of mangled strings.

Output is structured JSON designed to plug directly into [Sipar Visualizer](https://github.com/siparsecurity/SIPAR-VISUALIZER) for a graph view of the discovered API surface.

## Status

Version 0.1, pre alpha. Actively in development, not yet ready for production use.

## Pipeline

1. Input: subdomain list, typically from ShadowMap output
2. Crawler: finds and downloads JS files from the target
3. Parser: extracts candidate endpoint paths via AST parsing
4. Source map resolver: decodes VLQ mappings to restore original paths
5. Normalizer: dedupes results and scores by risk (admin, internal, staging, public)
6. Output: structured JSON, ready for Sipar Visualizer or standalone review

## Installation

Coming soon.

## Usage

Coming soon.

## Legal

EchoRoute is built for authorized security testing only. Only run it against targets you have explicit written permission to test, such as scoped bug bounty programs or your own infrastructure. Sipar Security is not responsible for misuse.

## License

MIT

## Author

Built by Sayed Muhammad Subayyal, founder of Sipar Security.
