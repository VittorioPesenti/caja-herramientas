#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Crea objetivos bajo el maestro configurado y los evalúa a N1100.

Cada worker crea la cantidad que le toca de una tanda de TOTAL (100 por
defecto), repartida entre WORKERS (15 por defecto). No imprime tokens.
"""
import json
import os
import random
import string
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
MASTER = os.environ.get("MASTER_NAME", "")
PASS = os.environ.get("CANDIDATE_PASS", "")
WORKER = int(os.environ.get("WORKER_INDEX", "0"))
WORKERS = int(os.environ.get("WORKER_COUNT", "15"))
TOTAL = int(os.environ.get("TANDA_TOTAL", "100"))
FIGHTS = int(os.environ.get("FIGHTS", "6"))
LOOK = os.environ.get("LOOK", "").strip()
UA = "search-worker/1.0"
FALLBACK = None
PENDING_PASS = []

if not BASE or not MASTER or not PASS:
    print(f"worker {WORKER}: missing config")
    sys.exit(1)

base_count = TOTAL // WORKERS
extra = TOTAL % WORKERS
COUNT = base_count + (1 if WORKER < extra else 0)


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path.lstrip("/"), data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", UA)
    if token:
        req.add_header("X-Token", token)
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


def fallback_opp():
    global FALLBACK
    if FALLBACK:
        return FALLBACK
    st, body = call("brute/" + MASTER)
    b = body.get("brute") or {}
    if b.get("name"):
        FALLBACK = {
            "name": b.get("name"),
            "level": b.get("level"),
            "look": b.get("look"),
            "real": True,
        }
    return FALLBACK


def play_fights(name, token, max_fights):
    st, body = call("brute/" + name, token=token)
    b = body.get("brute") or {}
    left = int(b.get("fightsLeft") or 0)
    done = 0
    for _ in range(min(max_fights, left)):
        st, arena = call("arena/" + name, token=token)
        rows = arena.get("rows") or []
        opp = None
        if rows:
            r = rows[0]
            opp = {
                "name": r.get("name"),
                "level": r.get("level"),
                "look": r.get("look"),
                "real": True,
            }
        if not opp:
            opp = fallback_opp()
        if not opp:
            break
        st, fight = call("fight/start", "POST", {"name": name, "opp": opp}, token)
        if st == 429:
            time.sleep(5)
            st, fight = call("fight/start", "POST", {"name": name, "opp": opp}, token)
        if st != 200 or not fight.get("fightId"):
            break
        call("fight/abandon", "POST", {"fightId": fight.get("fightId")}, token)
        for _ in range(6):
            st2, live = call("fight/" + str(fight.get("fightId")), token=token)
            if live.get("ended"):
                break
            time.sleep(0.3)
        done += 1
        time.sleep(2.4 + random.random() * 1.6)
    st, body = call("brute/" + name, token=token)
    b = body.get("brute") or {}
    return done, b.get("level"), b.get("xp"), b.get("fightsLeft")


def new_look():
    # Mismo algoritmo que el botón de dados del juego: sexo, ropa especial 20%
    # y 14 valores de aspecto/color al azar entre 0 y 99.
    first = random.choice([0, 1])
    second = 1 if random.random() < 0.2 else 0
    rest = [random.randrange(100) for _ in range(14)]
    return ";".join(str(x) for x in [first, second] + rest)


def new_name():
    # Tag Why_ + sufijo aleatorio para identificar a los nuevos alumnos.
    tag = os.environ.get("NAME_TAG", "Why_")
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return tag + suffix


def create_one(seq):
    body = None
    for _ in range(5):
        name = new_name()
        look = LOOK if LOOK and LOOK.lower() != "random" else new_look()
        st, body = call("create", "POST", {"name": name, "look": look, "master": MASTER, "clone": None})
        if st == 200 and body.get("brute") and body.get("token"):
            break
        if st in (429, 0):
            time.sleep(3 + random.random() * 3)
            continue
        err = str((body or {}).get("error") or "").replace(name, "<name>")[:160]
        print(f"worker {WORKER}: create {st} {err}")
        return None
    if not body or not body.get("brute") or not body.get("token"):
        print(f"worker {WORKER}: create failed")
        return None

    b = body["brute"]
    token = body["token"]
    bid = b.get("id")
    name = b.get("name")
    p = subprocess.run(["node", "scripts/evaluate_n1100.cjs", str(bid)], capture_output=True, text=True, timeout=60)
    try:
        ev = json.loads(p.stdout.strip())
    except Exception:
        print(f"worker {WORKER}: eval error")
        return None
    try:
        with open(f"stats_{WORKER}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "tier": ev.get("tier"),
                "agi100": ev.get("agi100"),
                "str100": ev.get("str100"),
                "spd100": ev.get("spd100"),
                "agi1100": ev.get("agi1100"),
                "str1100": ev.get("str1100"),
                "spd1100": ev.get("spd1100"),
                "agi_str_1100": ev.get("agi_str_1100"),
                "str_spd_1100": ev.get("str_spd_1100"),
                "felina": ev.get("felina"),
                "hercules": ev.get("hercules"),
                "max_skill": ev.get("max_skill"),
                "skills1100": ev.get("skills1100"),
                "completo": ev.get("completo"),
                "core_ok": ev.get("core_ok"),
                "implacable": ev.get("implacable"),
                "intocable": ev.get("intocable"),
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass
    tier = ev.get("tier")
    agi = int(ev.get("agi1100") or 0)
    strv = int(ev.get("str1100") or 0)
    # Todos los brutos quedan con la pass candidata para poder sumarlos al ciclo.
    time.sleep(0.3 + random.random() * 1.2)
    st_pw, _ = call("password", "POST", {"name": name, "password": PASS}, token)
    for _ in range(2):
        if st_pw == 200:
            break
        time.sleep(2)
        st_pw, _ = call("password", "POST", {"name": name, "password": PASS}, token)
    if tier:
        with open(f"candidate_{WORKER}_{seq}.txt", "w", encoding="utf-8") as f:
            json.dump({"name": name, "id": bid, "tier": tier, **ev}, f, ensure_ascii=False, indent=2)
        print(f"worker {WORKER}: CANDIDATO {tier} (id={bid}, pass={st_pw})")
    elif agi >= 780 or (agi >= 760 and strv >= 280):
        with open(f"near_{WORKER}_{seq}.txt", "w", encoding="utf-8") as f:
            json.dump({"name": name, "id": bid, "near": True, **ev}, f, ensure_ascii=False, indent=2)
        print(f"worker {WORKER}: CASI-S AGI={agi} STR={strv} missing={len(ev.get('missing') or [])} pass={st_pw}")
    elif strv >= 650 and ev.get("skills1100"):
        with open(f"highstr_{WORKER}_{seq}.txt", "w", encoding="utf-8") as f:
            json.dump({"name": name, "id": bid, "highstr": True, **ev}, f, ensure_ascii=False, indent=2)
        print(f"worker {WORKER}: STR ALTO STR={strv} AGI={agi} pass={st_pw}")
    else:
        print(f"worker {WORKER}: sin candidato")
    if FIGHTS > 0:
        try:
            fights_done, level_after, xp_after, fights_left = play_fights(name, token, FIGHTS)
        except Exception:
            fights_done, level_after, xp_after, fights_left = 0, b.get("level"), None, b.get("fightsLeft")
    else:
        fights_done, level_after, xp_after, fights_left = 0, b.get("level"), None, b.get("fightsLeft")
    if st_pw != 200:
        st_pw, _ = call("password", "POST", {"name": name, "password": PASS}, token)
    if st_pw != 200:
        PENDING_PASS.append((name, token))
    try:
        with open(f"all_{WORKER}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "name": name,
                "id": bid,
                "tier": tier,
                "look": b.get("look"),
                "password_set": st_pw == 200,
                "agi1100": ev.get("agi1100"),
                "str1100": ev.get("str1100"),
                "spd1100": ev.get("spd1100"),
                "skills1100": ev.get("skills1100"),
                "completo": ev.get("completo"),
                "core_ok": ev.get("core_ok"),
                "implacable": ev.get("implacable"),
                "intocable": ev.get("intocable"),
                "missing": ev.get("missing") or [],
                "max_skill": ev.get("max_skill"),
                "level_after": level_after,
                "xp_after": xp_after,
                "fights_done": fights_done,
                "fights_left": fights_left,
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass
    print(f"worker {WORKER}: luchas={fights_done} nivel={level_after}", flush=True)
    return tier


def human_state():
    st, body = call("human")
    if st != 200 or not isinstance(body, dict):
        return None
    return body


def main():
    print(f"worker {WORKER}: tanda={TOTAL} workers={WORKERS} count={COUNT}", flush=True)
    h = human_state()
    if h:
        print(
            f"worker {WORKER}: human on={bool(h.get('on'))} soft={bool(h.get('soft'))} "
            f"pass={bool(h.get('pass'))}",
            flush=True,
        )
        if h.get("on") and not h.get("soft") and not h.get("pass"):
            print(f"worker {WORKER}: verificacion humana activa; no se crea", flush=True)
            print(f"worker {WORKER}: hechos=0 candidatos=0", flush=True)
            return 3
    created = 0
    candidates = 0
    for seq in range(COUNT):
        tier = create_one(seq)
        if tier:
            candidates += 1
        created += 1
        if seq < COUNT - 1:
            time.sleep(0.5 + random.random())
    for name, token in PENDING_PASS:
        fixed = False
        for _ in range(6):
            st, _ = call("password", "POST", {"name": name, "password": PASS}, token)
            if st == 200:
                fixed = True
                break
            time.sleep(10)
        print(f"worker {WORKER}: pass {'fixed' if fixed else 'lost'}", flush=True)
    print(f"worker {WORKER}: hechos={created} candidatos={candidates}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
