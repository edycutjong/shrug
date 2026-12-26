"""Talks to Meko: the official MCP SDK over HTTP, and REST for lists, traces and withdrawal.

Every call is written to a log (time, tool, purpose, how long, ids; never the key, never the content), because
an allowance can be for the life of an account.
"""

from __future__ import annotations

import base64
import contextlib
import datetime
import hashlib
import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Generator
from pathlib import Path
from typing import Any, Protocol

CLOUD_MCP = "https://mcp.mekodata.ai/mcp"
CLOUD_API = "https://api.mekodata.ai/api/v1"
AGENT = "shrug/0.1"


class MekoError(Exception):
    """Meko answered, and the answer is an error."""


class MekoAway(MekoError):
    """No answer in time, or no connection."""


class MekoFull(MekoAway):
    """The allowance is used up. That is never the same as "nothing found"."""


class Link(Protocol):
    """What the rest of Shrug needs from Meko. Tests use a stand-in with the same two methods."""

    datapack: str
    where: str

    def call(self, tool: str, purpose: str, **args: Any) -> Any:
        """One MCP tool call, logged with its purpose."""

    def rest(self, method: str, path: str, purpose: str) -> Any:
        """One REST call, for what MCP does not offer."""

    def upload(self, name: str, content: bytes, conversation: str) -> str:
        """Puts a document into the knowledge base and returns its id."""


def setting(name: str, default: str = "") -> str:
    """From the environment, else from the file that holds the key (~/.config/meko/meko.env)."""
    if name in os.environ:
        return os.environ[name]
    path = Path(os.environ.get("SHRUG_MEKO_ENV", Path.home() / ".config" / "meko" / "meko.env"))
    with contextlib.suppress(OSError):
        for line in path.read_text("utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name:
                return value.strip().strip("\"'")
    return default


def error_of(answer: Any) -> str | None:
    """Meko sends some errors as a normal answer with an `error` field."""
    if isinstance(answer, dict) and answer.get("error"):
        e = answer["error"]
        return json.dumps(e) if isinstance(e, dict) else str(e)
    return None


def raise_for(text: str) -> None:
    low = text.lower()
    if any(
        w in low
        for w in ("quota", "allowance", "limit exceeded", "limit reached", "too many requests", "429")
    ):
        raise MekoFull(text[:300])
    raise MekoError(text[:300])


class Meko:
    """One open connection. Use it with `connect()`."""

    def __init__(
        self, portal: Any, session: Any, key: str, datapack: str, api: str, where: str, log: Path | None
    ):
        self._portal, self._session, self._key = portal, session, key
        self.datapack, self.api, self.where, self.log = datapack, api, where, log
        self.timeout = 30.0

    def _note(
        self, how: str, tool: str, purpose: str, t0: float, ids: dict[str, str], error: str = ""
    ) -> None:
        if self.log is None:
            return
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        ms = round((time.monotonic() - t0) * 1000)
        entry = {"time": now, "where": f"{self.where} {how}", "tool": tool, "purpose": purpose, "ms": ms}
        entry |= {"ok": not error, "ids": ids, **({"error": error[:300]} if error else {})}
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def call(self, tool: str, purpose: str, **args: Any) -> Any:
        import anyio

        args = {k: v for k, v in args.items() if v is not None}
        args.setdefault("datapack_id", self.datapack)
        t0 = time.monotonic()

        async def ask() -> Any:
            with anyio.fail_after(self.timeout):
                return await self._session.call_tool(tool, args)

        try:
            answer = self._portal.call(ask)
        except Exception as e:
            self._note("MCP", tool, purpose, t0, {}, repr(e))
            raise MekoAway(f"{tool}: {type(e).__name__}") from e
        text = "\n".join(c.text for c in answer.content if getattr(c, "text", None))
        try:
            value: Any = json.loads(text)
        except ValueError:
            value = text
        problem = text if getattr(answer, "isError", False) else error_of(value)
        ids = {}
        if isinstance(value, dict):
            keys = ("id", "message_id", "conversation_id", "artifact_id", "content_hash", "document_id")
            ids = {k: str(value[k]) for k in keys if value.get(k)}
        self._note("MCP", tool, purpose, t0, ids, problem or "")
        if problem:
            raise_for(problem)
        return value

    def rest(self, method: str, path: str, purpose: str) -> Any:
        t0, name = time.monotonic(), f"{method} {path.split('?')[0]}"
        headers = {"Authorization": f"Bearer {self._key}", "User-Agent": AGENT, "Accept": "application/json"}
        try:
            request = urllib.request.Request(self.api + path, method=method, headers=headers)
            with urllib.request.urlopen(request, timeout=self.timeout) as r:
                value = json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            text = f"{e.code} {e.read().decode(errors='replace')}"
            self._note("REST", name, purpose, t0, {}, text)
            if e.code >= 500:
                raise MekoAway(text[:300]) from e
            raise_for(text)
        except (OSError, ValueError, http.client.HTTPException) as e:
            self._note("REST", name, purpose, t0, {}, repr(e))
            raise MekoAway(f"{name}: {type(e).__name__}") from e
        self._note("REST", name, purpose, t0, {})
        return value.get("data", value) if isinstance(value, dict) else value

    def upload(self, name: str, content: bytes, conversation: str) -> str:
        """Puts a document into the knowledge base and waits until it is indexed. Returns its id."""
        digest = hashlib.sha256(content).hexdigest()
        ticket = self.call(
            "knowledgebase_upload_document",
            f"upload {name}",
            filename=name,
            size=len(content),
            content_hash=digest,
            content_head_base64=base64.b64encode(content[:3072]).decode(),
            conversation_id=conversation,
        )
        if not ticket.get("already_uploaded"):
            self._post_form(
                ticket.get("url") or ticket["upload_url"], ticket.get("fields") or {}, name, content
            )
        for _ in range(40):
            state = self.call(
                "knowledgebase_document_status",
                f"is {name} indexed yet",
                document_key=ticket["key"],
                conversation_id=conversation,
            )
            if state.get("state") == "completed":
                return str(ticket["key"])
            if state.get("state") in ("failed", "abandoned", "oversized"):
                raise MekoError(f"{name}: {state['state']}")
            time.sleep(3)
        raise MekoAway(f"{name}: not indexed after two minutes")

    def _post_form(self, url: str, fields: dict[str, str], name: str, content: bytes) -> None:
        mark = uuid.uuid4().hex
        body = b""
        for k, v in fields.items():
            body += f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        head = f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
        body += head.encode() + b"Content-Type: application/octet-stream\r\n\r\n" + content
        body += f"\r\n--{mark}--\r\n".encode()
        headers = {"Content-Type": f"multipart/form-data; boundary={mark}", "User-Agent": AGENT}
        t0 = time.monotonic()
        try:
            urllib.request.urlopen(
                urllib.request.Request(url, data=body, headers=headers), timeout=60
            ).close()
        except (OSError, http.client.HTTPException) as e:
            self._note("upload", "POST file", f"upload {name}", t0, {}, repr(e))
            raise MekoAway(f"upload of {name}: {type(e).__name__}") from e
        self._note("upload", "POST file", f"upload {name}", t0, {})


def switched_off() -> bool:
    return setting("SHRUG_MEKO") == "off" or not (setting("MEKO_API_KEY") and setting("SHRUG_DATAPACK"))


@contextlib.contextmanager
def connect(timeout: float = 30.0) -> Generator[Meko, None, None]:
    """Opens a connection. Raises MekoAway if there is none, or if no key or datapack is set."""
    if switched_off():
        raise MekoAway("Meko is not set up here (MEKO_API_KEY, SHRUG_DATAPACK)")
    try:
        from anyio.from_thread import start_blocking_portal
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
    except ImportError as e:
        raise MekoAway("install shrug[meko] to talk to Meko") from e
    key, mcp, api = (
        setting("MEKO_API_KEY"),
        setting("MEKO_MCP_URL", CLOUD_MCP),
        setting("MEKO_API_URL", CLOUD_API),
    )
    where = "Meko Cloud" if mcp == CLOUD_MCP else "local open-source Meko"
    log = Path(p) if (p := setting("SHRUG_MEKO_LOG")) else None

    @contextlib.asynccontextmanager
    async def opened() -> Any:
        headers = {"Authorization": f"Bearer {key}", "User-Agent": AGENT}
        async with (
            streamablehttp_client(mcp, headers=headers, timeout=timeout) as (r, w, *_),
            ClientSession(r, w) as session,
        ):
            await session.initialize()
            yield session

    with start_blocking_portal() as portal:
        t0 = time.monotonic()
        manager = portal.wrap_async_context_manager(opened())
        try:
            session = manager.__enter__()
        except BaseException as e:
            raise MekoAway(f"no connection after {time.monotonic() - t0:.0f} s: {type(e).__name__}") from e
        try:
            yield Meko(portal, session, key, setting("SHRUG_DATAPACK"), api, where, log)
        finally:
            with contextlib.suppress(Exception):
                manager.__exit__(None, None, None)
