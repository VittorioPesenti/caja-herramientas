#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Decide si toca activar: al menos 11 h 30 min desde la última marca (activación cada 12 h)."""
import os
from datetime import datetime, timedelta, timezone

FORCE = os.environ.get("FORCE", "no") == "si"
PATH = "rate_last_run.txt"


def main():
    due = True
    if not FORCE and os.path.exists(PATH):
        try:
            raw = open(PATH, encoding="utf-8").read().strip()
            last = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            due = datetime.now(timezone.utc) - last >= timedelta(hours=11, minutes=30)
        except Exception:
            due = True
    print("run=" + ("yes" if due else "no"))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("run=" + ("yes" if due else "no") + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
