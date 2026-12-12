#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Worker de ejemplo.

Variables:
  TARGET_INDEX   índice del worker (lo pone la matriz)
  TARGETS_JSON   lista JSON de objetivos; si falta, usa config/targets.example.json
  DRY_RUN=1      no llama a la API, solo simula
"""
import json
import os
import sys

from api_client import call

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS_FILE = os.path.join(ROOT, "config", "targets.example.json")


def load_targets():
    raw = os.environ.get("TARGETS_JSON")
    if raw:
        return json.loads(raw)
    with open(TARGETS_FILE, encoding="utf-8") as f:
        return json.load(f)


def main():
    idx = int(os.environ.get("TARGET_INDEX", "0"))
    targets = load_targets()
    if not targets:
        print("No hay objetivos configurados.")
        return 0
    target = targets[idx % len(targets)]
    print(f"worker={idx} target={target}")
    if os.environ.get("DRY_RUN", "1") == "1":
        print("DRY_RUN=1: no se llama a la API.")
        return 0
    status, body = call("process", "POST", {"target": target})
    print("status", status, "body", body)
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", f"result-{idx}.json"), "w", encoding="utf-8") as f:
        json.dump({"target": target, "status": status, "body": body}, f, ensure_ascii=False, indent=2)
    return 0 if status == 200 else 1


if __name__ == "__main__":
    sys.exit(main())
