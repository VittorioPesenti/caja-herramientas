#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reporte de ejemplo: resume los archivos data/result-*.json."""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report.md")


def main():
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "result-*.json"))):
        try:
            rows.append(json.load(open(path, encoding="utf-8")))
        except Exception:
            continue
    lines = ["# Reporte de workers", "", f"Resultados: **{len(rows)}**", ""]
    if rows:
        lines.append("| Worker | Target | Status |")
        lines.append("|---|---|---:|")
        for r in rows:
            lines.append(f"| {r.get('worker', '-')} | {r.get('target', '-')} | {r.get('status', '-')} |")
    else:
        lines.append("Sin resultados todavía.")
    lines.append("")
    open(OUT, "w", encoding="utf-8").write("\n".join(lines))
    print("reporte:", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
