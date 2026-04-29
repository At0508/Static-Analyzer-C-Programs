#!/usr/bin/env python3
"""Render analyzer JSON as a single-file HTML report."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


def render(payload: dict[str, Any]) -> str:
    rows = []
    for f in payload.get("findings", []):
        rows.append(
            "<tr>"
            f"<td>{html.escape(f.get('severity', ''))}</td>"
            f"<td><code>{html.escape(f.get('rule_id', ''))}</code></td>"
            f"<td>{html.escape(f.get('file', ''))}:{f.get('line', '')}:{f.get('column', '')}</td>"
            f"<td>{html.escape(f.get('symbol', ''))}</td>"
            f"<td>{html.escape(f.get('message', ''))}<br><small><code>{html.escape(f.get('evidence', ''))}</code></small></td>"
            f"<td>{html.escape(f.get('advice', ''))}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>C Static Analyzer Report</title>
<style>
body {{ font-family: system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif; margin: 2rem; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 0.55rem; vertical-align: top; }}
th {{ background: #f3f4f6; text-align: left; }}
code {{ white-space: pre-wrap; }}
</style>
</head>
<body>
<h1>C Static Analyzer Report</h1>
<p>Total findings: <strong>{payload.get('count', 0)}</strong></p>
<table>
<thead><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Symbol</th><th>Finding</th><th>Advice</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render analyzer JSON to HTML.")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    args.output.write_text(render(payload), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
