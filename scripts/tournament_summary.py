#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resumen agregado del torneo. No imprime nombres, tokens ni hashes."""
import collections
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
EXTRA = json.loads(os.environ.get("EXTRA_TARGETS_JSON", "[]") or "[]")
_seen = {t.get("name") for t in TARGETS}
for t in EXTRA:
    if t.get("name") and t["name"] not in _seen:
        TARGETS.append(t)
        _seen.add(t["name"])
RAW_EXCLUDE = os.environ.get("EXCLUDE_HASHES", "")
EXCLUDE = {x.strip().lower() for x in RAW_EXCLUDE.split(",") if x.strip()}
UA = "tournament-summary/1.0"
if not BASE or not TARGETS or not EXCLUDE:
    print("missing config")
    raise SystemExit(1)


def call(path):
    last = None
    for attempt in range(5):
        req = urllib.request.Request(BASE + path, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            last = e.code
            if e.code == 429:
                time.sleep(2 + attempt * 2)
                continue
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}
        except Exception:
            last = 0
            time.sleep(1 + attempt)
    return last, {}


def fetch(enumerated):
    idx, item = enumerated
    name = item["name"]
    allowed = hashlib.sha256(name.encode("utf-8")).hexdigest() not in EXCLUDE
    st, j = call("tournament/" + urllib.parse.quote(name))
    return {"idx": idx, "name": name, "allowed": allowed, "st": st, "j": j}


def fight_stats(j):
    fights = j.get("fights") or []
    wins = 0
    loss = False
    for f in fights:
        if f.get("won"):
            wins += 1
        else:
            loss = True
    rounds = [f.get("round") for f in fights if isinstance(f.get("round"), int)]
    return {
        "fights": len(fights),
        "wins": wins,
        "lost": loss,
        "alive": len(fights) > 0 and not loss,
        "last_round": min(rounds) if rounds else None,
        "first_round": max(rounds) if rounds else None,
        "nextOpp": bool(j.get("nextOpp")),
        "stages": len(j.get("stages") or []),
    }


def main():
    with ThreadPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(fetch, list(enumerate(TARGETS))))
    ok = [r for r in rows if r["st"] == 200 and isinstance(r["j"], dict)]
    bad = [r for r in rows if not (r["st"] == 200 and isinstance(r["j"], dict))]
    print("total", len(rows), "allowed", sum(1 for r in rows if r["allowed"]),
          "excluded", sum(1 for r in rows if not r["allowed"]), "ok", len(ok), "bad", len(bad))
    if bad:
        print("bad_statuses", dict(collections.Counter(r["st"] for r in bad)))

    print("next_dist", dict(collections.Counter(str(r["j"].get("next")) for r in ok)))
    print("last_dist", dict(collections.Counter(str(r["j"].get("last")) for r in ok)))
    print("tier_dist", dict(sorted(collections.Counter(r["j"].get("tier") for r in ok).items(), key=lambda x: str(x[0]))))
    print("size_dist", dict(collections.Counter(r["j"].get("size") for r in ok)))
    print("paused_dist", dict(collections.Counter(r["j"].get("paused") for r in ok)))
    print("finalHour_dist", dict(collections.Counter(r["j"].get("finalHour") for r in ok)))

    # Registro para el proximo torneo
    for label, subset in (("allowed", [r for r in ok if r["allowed"]]), ("excluded", [r for r in ok if not r["allowed"]])):
        reg = sum(1 for r in subset if r["j"].get("registered"))
        print(f"registered_next_{label}", reg, "/", len(subset))

    # Torneos por fecha last
    dates = sorted({r["j"].get("last") for r in ok if r["j"].get("last")})
    for d in dates:
        sub = [r for r in ok if r["j"].get("last") == d]
        print("== last", d, "total", len(sub),
              "allowed", sum(1 for r in sub if r["allowed"]),
              "excluded", sum(1 for r in sub if not r["allowed"]))
        for label, ss in (("allowed", [r for r in sub if r["allowed"]]), ("excluded", [r for r in sub if not r["allowed"]])):
            stats = [fight_stats(r["j"]) for r in ss]
            if not stats:
                continue
            played = [x for x in stats if x["fights"] > 0]
            wins_hist = dict(collections.Counter(x["wins"] for x in stats))
            first_r = [x for x in stats if x["first_round"] is not None]
            first_winners = sum(1 for x in first_r if x["wins"] > 0)
            first_losers = sum(1 for x in first_r if x["lost"] and x["wins"] == 0)
            alive = sum(1 for x in stats if x["alive"])
            alive_next = sum(1 for x in stats if x["alive"] and x["nextOpp"])
            rounds_reached = dict(collections.Counter(x["last_round"] for x in played))
            stages_hist = dict(collections.Counter(x["stages"] for x in stats))
            print(f" {label}: con_peleas={len(played)}/{len(stats)} ganaron_alguna={sum(1 for x in stats if x['wins']>0)} "
                  f"perdieron_1a={first_losers} siguen_vivos={alive} vivos_con_nextOpp={alive_next} "
                  f"victorias_totales={sum(x['wins'] for x in stats)}")
            print(f"  wins_hist={wins_hist}")
            print(f"  last_round_hist={rounds_reached}")
            print(f"  stages_hist={stages_hist}")
            excluded_idx = [r["idx"] for r in rows if not r["allowed"]]
            print(f"  excluded_indices={excluded_idx}")
            alive_refs = [(r["idx"], r["j"].get("tier"), x["wins"], x["last_round"])
                          for r, x in zip(ss, stats) if x["alive"]]
            print(f"  alive_refs(idx,tier,wins,last_round)={alive_refs}")
            top_refs = [(r["idx"], r["j"].get("tier"), x["wins"], x["last_round"])
                        for r, x in zip(ss, stats) if x["wins"] >= 5]
            print(f"  top_refs(idx,tier,wins,last_round)={top_refs}")
            tiers = sorted({r["j"].get("tier") for r in ss}, key=lambda x: str(x))
            for t in tiers:
                tt = [fight_stats(r["j"]) for r in ss if r["j"].get("tier") == t]
                print(f"  tier {t}: n={len(tt)} con_peleas={sum(1 for x in tt if x['fights']>0)} "
                      f"victorias={sum(x['wins'] for x in tt)} vivos={sum(1 for x in tt if x['alive'])} "
                      f"max_wins={max((x['wins'] for x in tt), default=0)}")
    print("DONE")


if __name__ == "__main__":
    main()
