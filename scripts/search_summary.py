#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resume los candidate.txt de una tanda de búsqueda."""
import csv
import glob
import json
import os
import sys

OUT_CSV = "search_candidates.csv"
OUT_MD = "search_candidates.md"


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "candidatos"
    rows = []
    for p in glob.glob(os.path.join(root, "**", "candidate*.txt"), recursive=True):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if d.get("name"):
            rows.append(d)
    rows.sort(key=lambda r: ({"S": 0, "A": 1, "B": 2}.get(r.get("tier"), 9), -int(r.get("agi1100") or 0)))
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["tier", "bruto", "id", "AGI100", "AGI1100", "STR1100", "SPD1100", "AGI-STR", "STR-SPD", "Felina", "Hercules", "SkillMax"])
        for r in rows:
            w.writerow([r.get("tier"), r.get("name"), r.get("id"), r.get("agi100"), r.get("agi1100"), r.get("str1100"), r.get("spd1100"),
                        r.get("agi_str_1100"), r.get("str_spd_1100"), r.get("felina"), r.get("hercules"), r.get("max_skill")])
    lines = ["# Búsqueda de brutos — candidatos", "", f"Candidatos: **{len(rows)}**", ""]
    if rows:
        lines.append("| Tier | Bruto | AGI100 | AGI1100 | STR1100 | SPD1100 | Felina | Hércules | SkillMax |")
        lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows:
            lines.append(f"| **{r.get('tier')}** | `{r.get('name')}` | {r.get('agi100')} | {r.get('agi1100')} | {r.get('str1100')} | {r.get('spd1100')} | {r.get('felina')} | {r.get('hercules')} | {r.get('max_skill')} |")
    else:
        lines.append("Sin candidatos en esta tanda.")
    lines.append("")
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(lines))
    print("candidatos:", len(rows))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        open(summary, "a", encoding="utf-8").write("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
