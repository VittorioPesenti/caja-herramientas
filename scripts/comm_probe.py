#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sonda de comunidad: prueba variantes sin imprimir C, tokens ni nombres."""
import hashlib
import json
import os
import secrets
import string
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
C = os.environ.get("COMM_C", "")
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
IDX = int(os.environ.get("TARGET_INDEX", "-1"))
UA = "comm-probe/1.0"

if not BASE or not C or IDX < 0 or IDX >= len(TARGETS) or not TARGETS:
    print("missing config")
    raise SystemExit(1)

T = TARGETS[IDX]
NAME = T.get("name", "")
TOKEN = T.get("token", "")
PASSWORD = T.get("password", "")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path.lstrip("/"), data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", UA)
    if token:
        req.add_header("X-Token", token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read().decode("utf-8") or "{}"
            try:
                return r.status, json.loads(raw)
            except Exception:
                return r.status, {"raw": raw[:200]}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)}


def clean_error(j):
    if not isinstance(j, dict):
        return ""
    err = str(j.get("error") or j.get("message") or "")
    for s in (C, NAME, TOKEN, PASSWORD):
        if s:
            err = err.replace(s, "<x>")
    return err[:140]


def summary(st, j):
    if not isinstance(j, dict):
        return f"status={st}"
    out = f"status={st} keys={sorted(j.keys())}"
    rows = j.get("rows")
    if isinstance(rows, list):
        tr = [r for r in rows if isinstance(r, dict) and str(r.get("name", "")).lower() == NAME.lower()]
        out += f" rows={len(rows)} max={j.get('max')} full={j.get('full')} target_rows={len(tr)}"
        for r in tr:
            out += f" [rate={r.get('rate')} auto={r.get('auto')} every={r.get('every')}]"
    else:
        if "max" in j or "full" in j:
            out += f" max={j.get('max')} full={j.get('full')}"
        err = clean_error(j)
        if err:
            out += f" error={err}"
    return out


def fake_pupils():
    st, j = call("brute/" + urllib.parse.quote(NAME))
    if st != 200 or not isinstance(j, dict):
        return None
    return (j.get("brute") or {}).get("fakePupils")


def measure(seconds=20):
    f0 = fake_pupils()
    t0 = time.time()
    time.sleep(seconds)
    f1 = fake_pupils()
    if f0 is None or f1 is None:
        return None, None, None
    dt = time.time() - t0
    return f1 - f0, round((f1 - f0) / dt, 2), f1


def get_comm(c, v=None):
    qs = "?c=" + urllib.parse.quote(c)
    if v is not None:
        qs += "&v=" + urllib.parse.quote(v)
    return call("comm" + qs)


def target_rows(c):
    st, j = get_comm(c)
    rows = (j.get("rows") or []) if isinstance(j, dict) else []
    tr = [r for r in rows if isinstance(r, dict) and str(r.get("name", "")).lower() == NAME.lower()]
    return st, j, rows, tr


def add_and_speed(c, v, name):
    sta, ja = call("comm/add", "POST", {"c": c, "v": v, "name": name}, TOKEN)
    sts, js = call("comm/speed", "POST", {"c": c, "v": v, "name": name, "rate": 3}, TOKEN)
    return sta, sts, clean_error(ja) or clean_error(js)


def ensure_restored():
    st, j, rows, tr = target_rows(C)
    if not tr or max(int(r.get("rate") or 0) for r in tr) < 3:
        v = hashlib.sha256(("comm-v1:" + NAME).encode("utf-8")).hexdigest()[:24]
        sta, sts, err = add_and_speed(C, v, NAME)
        print(f"  restore add={sta} speed={sts} {err}")


def main():
    global TOKEN
    if PASSWORD:
        for _ in range(3):
            st, j = call("login", "POST", {"name": NAME, "password": PASSWORD})
            if st == 200 and j.get("token"):
                TOKEN = j["token"]
                break
            if st == 429:
                time.sleep(4)
                continue
            break
    if not TOKEN:
        print("no credential")
        return 1

    print("C meta:", "len=" + str(len(C)), "hex=" + str(all(ch in "0123456789abcdef" for ch in C.lower())),
          "alnum=" + str(C.isalnum()), "dash=" + str("-" in C), "under=" + str("_" in C))
    v1 = hashlib.sha256(("comm-v1:" + NAME).encode("utf-8")).hexdigest()[:24]
    vf = secrets.token_hex(12)

    st, j = get_comm(C)
    print("GET C        ", summary(st, j))
    st, j = get_comm(C, v1)
    print("GET C v1     ", summary(st, j))
    st, j = get_comm(C, vf)
    print("GET C vfresh ", summary(st, j))

    d, r, now = measure(15)
    print(f"baseline rate={r} delta={d} fake={now}")

    # 1) segundo v en la misma comunidad
    print("== mismo C, v nuevo ==")
    st, j = get_comm(C, vf)
    print(" pre ", summary(st, j))
    sta, sts, err = add_and_speed(C, vf, NAME)
    print(f" add={sta} speed={sts} {err}")
    for label, vv in (("C", None), ("v1", v1), ("vf", vf)):
        st, j = get_comm(C, vv)
        print(f" post {label} ", summary(st, j))
    d, r, now = measure(20)
    print(f"rate={r} delta={d} fake={now}")
    strm, jrm = call("comm/remove", "POST", {"c": C, "v": vf, "name": NAME}, TOKEN)
    print(f" remove status={strm} {clean_error(jrm)}")
    st, j, rows, tr = target_rows(C)
    print(" post-remove target_rows=", len(tr), "rates=", [x.get("rate") for x in tr])
    ensure_restored()

    # 2) variante de mayúsculas/minúsculas
    print("== mismo C, nombre con otra caja ==")
    variant = NAME.upper() if NAME.upper() != NAME else NAME.lower()
    v3 = secrets.token_hex(12)
    sta, ja = call("comm/add", "POST", {"c": C, "v": v3, "name": variant}, TOKEN)
    sts, js = call("comm/speed", "POST", {"c": C, "v": v3, "name": variant, "rate": 3}, TOKEN)
    print(f" variant add={sta} speed={sts} {clean_error(ja) or clean_error(js)}")
    st, j = get_comm(C, v3)
    rows = (j.get("rows") or []) if isinstance(j, dict) else []
    exact = sum(1 for x in rows if isinstance(x, dict) and x.get("name") == variant)
    print(" post v3 ", summary(st, j), "exact_variant_rows=", exact)
    if sta == 200:
        d, r, now = measure(20)
        print(f"rate={r} delta={d} fake={now}")
        strm, jrm = call("comm/remove", "POST", {"c": C, "v": v3, "name": variant}, TOKEN)
        print(f" remove variant status={strm} {clean_error(jrm)}")
    ensure_restored()

    # 3) C aleatoria con el mismo formato
    print("== C aleatoria ==")
    if all(ch in "0123456789abcdefABCDEF" for ch in C):
        rc = secrets.token_hex((len(C) + 1) // 2)[:len(C)]
    else:
        alphabet = string.ascii_letters + string.digits + "-_"
        rc = "".join(secrets.choice(alphabet) for _ in range(len(C)))
    vrc = secrets.token_hex(12)
    st, j = get_comm(rc, vrc)
    print(" rand GET ", summary(st, j))
    sta, ja = call("comm/add", "POST", {"c": rc, "v": vrc, "name": NAME}, TOKEN)
    sts, js = call("comm/speed", "POST", {"c": rc, "v": vrc, "name": NAME, "rate": 3}, TOKEN)
    print(f" rand add={sta} speed={sts} {clean_error(ja) or clean_error(js)}")
    if sta == 200 and sts == 200:
        st, j = get_comm(rc, vrc)
        print(" rand post ", summary(st, j))
        d, r, now = measure(20)
        print(f"rate={r} delta={d} fake={now}")
        strm, jrm = call("comm/remove", "POST", {"c": rc, "v": vrc, "name": NAME}, TOKEN)
        print(f" rand remove status={strm} {clean_error(jrm)}")

    # 4) carrera de varios add simultáneos en la misma C
    print("== carrera same C ==")
    N = 8
    barrier = threading.Barrier(N)
    def race(_):
        vv = secrets.token_hex(12)
        barrier.wait()
        sa, ja2 = call("comm/add", "POST", {"c": C, "v": vv, "name": NAME}, TOKEN)
        ss, js2 = call("comm/speed", "POST", {"c": C, "v": vv, "name": NAME, "rate": 3}, TOKEN)
        return vv, sa, ss
    with ThreadPoolExecutor(max_workers=N) as ex:
        res = list(ex.map(race, range(N)))
    print(" race add statuses", sorted(x[1] for x in res), "speed", sorted(x[2] for x in res))
    st, j, rows, tr = target_rows(C)
    print(" race post target_rows=", len(tr), "rates=", [x.get("rate") for x in tr], "total_rows=", len(rows))
    d, r, now = measure(20)
    print(f"rate={r} delta={d} fake={now}")
    for vv, _, _ in res:
        call("comm/remove", "POST", {"c": C, "v": vv, "name": NAME}, TOKEN)
    st, j, rows, tr = target_rows(C)
    print(" cleanup target_rows=", len(tr), "rates=", [x.get("rate") for x in tr])
    ensure_restored()

    # 5) tasa final tras restaurar
    d, r, now = measure(15)
    print(f"final rate={r} delta={d} fake={now}")
    print("DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
