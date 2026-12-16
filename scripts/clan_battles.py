#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Juega hasta 6 batallas a cada miembro de los 3 clanes.

No imprime nombres, tokens ni contraseñas. Usa TARGETS_JSON para las
credenciales y cae a la pass por defecto si falta alguna.
"""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("BASE_URL", "https://es.elbruto.my/api/").rstrip("/") + "/"
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
EXTRA_TARGETS = json.loads(os.environ.get("EXTRA_TARGETS_JSON", "[]") or "[]")
CLANS = [int(x) for x in os.environ.get("CLAN_IDS", "").split(",") if x.strip()]
DEFAULT_PASS = os.environ.get("DEFAULT_PASS", "")
UA = "clan-battles/1.0"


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


def login(name, password):
    st, body = call("login", "POST", {"name": name, "password": password})
    return body.get("token", "") if st == 200 else ""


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


def play_member(name, target):
    token = target.get("token", "") if target else ""
    password = target.get("password", "") if target else DEFAULT_PASS
    if not token and password:
        token = login(name, password)
    if not token:
        return 0, "no-cred"
    st, body = call("brute/" + name, token=token)
    b = body.get("brute") or {}
    if st in (401, 403) and password:
        token = login(name, password)
        if not token:
            return 0, "no-cred"
        st, body = call("brute/" + name, token=token)
        b = body.get("brute") or {}
    left = int(b.get("fightsLeft") or 0) if st == 200 else 0
    done = 0
    for _ in range(min(6, left)):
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
    return done, "ok"


def main():
    by_name = {}
    for t in TARGETS + EXTRA_TARGETS:
        if t.get("name"):
            by_name[t["name"]] = t
    members = []
    for cid in CLANS:
        for n in clan_members(cid):
            if n not in members:
                members.append(n)
    print(f"clanes={CLANS} miembros={len(members)}", flush=True)
    total = 0
    active = 0
    errors = 0

    def work(n):
        try:
            done, _ = play_member(n, by_name.get(n))
            return done
        except Exception:
            return -1

    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, done in enumerate(ex.map(work, members), 1):
            if done < 0:
                errors += 1
            else:
                total += done
                if done > 0:
                    active += 1
            if i % 10 == 0 or i == len(members):
                print(f"progress {i}/{len(members)} fights={total}", flush=True)
    print(f"result miembros={len(members)} con_batallas={active} batallas={total} errores={errors}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
