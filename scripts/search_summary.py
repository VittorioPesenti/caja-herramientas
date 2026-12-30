#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resume candidatos y estadísticas de una tanda de búsqueda.

Los candidatos pueden incluir nombre; las estadísticas solo llevan números.
"""
import csv
import glob
import json
import os
import sys

OUT_CSV = "search_candidates.csv"
OUT_MD = "search_candidates.md"
OUT_STATS = "search_stats.md"
OUT_NEAR = "search_near.md"
OUT_HIGHSTR = "search_highstr.md"
OUT_ALL = "search_all.csv"


def load_stats(root):
    rows = []
    if not root:
        return rows
    for p in glob.glob(os.path.join(root, "**", "stats_*.jsonl"), recursive=True):
        try:
            for line in open(p, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
        except Exception:
            pass
    return rows


def load_all(root):
    rows = []
    if not root:
        return rows
    for p in glob.glob(os.path.join(root, "**", "all_*.jsonl"), recursive=True):
        try:
            for line in open(p, encoding="utf-8"):
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        except Exception:
            pass
    return rows


def write_all_csv(rows):
    with open(OUT_ALL, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["tier", "bruto", "id", "AGI1100", "STR1100", "SPD1100",
                    "skills1100", "Faltan", "SkillMax", "Nivel", "XP", "Luchas"])
        rows.sort(key=lambda r: ({"S": 0, "A": 1, "B": 2}.get(r.get("tier"), 9),
                                 -int(r.get("agi1100") or 0)))
        for r in rows:
            w.writerow([
                r.get("tier"), r.get("name"), r.get("id"),
                r.get("agi1100"), r.get("str1100"), r.get("spd1100"),
                r.get("skills1100"), ", ".join(r.get("missing") or []),
                r.get("max_skill"), r.get("level_after"), r.get("xp_after"),
                r.get("fights_done"),
            ])


def load_near(root):
    rows = []
    if not root:
        return rows
    for p in glob.glob(os.path.join(root, "**", "near_*.txt"), recursive=True):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if d.get("name"):
            rows.append(d)
    return rows


def near_markdown(rows):
    lines = ["# Búsqueda de brutos — casi-S", ""]
    if not rows:
        lines.append("Sin casi-S en esta tanda.")
        lines.append("")
        return lines
    rows.sort(key=lambda r: (-int(r.get("agi1100") or 0), -int(r.get("str1100") or 0)))
    lines.append(f"Casi-S guardados: **{len(rows)}**")
    lines.append("")
    lines.append("| Bruto | AGI1100 | STR1100 | SPD1100 | SkillMax | Faltan |")
    lines.append("|---|---:|---:|---:|---:|---|")
    for r in rows:
        missing = ", ".join(r.get("missing") or []) or "ninguna"
        lines.append(
            f"| `{r.get('name')}` | {r.get('agi1100')} | {r.get('str1100')} | "
            f"{r.get('spd1100')} | {r.get('max_skill')} | {missing} |"
        )
    lines.append("")
    return lines


def load_highstr(root):
    rows = []
    if not root:
        return rows
    for p in glob.glob(os.path.join(root, "**", "highstr_*.txt"), recursive=True):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if d.get("name"):
            rows.append(d)
    return rows


def highstr_markdown(rows):
    lines = ["# Búsqueda de brutos — STR alto con skills", ""]
    if not rows:
        lines.append("Sin brutos de STR alto en esta tanda.")
        lines.append("")
        return lines
    rows.sort(key=lambda r: -int(r.get("str1100") or 0))
    lines.append(f"STR alto guardados: **{len(rows)}**")
    lines.append("")
    lines.append("| Bruto | STR1100 | AGI1100 | SPD1100 | SkillMax |")
    lines.append("|---|---:|---:|---:|---:|")
    for r in rows:
        lines.append(
            f"| `{r.get('name')}` | {r.get('str1100')} | {r.get('agi1100')} | "
            f"{r.get('spd1100')} | {r.get('max_skill')} |"
        )
    lines.append("")
    return lines


def stats_markdown(rows):
    lines = ["# Búsqueda de brutos — distribución", ""]
    if not rows:
        lines.append("Sin estadísticas en esta tanda.")
        lines.append("")
        return lines
    tiers = {"S": 0, "A": 0, "B": 0, None: 0}
    for r in rows:
        t = r.get("tier")
        tiers[t] = tiers.get(t, 0) + 1
    skills = [r for r in rows if r.get("skills1100")]
    lines.append(f"- Evaluados: **{len(rows)}**")
    lines.append(f"- Tier S (AGI/STR + Implacable/Intocable ≤1100): **{tiers.get('S', 0)}** | sin tier {tiers.get(None, 0)}")
    lines.append(f"- Con todas las críticas al 1100: **{len(skills)}**")
    lines.append("")

    def table(title, rows2, key):
        lines.append(f"## {title}")
        lines.append("")
        if not rows2:
            lines.append("Sin datos.")
            lines.append("")
            return
        lines.append("| AGI100 | AGI1100 | STR1100 | SPD1100 | AGI-STR | SkillMax |")
        lines.append("|---:|---:|---:|---:|---:|---:|")
        for r in rows2:
            lines.append(
                f"| {r.get('agi100')} | {r.get('agi1100')} | {r.get('str1100')} | "
                f"{r.get('spd1100')} | {r.get('agi_str_1100')} | {r.get('max_skill')} |"
            )
        lines.append("")

    table("Top AGI1100 con críticas al 1100", sorted(
        skills, key=lambda r: -int(r.get("agi1100") or 0))[:10], "agi1100")
    table("Top STR1100 con críticas al 1100", sorted(
        skills, key=lambda r: -int(r.get("str1100") or 0))[:10], "str1100")
    table("Top AGI1100 sin filtro de críticas", sorted(
        rows, key=lambda r: -int(r.get("agi1100") or 0))[:10], "agi1100")
    return lines


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "candidatos"
    stats_root = sys.argv[2] if len(sys.argv) > 2 else "stats"
    near_root = sys.argv[3] if len(sys.argv) > 3 else "near"
    highstr_root = sys.argv[4] if len(sys.argv) > 4 else "highstr"
    all_root = sys.argv[5] if len(sys.argv) > 5 else "all"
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
        w.writerow(["tier", "bruto", "id", "AGI1100", "STR1100", "SPD1100", "AGI-STR", "STR-SPD",
                    "Implacable", "Intocable", "Completas", "SkillMax", "Fuera>1100"])
        for r in rows:
            n = r.get("niveles") or {}
            w.writerow([r.get("tier"), r.get("name"), r.get("id"), r.get("agi1100"), r.get("str1100"), r.get("spd1100"),
                        r.get("agi_str_1100"), r.get("str_spd_1100"),
                        r.get("implacable"), r.get("intocable"), r.get("skills1100"), r.get("max_skill"),
                        ", ".join(r.get("missing") or [])])
    lines = ["# Búsqueda de brutos — candidatos", "", f"Candidatos: **{len(rows)}**", ""]
    if rows:
        lines.append("| Tier | Bruto | AGI1100 | STR1100 | SPD1100 | Implacable | Intocable | Completas | SkillMax | Fuera>1100 |")
        lines.append("|---|---|---:|---:|---:|---:|---:|:---:|---:|---|")
        for r in rows:
            missing = ", ".join(r.get("missing") or []) or "ninguna"
            lines.append(
                f"| **{r.get('tier')}** | `{r.get('name')}` | {r.get('agi1100')} | {r.get('str1100')} | "
                f"{r.get('spd1100')} | {r.get('implacable')} | {r.get('intocable')} | "
                f"{'sí' if r.get('skills1100') else 'no'} | {r.get('max_skill')} | {missing} |"
            )
    else:
        lines.append("Sin candidatos en esta tanda.")
    lines.append("")
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(lines))

    stats = load_stats(stats_root)
    stats_lines = stats_markdown(stats)
    open(OUT_STATS, "w", encoding="utf-8").write("\n".join(stats_lines))

    near = load_near(near_root)
    near_lines = near_markdown(near)
    open(OUT_NEAR, "w", encoding="utf-8").write("\n".join(near_lines))

    highstr = load_highstr(highstr_root)
    highstr_lines = highstr_markdown(highstr)
    open(OUT_HIGHSTR, "w", encoding="utf-8").write("\n".join(highstr_lines))

    all_rows = load_all(all_root)
    write_all_csv(all_rows)

    print("candidatos:", len(rows), "stats:", len(stats), "casi:", len(near),
          "str_alto:", len(highstr), "todos:", len(all_rows))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        open(summary, "a", encoding="utf-8").write(
            "\n".join(lines + [""] + stats_lines + [""] + near_lines + [""] + highstr_lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
