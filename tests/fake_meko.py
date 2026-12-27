"""A stand-in for Meko: the MCP tools and REST paths that Shrug uses, over real HTTP, kept in memory.

It copies what we saw on Meko Cloud on 25 December 2026 (evidence/spike): errors sent as a normal answer, a
search that may lag behind a write, one turn for a repeated seed. Tests with it are counted apart from the
ones that talk to a real Meko. Run it: python tests/fake_meko.py <port>
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import re
import sys
from typing import Any

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

PORT = int(sys.argv[1]) if __name__ == "__main__" else 0
mcp = FastMCP("fake", host="127.0.0.1", port=PORT, stateless_http=True, json_response=True, log_level="ERROR")
S: dict[str, Any] = {}


def reset() -> None:
    S.clear()
    S.update(
        conversations={},
        by_session={},
        memories={},
        shared={},
        docs={},
        files={},
        artifacts={},
        calls=[],
        log=[],
    )
    S.update(page=3, delay=0.0, quota=False, lag=0, forget_seed=False, down=False, refuse="")
    S.update(missed=False, slow_search=0.0, slow_list=0.0, broken_list=False, broken_artifact=False)


reset()


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]{3,}", text.lower()))


async def seen(tool: str, **args: Any) -> None:
    S["calls"].append([tool, args])
    await asyncio.sleep(S["delay"])


@mcp.tool()
async def conversation_create(
    datapack_id: str, agent_id: str = "", session_id: str = "", title: str = ""
) -> dict[str, Any]:
    await seen("conversation_create", agent_id=agent_id, session_id=session_id)
    key = (agent_id, session_id)
    if key not in S["by_session"]:
        cid = hashlib.md5(repr(key).encode()).hexdigest()
        S["by_session"][key] = cid
        S["conversations"][cid] = {"id": cid, "agent_id": agent_id, "title": title, "thread": []}
    return {"id": S["by_session"][key]}


@mcp.tool()
async def conversation_add_message(
    datapack_id: str, conversation_id: str, input: str, output: str,
    agent_id: str = "", seed: str = "", reasoning: str = "",
) -> dict[str, Any]:  # fmt: skip
    await seen("conversation_add_message", agent_id=agent_id, seed=seed)
    if S["refuse"] and S["refuse"] in input:
        return {"error": "this text is not accepted"}
    thread = S["conversations"][conversation_id]["thread"]
    mid = hashlib.md5(f"{conversation_id}{seed}".encode()).hexdigest()
    if S["forget_seed"] or all(m["message_id"] != mid for m in thread):
        thread.append({"message_id": mid, "input": input, "output": output, "reasoning": reasoning})
    return {"status": "accepted", "message_id": mid, "conversation_id": conversation_id}


@mcp.tool()
async def memory_add(datapack_id: str, conversation_id: str, text: str, agent_id: str = "") -> dict[str, Any]:
    await seen("memory_add", agent_id=agent_id)
    mid = f"m{len(S['memories']) + 1}"
    S["memories"][mid] = text
    return {"results": [{"id": mid, "memory": text}]}


@mcp.tool()
async def memory_get_by_id(datapack_id: str, conversation_id: str, memory_id: str) -> dict[str, Any]:
    await seen("memory_get_by_id")
    if memory_id not in S["memories"]:
        return {"error": "memory not found"}
    return {"id": memory_id, "memory": S["memories"][memory_id]}


@mcp.tool()
async def memory_search(
    datapack_id: str, conversation_id: str, query: str, agent_id: str = "", limit: int = 5
) -> dict[str, Any]:
    await seen("memory_search", agent_id=agent_id, query=query)
    return {"results": [{"id": k, "memory": v} for k, v in S["memories"].items()][:limit]}


@mcp.tool()
async def memory_promote(
    datapack_id: str, conversation_id: str, memory_ids: list[str], agent_id: str = ""
) -> dict[str, Any]:
    await seen("memory_promote", agent_id=agent_id, memory_ids=memory_ids)
    for m in memory_ids:
        S["shared"][m] = S["memories"].pop(m)
    return {"inserted_ids": memory_ids, "updated_ids": [], "not_found_ids": []}


@mcp.tool()
async def knowledgebase_search(
    datapack_id: str, conversation_id: str, query: str, agent_id: str = "", limit: int = 5
) -> dict[str, Any]:
    """Shared words, most first. The real search works by meaning; the tests don't rely on that."""
    await seen("knowledgebase_search", agent_id=agent_id, query=query)
    await asyncio.sleep(S["slow_search"])
    if S["quota"]:
        return {"error": "search quota exceeded for this account"}
    if S["missed"]:
        return {"results": [], "count": 0}
    if S["lag"] > 0:
        S["lag"] -= 1
        return {"results": [], "count": 0}
    rows, q = [], words(query)
    for k, text in [*S["shared"].items(), *S["docs"].items()]:
        score = len(q & words(text)) / max(len(q), 1)
        if score > 0:
            rows.append(
                {"id": k, "document_id": k, "chunk_text": text, "distance": 1.0, "rerank_score": score}
            )
    rows.sort(key=lambda r: -r["rerank_score"])
    return {"results": rows[:limit], "count": len(rows)}


def band(query: str) -> str:
    found = (len(words(query) & words(t)) for t in [*S["shared"].values(), *S["docs"].values()])
    return "high" if max(found, default=0) > 2 else "low"


@mcp.tool()
async def context_search(
    datapack_id: str,
    conversation_id: str,
    query: str,
    agent_id: str = "",
    limit: int = 5,
    force_source: str = "",
) -> dict[str, Any]:
    """The only kind of search that Meko's self-learning counts. An open one also finds other agents' runs."""
    await seen("context_search", agent_id=agent_id, query=query)
    rated = band(query) if force_source == "knowledge_base" else "high"
    S["log"].insert(0, {"id": f"log-{len(S['log'])}", "query": query, "band": rated})
    return {"results": [{"id": k, "memory": v} for k, v in S["memories"].items()][:limit]}


@mcp.tool()
async def selflearning_query_log(
    datapack_id: str, conversation_id: str, band: str = "low", page: int = 1
) -> dict[str, Any]:
    await seen("selflearning_query_log")
    rows = S["log"][(page - 1) * 10 : page * 10]
    return {"rows": rows, "page": page, "has_more": len(S["log"]) > page * 10}


@mcp.tool()
async def selflearning_verify(datapack_id: str, conversation_id: str, log_id: str) -> dict[str, Any]:
    await seen("selflearning_verify", log_id=log_id)
    [row] = [r for r in S["log"] if r["id"] == log_id]
    now = band(row["query"])
    said = "no_change" if now == row["band"] else "improved"
    return {
        "before": {"band": row["band"]},
        "after": {"band": now},
        "outcome": said,
        "top_results": [{"s": "knowledge_base"}],
    }


@mcp.tool()
async def knowledgebase_upload_document(
    datapack_id: str,
    filename: str,
    size: int,
    content_hash: str,
    conversation_id: str,
    content_head_base64: str,
) -> dict[str, Any]:
    await seen("knowledgebase_upload_document", filename=filename)
    key = f"u/{content_hash}/{filename}"
    url = f"http://127.0.0.1:{PORT}/upload"
    return {"key": key, "already_uploaded": key in S["docs"], "url": url, "fields": {"key": key}}


@mcp.tool()
async def knowledgebase_document_status(
    datapack_id: str, document_key: str, conversation_id: str
) -> dict[str, Any]:
    await seen("knowledgebase_document_status")
    return {"state": "completed" if document_key in S["docs"] else "pending"}


@mcp.tool()
async def knowledgebase_delete_document(
    datapack_id: str, document_id: str, conversation_id: str
) -> dict[str, Any]:
    await seen("knowledgebase_delete_document")
    del S["docs"][document_id]
    return {"chunks_deleted": 1, "document_id": document_id}


@mcp.tool()
async def artifact_put(
    datapack_id: str,
    filename: str,
    content_base64: str,
    content_type: str,
    conversation_id: str,
    agent_id: str = "",
) -> dict[str, Any]:
    await seen("artifact_put", filename=filename)
    digest = hashlib.sha256(base64.b64decode(content_base64)).hexdigest()
    S["artifacts"][digest] = {"content_hash": digest, "filename": filename, "content_base64": content_base64}
    return {"content_hash": digest, "filename": filename}


@mcp.tool()
async def artifact_get(
    datapack_id: str, content_hash: str, conversation_id: str, agent_id: str = ""
) -> dict[str, Any]:
    await seen("artifact_get", content_hash=content_hash)
    if S["broken_artifact"]:
        return {"error": "the artifact store failed"}
    found: dict[str, Any] | None = S["artifacts"].get(content_hash)
    return found or {"error": "artifact not found"}


@mcp.custom_route("/upload", methods=["POST"])
async def upload(r: Request) -> Response:
    form = await r.form()
    S["docs"][str(form["key"])] = (await form["file"].read()).decode()  # type: ignore[union-attr]
    return Response(status_code=204)


@mcp.custom_route("/control", methods=["POST"])
async def control(r: Request) -> Response:
    """For the tests: {"reset": true}, or values to set. Answers with everything it holds."""
    asked = await r.json()
    if asked.pop("reset", False):
        reset()
    for k, v in asked.items():
        S[k] = S[k] | v if isinstance(S[k], dict) else v
    return JSONResponse({k: v for k, v in S.items() if k != "by_session"})


def data(value: Any) -> Response:
    return JSONResponse({"data": value})


@mcp.custom_route("/api/v1/{path:path}", methods=["GET", "DELETE"])
async def api(r: Request) -> Response:
    path, q = r.path_params["path"], r.query_params
    if r.headers.get("authorization") != "Bearer test-key" or not r.headers.get("user-agent"):
        return JSONResponse({"error": "unauthorized"}, 401)
    if S["down"]:
        return JSONResponse({"error": "down"}, 503)
    if path.startswith("promoted-memories/") and r.method == "DELETE":
        return data({"deleted": S["shared"].pop(path.split("/")[1], None) is not None})
    if path == "promoted-memories":
        await asyncio.sleep(S["slow_list"])
        if S["broken_list"]:
            return JSONResponse({"error": "broken"}, 500)
        rows, size, page = list(S["shared"].items()), S["page"], int(q.get("page", 1))
        part = [{"id": k, "data": v} for k, v in rows[(page - 1) * size : page * size]]
        return data({"promoted_memories": part, "total_pages": max(1, -(-len(rows) // size))})
    if path.endswith("/conversations"):
        rows, start = list(S["conversations"].values()), int(q["offset"])
        part = [{k: c[k] for k in ("id", "agent_id", "title")} for c in rows[start : start + S["page"]]]
        return data({"conversations": part, "has_more": start + S["page"] < len(rows)})
    if m := re.search(r"/conversations/(\w+)$", path):
        c, start = S["conversations"][m[1]], int(q["messages_offset"])
        part = c["thread"][start : start + S["page"]]
        more = start + S["page"] < len(c["thread"])
        return data({"conversation": {"id": c["id"], "thread": part, "thread_has_more": more}})
    if path.endswith("/artifacts"):
        return data(
            {"items": [{"filename": a["filename"]} for a in S["artifacts"].values()], "has_more": False}
        )
    if path.endswith("/documents"):
        return data({"items": [{"document_id": k, "document_name": k} for k in S["docs"] if q["q"] in k]})
    return JSONResponse({"error": json.dumps(path)}, 404)


if __name__ == "__main__":
    uvicorn.run(mcp.streamable_http_app(), host="127.0.0.1", port=PORT, log_level="warning")
