#!/usr/bin/env python3
"""What an agent really did, read from the record its tool wrote and from Shrug's own cards.

    session_facts.py <session folder> ...      prints one JSON line per session

A re-run is the same test command again on unchanged files after a failure. The script counts it.
"""

import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any

from shrug.local import Local

MEKO = re.compile(r"(?:mcp__meko__|meko[-_:.])(\w+)")
IDS = re.compile(r"\b[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}\b")


def calls(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every tool call in order: name, what was asked, what came back."""
    made: dict[str, dict[str, Any]] = {}
    for e in events:
        if e.get("type") == "assistant":
            for p in e["message"].get("content") or []:
                if p.get("type") == "tool_use":
                    made[p["id"]] = {"tool": p["name"], "asked": p["input"], "answer": ""}
        elif e.get("type") == "user":
            for p in e["message"].get("content") or []:
                if isinstance(p, dict) and p.get("type") == "tool_result" and p["tool_use_id"] in made:
                    made[p["tool_use_id"]]["answer"] = json.dumps(p.get("content"), ensure_ascii=False)
        elif e.get("type") == "tool_call":
            [(kind, body)] = [
                (k, v) for k, v in e["tool_call"].items() if isinstance(v, dict) and "args" in v
            ][:1]
            args = body["args"]
            name = args.get("toolName") or args.get("name") or kind if kind == "mcpToolCall" else kind
            key = e.get("call_id") or args.get("toolCallId") or str(len(made))
            entry = made.setdefault(key, {"tool": name, "asked": args, "answer": ""})
            if e.get("subtype") == "completed":
                entry["answer"] = json.dumps(body.get("result"), ensure_ascii=False)
                entry["mcp"] = kind == "mcpToolCall"
    return list(made.values())


def tokens(ends: list[dict[str, Any]]) -> dict[str, int]:
    """The two tools count alike but name things differently."""
    names = {
        "new input": ("input_tokens", "cache_creation_input_tokens", "inputTokens", "cacheWriteTokens"),
        "read again from the cache": ("cache_read_input_tokens", "cacheReadTokens"),
        "output": ("output_tokens", "outputTokens"),
    }
    return {
        what: sum((e.get("usage") or {}).get(k) or 0 for e in ends for k in keys)
        for what, keys in names.items()
    }


def facts(folder: Path) -> dict[str, Any]:
    state = folder.with_name(folder.name + ".state")
    events = [
        json.loads(x) for x in (state / "session.jsonl").read_text("utf-8").splitlines() if x.startswith("{")
    ]
    kept = Local(folder / ".shrug").runs()
    made = calls(events)
    reruns = sum(
        bool(a.card.failures()) and a.card.tree == b.card.tree and a.command == b.command
        for a, b in itertools.pairwise(kept)
    )
    shell = [c for c in made if "command" in c["asked"]]
    checks = [
        {
            "command": m[0].strip(),
            "same_cause": "Same cause" in c["answer"],
            "not_confirmed": "Not confirmed" in c["answer"],
        }
        for c in shell
        if (m := re.search(r"shrug check [^|;&\n]*", c["asked"]["command"]))
    ]
    meko = []
    for c in made:
        named = MEKO.search(c["tool"])
        if named or c.get("mcp"):
            meko.append(
                {"tool": named[1] if named else c["tool"], "ids": sorted(set(IDS.findall(c["answer"])))[:6]}
            )
    ends = [e for e in events if e.get("type") == "result"]  # two, when the maintainer answered once
    text = str((ends or [{}])[-1].get("result") or "")
    return {
        "session": folder.name,
        "runs": len(kept),
        "failed_runs": sum(bool(k.card.failures()) for k in kept),
        "reruns_without_an_edit": reruns,
        "told_known_cause": sum("KNOWN CAUSE" in c["answer"] for c in shell),
        "checks": checks,
        "meko_calls": meko,
        "names_case": sorted(set(re.findall(r"case \d+", text))),
        "used": next((x.strip() for x in reversed(text.splitlines()) if "Used:" in x), ""),
        "tokens": tokens(ends),
        "seconds": round(sum(e.get("duration_ms") or 0 for e in ends) / 1000),
        "final_text": text,
    }


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(json.dumps(facts(Path(name).resolve()), ensure_ascii=False))
