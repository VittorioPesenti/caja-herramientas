#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Snapshot acumulado de los 3 clanes: nivel, fake pupils y stats N1100."""
import csv
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

BASE = os.environ.get("BASE_URL", "https://es.elbruto.my/api/").rstrip("/") + "/"
CLANS = [int(x) for x in os.environ.get("CLAN_IDS", "").split(",") if x.strip()]
HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = os.path.join(HERE, "evaluate_n1100.cjs")
OUT_CSV = os.path.join(os.path.dirname(HERE), "stats_clanes_acumuladas.csv")
OUT_MD = os.path.join(os.path.dirname(HERE), "stats_clanes_resumen.md")
UA = "clan-stats/1.0"


def call(path):
    req = urllib.request.Request(BASE + path.lstrip("/"))
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)}


def clan_members(cid):
    names = []
    page = 1
    while True:
        st, body = call(f"clan/{cid}?page={page}")
        if st != 200:
            break
        for row in body.get("rows", []):
            n = row.get("name")
            if n and n not in names:
                names.append(n)
        if page >= int(body.get("pages") or 1):
            break
        page += 1
    return names


def brute(name):
    st, body = call("brute/" + name)
    return body.get("brute") or {} if st == 200 else {}


def evaluate(bid):
    p = subprocess.run(
        ["node", EVAL, str(bid)],
        capture_output=True, text=True, timeout=60, cwd=os.path.dirname(HERE),
    )
    try:
        return json.loads(p.stdout.strip())
    except Exception:
        return {}


def previous_snapshot():
    latest = {}
    if not os.path.exists(OUT_CSV):
        return latest
    try:
        with open(OUT_CSV, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f, delimiter=";"):
                latest[row["bruto"]] = row
    except Exception:
        pass
    return latest


def main():
    names = []
    for cid in CLANS:
        for n in clan_members(cid):
            if n not in names:
                names.append(n)
    print(f"clanes={CLANS} miembros={len(names)}", flush=True)

    rows = []
    for i, name in enumerate(names, 1):
        b = brute(name)
        if not b:
            continue
        ev = evaluate(b.get("id"))
        rows.append({
            "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "bruto": name,
            "id": b.get("id"),
            "clan": (b.get("clan") or {}).get("name") or (b.get("clan") or {}).get("id"),
            "level": b.get("level"),
            "xp": b.get("xp"),
            "fake": b.get("fakePupils"),
            "agi1100": ev.get("agi1100"),
            "str1100": ev.get("str1100"),
            "spd1100": ev.get("spd1100"),
            "skills1100": ev.get("skills1100"),
            "tier": ev.get("tier"),
            "missing": ", ".join(ev.get("missing") or []),
            "max_skill": ev.get("max_skill"),
        })
        if i % 10 == 0:
            print(f"progress {i}/{len(names)}", flush=True)

    prev = previous_snapshot()
    existing = os.path.exists(OUT_CSV)
    with open(OUT_CSV, "a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [], delimiter=";")
        if not existing:
            w.writeheader()
        for r in rows:
            w.writerow(r)

    def num(v):
        try:
            return int(float(v or 0))
        except Exception:
            return 0

    total_fake = sum(num(r["fake"]) for r in rows)
    avg_level = sum(num(r["level"]) for r in rows) / max(1, len(rows))
    s = [r for r in rows if r["skills1100"] and num(r["agi1100"]) >= 760 and num(r["str1100"]) >= 280]
    skills = [r for r in rows if r["skills1100"]]
    top_agi = sorted(rows, key=lambda r: -num(r["agi1100"]))[:10]
    top_str = sorted(rows, key=lambda r: -num(r["str1100"]))[:10]
    delta_level = sum(num(r["level"]) - num(prev.get(r["bruto"], {}).get("level")) for r in rows)
    delta_fake = sum(num(r["fake"]) - num(prev.get(r["bruto"], {}).get("fake")) for r in rows)

    lines = [
        f"# Clanes — snapshot {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        f"- Miembros: **{len(rows)}**",
        f"- Nivel promedio: **{avg_level:.1f}**",
        f"- Fake pupils totales: **{total_fake:,}**",
        f"- Con todas las skills al 1100: **{len(skills)}**",
        f"- S actuales: **{len(s)}**",
    ]
    if prev:
        lines.append(f"- Delta vs snapshot anterior: niveles **{delta_level:+d}**, fake **{delta_fake:+,}**")
    else:
        lines.append("- Snapshot inicial (sin comparación previa)")
    lines += ["", "## S actuales", ""]
    for r in s:
        lines.append(f"- `{r['bruto']}`: AGI {r['agi1100']} / STR {r['str1100']} / SPD {r['spd1100']} — nivel {r['level']}")
    lines += ["", "## Top AGI1100", "", "| Bruto | AGI | STR | Nivel |", "|---|---:|---:|---:|"]
    for r in top_agi:
        lines.append(f"| `{r['bruto']}` | {r['agi1100']} | {r['str1100']} | {r['level']} |")
    lines += ["", "## Top STR1100", "", "| Bruto | STR | AGI | Nivel |", "|---|---:|---:|---:|"]
    for r in top_str:
        lines.append(f"| `{r['bruto']}` | {r['str1100']} | {r['agi1100']} | {r['level']} |")
    lines.append("")
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines[:12]))
    print(f"csv={OUT_CSV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
