#!/usr/bin/env python3
"""Meko's own decision trace of every decision that Shrug stored for some sessions.

traces.py <work folder> <target file> <session> ...
"""

import json
import sys
from pathlib import Path

from shrug.local import Local
from shrug.meko import connect
from shrug.scrub import scrub

if __name__ == "__main__":
    work, target, names = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]), sys.argv[3:]
    rows = []
    with connect() as link:
        for name in names:
            for sent in Local(work / name / ".shrug").lines("sent.jsonl"):
                if sent["kind"] != "decision":
                    continue
                path = f"/datapacks/{link.datapack}/conversations/{sent['conversation']}"
                path += f"/messages/{sent['message']}/decision-trace"
                trace = link.rest("GET", path, "why did this agent decide so")
                rows.append({"session": name, "where": link.where, **sent, "trace": trace})
    target.write_text("".join(scrub(json.dumps(r, ensure_ascii=False)) + "\n" for r in rows), "utf-8")
    print(f"{len(rows)} decision traces in {target}")
