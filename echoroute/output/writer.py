"""
Output writer.

Builds the final JSON report from normalized endpoints, in a schema
designed to be consumed directly by Sipar Visualizer.
"""

import json
from datetime import datetime, timezone


def build_report(targets, endpoints):
    """Assemble the final report structure."""
    return {
        "tool": "EchoRoute",
        "version": "0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "targets": targets,
        "endpoint_count": len(endpoints),
        "endpoints": [
            {
                "path": e["path"],
                "risk": e["risk"],
                "source_url": e["source_url"],
                "line": e["line"],
                "column": e["column"],
                "source_map_available": e.get("source_map_available", False),
                "original_file": e.get("original_file"),
                "original_name": e.get("original_name"),
            }
            for e in endpoints
        ],
    }


def write_report(report, output_path):
    """Write the report to disk as formatted JSON."""
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)
