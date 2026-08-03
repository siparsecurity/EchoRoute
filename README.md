# EchoRoute

Reconstructs real API endpoints from minified and obfuscated JavaScript using source map decoding, turning flat bundle output into a scored, categorized attack surface map.

Part of the [Sipar Security](https://github.com/siparsecurity) tooling suite, alongside [ShadowMap](https://github.com/siparsecurity/shadowmap) and [GhostClaim](https://github.com/siparsecurity/ghostclaim).

## The problem

JS bundle parsers extract endpoints from minified code, but most stop at raw variable names and mangled paths. A minified bundle gives you garbage like `/a/b/c` instead of the real route. EchoRoute goes further by decoding the source map, when one is available, to recover the original file structure and route names.

## What EchoRoute does

1. Crawls a target and finds every linked JS file
2. Extracts candidate API endpoint paths from the JS content
3. Looks for a source map for each JS file and decodes it if found
4. Resolves each candidate to its original file and identifier name where possible
5. Dedupes results and scores each one by risk, based on keywords like admin, internal, staging, or debug
6. Writes a structured JSON report

Output is designed to plug directly into [Sipar Visualizer](https://github.com/siparsecurity/SIPAR-VISUALIZER) for a graph view of the discovered API surface.

## Status

Version 0.1. The full pipeline runs end to end. Endpoint extraction currently uses pattern matching rather than a full AST walk, which is fast and dependency light but can produce some false positives on unusual code. Source map resolution accuracy depends on the generated code having real line structure, heavily flattened single line bundles will resolve less precisely.

## Installation

```bash
git clone https://github.com/siparsecurity/EchoRoute
cd EchoRoute
pip install -r requirements.txt
```

## Usage

```bash
python3 main.py -l targets.txt -o report.json
```

`targets.txt` is a plain text file with one target per line, such as ShadowMap output. The report is written as JSON with each endpoint's path, risk level, source file, and resolved original file and name when a source map was available.

## Legal

EchoRoute is built for authorized security testing only. Only run it against targets you have explicit written permission to test, such as scoped bug bounty programs or your own infrastructure. Sipar Security is not responsible for misuse.

## License

MIT

## Author

Built by Sayed Muhammad Subayyal, founder of Sipar Security.
