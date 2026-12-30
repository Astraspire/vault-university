"""
title: xLog Session
author: Danny Fetter
version: 0.2.0
description: Log the current chat session to the vault xLog (editable Approve/Revise dialog + append-only day-file write) with parked drafts: drafts save first to a JSON file in a sibling .xlog-pending directory beside the vault repo (never inside the vault), so closing the app or switching chats never loses one and re-clicking restores it instead of regenerating. The terminal API key is a password-masked valve (never in code); terminal host defaults to open-terminal with no default port. Writes append to the xLog day file via the Open Terminal API.
icon_url: data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9IiNlMDdhNWYiIHN0cm9rZS13aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSI0IiB5PSIzIiB3aWR0aD0iMTYiIGhlaWdodD0iMTgiIHJ4PSIyIi8+PHBhdGggZD0iTTggM3YxOCIvPjxwYXRoIGQ9Ik0xNCAxM2w0IDRNMTggMTNsLTQgNCIvPjwvc3ZnPg==
requirements: httpx
"""

import html
import json
import re
import time
from datetime import datetime
from typing import Any, Optional
from zoneinfo import ZoneInfo

from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

from open_webui.models.users import Users
from open_webui.utils.chat import generate_chat_completion

SYSTEM_PROMPT = (
    "You write a single concise xLog session entry for a personal assistant journal. "
    "Given the recent conversation and the previous logged entries, write ONE entry "
    "in plain prose covering what was done, the key decisions, the state, and any open "
    "loops. Be faithful to the conversation. Do not invent events. Do not use markdown "
    "headers. Keep it under 220 words. "
    "If the conversation is short or has little substance, write a brief 3-5 sentence entry."
)

# v0.2.0 — SECURITY release only. The review dialog is UNCHANGED from
# v0.1.5: the native {"type": "input"} Approve/Revise box, editable, Submit
# writes, Cancel discards. A read-full-then-confirm variant was tried and
# REJECTED: it removed the ability to revise the text (the core function
# of the review step) and the draft was not reliably readable behind the
# modal. The native input dialog's rows="3" height is hard-coded upstream
# in Open WebUI — no height parameter exists — so height is NOT changed
# here; only the key handling is: terminal_api_key is now a
# password-masked UserValve (never a default or literal), terminal host
# defaults to open-terminal with no default port, and non-local http://
# URLs are refused before any key is sent. Draft parking is unchanged.
# ---------------------------------------------------------------------------



# Hosts where plain http is acceptable: loopback and the internal
# Docker-network names this install uses. Any other host must be https —
# the Bearer key is a full-access credential. There is no default port:
# the host default is the Compose service name "open-terminal"; set the
# full URL (including your port) in the terminal_url valve.
_LOCAL_HTTP_HOSTS = {"localhost", "127.0.0.1", "::1", "open-terminal", "host.docker.internal"}


def _check_terminal_url(url: str) -> str:
    """Return an error message for an unsafe/ malformed terminal_url, else ""."""
    url = (url or "").strip()
    if not url:
        return "terminal_url valve is not set"
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "terminal_url must be a full http:// or https:// URL"
    if parsed.scheme == "http" and parsed.hostname.lower() not in _LOCAL_HTTP_HOSTS:
        return "terminal_url must use https:// for non-local hosts"
    return ""


def _valve(valves, key, default=""):
    if isinstance(valves, dict):
        return valves.get(key, default)
    return getattr(valves, key, default)


def _vault_root(valves) -> str:
    return (_valve(valves, "vault_path", "") or "").strip().rstrip("/")


def _day_file_path(now, valves) -> str:
    return f"{_vault_root(valves)}/vault/xlog/{now.year}/{now.month:02d}/{now.strftime('%Y-%m-%d')}.md"


def _pending_dir(vault_root: str) -> str:
    """Sibling of the vault repo, never inside it.

    vault_path is the vault repo root (e.g. <parent-dir>/<vault-name>),
    so pending drafts live in <parent-dir>/.xlog-pending/ — outside
    any git repo and outside the vault. Returns '' when there is no safe
    parent (shallow or missing vault_path); callers then fall back to
    browser-only autosave.
    """
    root = (vault_root or "").strip().rstrip("/")
    if not root or "/" not in root.rstrip("/").lstrip("/"):
        return ""
    parent = root.rsplit("/", 1)[0]
    if not parent or parent == root:
        return ""
    return parent + "/.xlog-pending"


def _pending_path(vault_root: str, chat_key: str) -> str:
    """Park path inside the sibling .xlog-pending — "" when unsafe.

    Chat keys are sanitized, and the result is verified to stay inside the
    park directory and outside the vault itself. Callers treat "" as
    "do not park" rather than writing anywhere else.
    """
    directory = _pending_dir(vault_root)
    if not directory:
        return ""
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", str(chat_key or "global")) or "global"
    path = f"{directory}/{key}.json"
    if not path.startswith(directory.rstrip("/") + "/") or "/vault/xlog/" in path:
        return ""
    return path


def _extract_text(response: Any) -> Optional[str]:
    if isinstance(response, str):
        return response.strip() or None
    if hasattr(response, "body"):
        try:
            response = json.loads(response.body.decode("utf-8"))
        except Exception:
            return None
    if not isinstance(response, dict):
        return None
    choices = response.get("choices")
    if isinstance(choices, list) and choices:
        first = choices[0] if isinstance(choices[0], dict) else {}
        message = first.get("message")
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
        text = first.get("text")
        if isinstance(text, str) and text.strip():
            return text.strip()
    output = response.get("output")
    if isinstance(output, list):
        parts = []
        for item in output:
            if not isinstance(item, dict):
                continue
            for key in ("content", "text"):
                val = item.get(key)
                if isinstance(val, str) and val.strip():
                    parts.append(val.strip())
                elif isinstance(val, list):
                    for piece in val:
                        if isinstance(piece, dict) and isinstance(
                            piece.get("text"), str
                        ):
                            parts.append(piece["text"].strip())
        if parts:
            return "\n".join(parts).strip()
    return None


class Action:
    class UserValves(BaseModel):
        model: str = Field(
            default="",
            description="Open WebUI model ID for the summary (empty = use this chat's model).",
        )
        zone: str = Field(
            default="America/New_York",
            description="IANA timezone for session timestamps.",
        )
        vault_path: str = Field(
            default="",
            description="Absolute path to the vault repo root in the Open Terminal / Machine file system (e.g. /path/to/your/vault).",
        )
        terminal_url: str = Field(
            default="http://open-terminal",
            description="Base URL of the Open Terminal API as reachable FROM the Open WebUI container. Host-only default (no default port): set the full URL including your port, e.g. http://open-terminal:8000 if that is your port. http:// is accepted only for loopback and internal Docker-network hosts; non-local hosts must use https://.",
        )
        terminal_api_key: str = Field(
            default="",
            description="Bearer token (OPEN_TERMINAL_API_KEY) for the Open Terminal API. Password-masked in Valves; masking hides it in the UI only — not encryption at rest.",
            json_schema_extra={"input": {"type": "password"}},
        )
        skip_confirmation: bool = Field(
            default=False,
            description="If true, skip the Approve/Revise step and write the summary directly.",
        )
        remind_after_log: bool = Field(
            default=False,
            description="If true, after the entry is written, send a message into the chat prompting the model to commit and push the vault repo.",
        )

    def __init__(self):
        self.valves = self.UserValves()

    async def action(
        self,
        body,
        __user__=None,
        __request__=None,
        __event_emitter__=None,
        __event_call__=None,
    ):
        valves = (__user__ or {}).get("valves") or self.valves
        # body["chat_id"] is the chat; body["id"] is the pressed message.
        chat_key = (
            (body or {}).get("chat_id") or (body or {}).get("session_id") or "global"
        )
        await self._status(__event_emitter__, "Log Session: starting", done=False)

        model = (_valve(valves, "model") or "").strip() or (
            body.get("model") or ""
        ).strip()
        if not model:
            await self._fail(__event_emitter__, "no model set")
            return False

        transcript = self._transcript(body)
        if not transcript:
            await self._fail(__event_emitter__, "no chat content to summarize")
            return False

        # Resume a parked draft BEFORE spending a model call. The parked
        # draft lives outside the vault (sibling .xlog-pending) and survives
        # closing the app; re-clicking re-opens it instead of regenerating.
        cfg = self._terminal_config(valves, __user__)
        resume = await self._load_pending(cfg, valves, chat_key) if cfg else None
        if resume:
            draft = resume[0]  # _load_pending returns (text, saved_at_ms)
            age = ""
            if resume[1]:
                minutes = max(0, int((time.time() * 1000 - resume[1]) // 60000))
                if minutes >= 1440:
                    age = f" (parked {minutes // 1440}d {minutes % 1440 // 60}h ago)"
                elif minutes >= 60:
                    age = f" (parked {minutes // 60}h {minutes % 60}m ago)"
                elif minutes > 0:
                    age = f" (parked {minutes}m ago)"
                else:
                    age = " (just parked)"
            await self._status(
                __event_emitter__, "Resuming parked draft…" + age, done=False
            )
        else:
            await self._status(__event_emitter__, "Summarizing conversation…", done=False)
            user = await self._get_user(__user__)
            summary_body = {
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": "PREVIOUS LOGGED ENTRIES\n(None yet)\n\nRECENT CONVERSATION\n"
                        + transcript,
                    },
                ],
                "stream": False,
            }
            draft = None
            if user:
                try:
                    response = await generate_chat_completion(
                        __request__, summary_body, user
                    )
                    draft = _extract_text(response)
                except Exception:
                    draft = None
            if not draft:
                await self._fail(__event_emitter__, "could not summarize this chat")
                return False
            # Park BEFORE the confirm dialog so closing the app mid-edit or
            # a failed write can never lose it. Cleared only on successful
            # append or Discard (see below).
            if cfg:
                await self._park_pending(cfg, valves, chat_key, draft)

        await self._status(__event_emitter__, "Summary ready", done=True)

        if _valve(valves, "skip_confirmation", False):
            approved = draft
        else:
            decision, approved = await self._confirm(draft, __event_call__)
            if decision == "discard":
                # Draft cleared by the user: erase the parked file here.
                if cfg:
                    await self._clear_pending(cfg, valves, chat_key)
                await self._status(
                    __event_emitter__, "Draft discarded — nothing written", done=True
                )
                return None
            if decision in ("disconnected", "unavailable"):
                # Never auto-write an unreviewed draft. The parked draft
                # holds it; re-clicking resumes.
                await self._status(
                    __event_emitter__,
                    "Editor closed before submit — draft kept, click Log Session again",
                    done=True,
                )
                await self._notify(
                    __event_emitter__,
                    "warning",
                    "Log Session: draft kept, nothing written yet. Click the button again to resume.",
                )
                return None

        if not approved or not approved.strip():
            await self._fail(__event_emitter__, "empty entry — nothing written")
            return False
        draft = approved.strip()

        # Re-park the submitted text first: if the write below fails, the
        # draft is restored from the park instead of a fresh summary.
        if cfg:
            await self._park_pending(cfg, valves, chat_key, draft)
        await self._status(__event_emitter__, "Writing to vault xLog via Open Terminal…", done=False)
        try:
            now = datetime.now(ZoneInfo(_valve(valves, "zone", "America/New_York")))
        except Exception:
            # OWUI containers can ship without tzdata: fall back to local
            # time rather than crash the append.
            now = datetime.now().astimezone()
        ok, detail = await self._write_xlog(draft, now, valves, __user__)
        if ok:
            # Appended to the xLog: only now erase the parked draft file.
            if cfg:
                await self._clear_pending(cfg, valves, chat_key)
            await self._status(__event_emitter__, detail, done=True)
            await self._notify(__event_emitter__, "success", "Log Session: " + detail)
            if _valve(valves, "remind_after_log", False):
                await self._remind_push(__event_emitter__, body)
        else:
            # Write failed: keep the parked draft so re-clicking restores it.
            await self._fail(__event_emitter__, detail)
        return None

    # ---- Open Terminal API: parked drafts + xLog day file ----
    # Parked drafts live in <parent-of-vault>/.xlog-pending/<chat>.json —
    # outside the vault. The only file this button ever writes INSIDE the
    # vault is the appended xLog day file. Parking failures are non-fatal:
    # the browser localStorage autosave still holds the draft.

    async def _load_pending(self, cfg, valves, chat_key):
        """Return (draft, epoch) for a parked draft, else None."""
        if not cfg:
            return None
        path = _pending_path(_vault_root(valves), chat_key)
        if not path:
            return None
        try:
            raw = await self._terminal_read(cfg[0], cfg[1], path)
            if not raw:
                return None
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get("status") != "parked":
                return None
            text = data.get("draft")
            if not isinstance(text, str) or not text.strip():
                return None
            return text, int(data.get("saved_at") or 0)
        except Exception:
            return None

    async def _park_pending(self, cfg, valves, chat_key, draft):
        if not cfg or not draft or not draft.strip():
            return
        path = _pending_path(_vault_root(valves), chat_key)
        if not path:
            return
        payload = {
            "status": "parked",
            "chat_id": str(chat_key),
            "saved_at": int(time.time() * 1000),
            "draft": draft,
        }
        try:
            await self._terminal_write(
                cfg[0], cfg[1], path,
                json.dumps(payload, ensure_ascii=False),
            )
        except Exception:
            pass  # browser autosave still holds it; never fail an action on parking

    async def _clear_pending(self, cfg, valves, chat_key):
        """Erase the parked draft — only on successful append or Discard.

        The Open Terminal API has no delete endpoint, so clearing rewrites
        the same outside-vault file as status 'cleared' (no draft text),
        which _load_pending refuses to restore. Same path, no new files.
        """
        if not cfg:
            return
        path = _pending_path(_vault_root(valves), chat_key)
        if not path:
            return
        payload = {
            "status": "cleared",
            "chat_id": str(chat_key),
            "saved_at": int(time.time() * 1000),
        }
        try:
            await self._terminal_write(
                cfg[0], cfg[1], path,
                json.dumps(payload),
            )
        except Exception:
            pass

    def _terminal_config(self, valves, __user__):
        terminal_url = (_valve(valves, "terminal_url", "") or "").strip().rstrip("/")
        if _check_terminal_url(terminal_url):
            return None
        api_key = _valve(valves, "terminal_api_key", "") or ""
        if not terminal_url or not api_key or not _vault_root(valves):
            return None
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        # Multi-user Open Terminal requires X-User-Id on every request
        # (v0.0.5, unchanged through v0.1.4: pending writes succeeded with it).
        user_id = (__user__ or {}).get("id")
        if user_id:
            headers["X-User-Id"] = user_id
        return terminal_url, headers

    async def _terminal_read(self, terminal_url, headers, path):
        status, content, _err = await self._terminal_read_status(
            terminal_url, headers, path
        )
        return content if status == 200 else None

    async def _terminal_read_status(self, terminal_url, headers, path):
        """Return (http_status_or_0, content_or_None, error_string).

        Distinguishes 'file does not exist yet' (404 -> safe to create) from
        a transport failure (status 0 -> caller must NOT overwrite blindly).
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    f"{terminal_url}/files/read", params={"path": path}, headers=headers
                )
                if resp.status_code == 200:
                    return 200, self._read_body(resp), ""
                return resp.status_code, None, f"HTTP {resp.status_code}"
        except Exception as exc:
            return 0, None, f"{exc.__class__.__name__}: {exc}"

    async def _terminal_write(self, terminal_url, headers, path, content):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{terminal_url}/files/write",
                    json={"path": path, "content": content},
                    headers=headers,
                )
            return resp.status_code == 200
        except Exception:
            return False

    # ---- editor ----

    async def _confirm(self, draft, event_call):
        """Native Approve/Revise dialog (the proven v0.0.5 write path).

        Returns (decision, text):
          - "submit", edited text: dialog submitted -> write it.
          - "discard", None: dialog cancelled -> nothing written.
          - "disconnected" / "unavailable": dialog never returned (timeout,
            app closed, missing event_call) -> the draft stays parked and
            re-opens on the next click; never written blindly.
        The v0.1.0 execute-based tall editor was removed because its
        Promise resolution never came back as a write in the live install.
        """
        if not event_call:
            return "unavailable", draft
        try:
            result = await event_call(
                {
                    "type": "input",
                    "data": {
                        "title": "Log Session — Approve / Revise",
                        "message": "Review and edit below, then Submit to write. Leaving it as-is and Submitting writes the entry; Cancel discards it. The draft is parked outside the vault either way — re-click the button to resume if you close this.",
                        "placeholder": "",
                        "value": draft,
                    },
                }
            )
        except Exception:
            return "disconnected", draft
        if isinstance(result, dict) and result.get("error"):
            return "disconnected", draft
        if result is None or result is False:
            return "discard", None
        if isinstance(result, str) and result.strip():
            return "submit", result
        return "disconnected", draft


    # ---- helpers ----

    def _status(self, emitter, text, done=False):
        async def _emit():
            if not emitter:
                return
            try:
                await emitter(
                    {
                        "type": "status",
                        "data": {"description": text, "done": done, "hidden": False},
                    }
                )
            except Exception:
                pass

        return _emit()

    async def _remind_push(self, emitter, body):
        """Show the push reminder in the chat and surface it as a follow-up
        suggestion, so the user can send it to the model with one click."""
        await self._status(emitter, "Log Session: sending push reminder", done=False)
        reminder = (
            "\n\n---\nxLog entry written. Reminder: commit and push the vault repo "
            "for this session's changes — run `git add -A && git commit && git push`, "
            "then verify `git status -sb` shows in sync."
        )
        try:
            await emitter({"type": "message", "data": {"content": reminder}})
        except Exception:
            pass
        try:
            await emitter(
                {
                    "type": "chat:message:follow_ups",
                    "data": {
                        "follow_ups": [
                            "Commit and push the vault repo for this session's changes."
                        ]
                    },
                }
            )
        except Exception:
            pass
        try:
            await emitter(
                {
                    "type": "notification",
                    "data": {
                        "type": "info",
                        "content": "Log written — push reminder ready below the message.",
                    },
                }
            )
        except Exception:
            pass

    def _notify(self, emitter, level, text):
        async def _emit():
            if not emitter:
                return
            try:
                await emitter(
                    {"type": "notification", "data": {"type": level, "content": text}}
                )
            except Exception:
                pass

        return _emit()

    def _fail(self, emitter, text):
        async def _run():
            await self._status(emitter, "Log Session: " + text, True)
            await self._notify(emitter, "error", "Log Session: " + text)

        return _run()

    async def _get_user(self, __user__):
        user_id = (__user__ or {}).get("id")
        if not user_id:
            return None
        try:
            return await Users.get_user_by_id(user_id)
        except TypeError:
            return Users.get_user_by_id(user_id)

    def _transcript(self, body):
        messages = (body or {}).get("messages") or []
        lines = []
        for message in messages[-40:]:
            role = message.get("role", "user")
            content = message.get("content")
            if isinstance(content, list):
                content = " ".join(
                    p.get("text", "") for p in content if isinstance(p, dict)
                )
            if isinstance(content, str) and content.strip():
                lines.append(f"{role}: {content.strip()}")
        return "\n\n".join(lines)

    def _read_body(self, resp):
        """Unwrap Open Terminal /files/read responses.

        For text files the endpoint returns JSON {path, content, total_lines};
        binary files come back as raw bytes. Return the plain text content,
        falling back to the raw body when the response is not that JSON.
        """
        content_type = resp.headers.get("content-type", "")
        if "application/json" in content_type or content_type == "":
            try:
                data = resp.json()
                if isinstance(data, dict) and isinstance(data.get("content"), str):
                    return data["content"]
            except Exception:
                pass
        return resp.text

    def _next_session(self, existing):
        numbers = [int(n) for n in re.findall(r"Session (\d+)", existing or "")]
        return (max(numbers) + 1) if numbers else 1

    async def _write_xlog(self, entry, now, valves, __user__):
        cfg = self._terminal_config(valves, __user__)
        if not cfg:
            url_err = _check_terminal_url(_valve(valves, "terminal_url", "") or "")
            if url_err:
                return False, url_err
            if not (_valve(valves, "terminal_api_key", "") or ""):
                return False, "terminal_api_key valve is not set"
            return False, "vault_path valve is not set"
        terminal_url, headers = cfg
        path = _day_file_path(now, valves)
        zone = _valve(valves, "zone", "America/New_York")

        # Read existing content first (v0.0.5 semantics: only a transport
        # failure blocks the write; any non-200 read is treated as a new
        # day file and the entry is written with a header).
        read_status, existing, read_err = await self._terminal_read_status(
            terminal_url, headers, path
        )
        if read_status == 0:
            return False, f"read failed: {read_err}"
        existing = existing or "" if read_status == 200 else ""

        next_num = self._next_session(existing)
        stamp = now.strftime("%Y-%m-%d %H:%M %Z")
        block = f"\n\n### Session {next_num} — {stamp}\n\n{entry.strip()}\n"
        content = (existing or "") + block
        if not existing:
            header = (
                "---\ntitle: xLog "
                + now.strftime("%Y-%m-%d")
                + "\nzone: "
                + zone
                + "\n---\n\n"
                + "# xLog — " + now.strftime("%Y-%m-%d") + "\n\n## Sessions\n"
            )
            content = header + block

        # Write to the terminal's filesystem via the Open Terminal API
        try:
            ok = await self._terminal_write(terminal_url, headers, path, content)
        except Exception as exc:
            return False, f"write failed: {exc.__class__.__name__}: {exc}"
        if not ok:
            return False, "write failed: Open Terminal POST /files/write did not return 200"
        return True, f"wrote Session {next_num} to vault"
