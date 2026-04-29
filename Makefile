#!/usr/bin/env python3
"""Convert analyzer JSON into a minimal SARIF 2.1.0 report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def level(severity: str) -> str:
    return {"error": "error", "warning": "warning", "info": "note"}.get(severity, "warning")


def convert(payload: dict[str, Any]) -> dict[str, Any]:
    rules: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    for finding in payload.get("findings", []):
        rule_id = finding["rule_id"]
        rules.setdefault(
            rule_id,
            {
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {"text": finding.get("message", rule_id)},
                "help": {"text": finding.get("advice", "")},
            },
        )
        results.append(
            {
                "ruleId": rule_id,
                "level": level(finding.get("severity", "warning")),
                "message": {"text": finding.get("message", "")},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": finding.get("file", "")},
                            "region": {
                                "startLine": int(finding.get("line", 1)),
                                "startColumn": int(finding.get("column", 1)),
                                "snippet": {"text": finding.get("evidence", "")},
                            },
                        }
                    }
                ],
            }
        )
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "c-static-analyzer-debugger",
                        "informationUri": "https://github.com/your-name/c-static-analyzer-debugger",
                        "rules": list(rules.values()),
                    }
                },
                "results": results,
            }
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert analyzer JSON to SARIF.")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    args.output.write_text(json.dumps(convert(payload), indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
