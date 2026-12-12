"""
title: xLog Session
author: Danny Fetter
version: 0.0.5
description: Log the current chat session to the vault xLog with model-summarized state changes and Approve/Deny/Revise confirmation. Writes via the Open Terminal API so the file lands in the terminal's filesystem.
icon_url: data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9IiNlMDdhNWYiIHN0cm9rZS13aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSI0IiB5PSIzIiB3aWR0aD0iMTYiIGhlaWdodD0iMTgiIHJ4PSIyIi8+PHBhdGggZD0iTTggM3YxOCIvPjxwYXRoIGQ9Ik0xNCAxM2w0IDRNMTggMTNsLTQgNCIvPjwvc3ZnPg==
requirements: httpx
"""

import re
from datetime import datetime
from typing import Any, Optional
from zoneinfo import ZoneInfo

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


def _valve(valves, key, default=""):
    if isinstance(valves, dict):
        return valves.get(key, default)
    return getattr(valves, key, default)


def _extract_text(response: Any) -> Optional[str]:
    if isinstance(response, str):
        return response.strip() or None
    if hasattr(response, "body"):
        try:
            import json as _json

            response = _json.loads(response.body.decode("utf-8"))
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


def _day_file_path(now, valves) -> str:
    root = (_valve(valves, "vault_path", "") or "").strip().rstrip("/")
    return f"{root}/vault/xlog/{now.year}/{now.month:02d}/{now.strftime('%Y-%m-%d')}.md"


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
            description="Absolute path to the vault repo root IN THE OPEN TERMINAL FILESYSTEM (e.g. /home/b0f66bdc/SPECTRA-FOLDER/continuity-mds).",
        )
        terminal_url: str = Field(
            default="http://localhost:8000",
            description="Base URL of the Open Terminal API as reachable FROM the Open WebUI container.",
        )
        terminal_api_key: str = Field(
            default="",
            description="Bearer token (OPEN_TERMINAL_API_KEY) for the Open Terminal API.",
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

        await self._status(__event_emitter__, "Summary ready", done=True)

        if _valve(valves, "skip_confirmation", False):
            approved = draft
        else:
            approved = await self._confirm(draft, __event_call__)
        if not approved:
            await self._fail(__event_emitter__, "cancelled — nothing written")
            return False
        draft = approved.strip()
        if not draft:
            await self._fail(__event_emitter__, "empty entry — nothing written")
            return False

        await self._status(__event_emitter__, "Writing to vault xLog via Open Terminal…", done=False)
        now = datetime.now(ZoneInfo(_valve(valves, "zone", "America/New_York")))
        ok, detail = await self._write_xlog(draft, now, valves, __user__)
        if ok:
            await self._status(__event_emitter__, detail, done=True)
            await self._notify(__event_emitter__, "success", "Log Session: " + detail)
            if _valve(valves, "remind_after_log", False):
                await self._remind_push(__event_emitter__, body)
        else:
            await self._fail(__event_emitter__, detail)
        return None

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
        suggestion, so Danny can send it to the model with one click."""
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
        messages = body.get("messages") or []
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

    def _confirm(self, draft, __event_call__):
        async def _run():
            if not __event_call__:
                return draft
            try:
                result = await __event_call__(
                    {
                        "type": "input",
                        "data": {
                            "title": "Log Session — Approve / Revise",
                            "message": "Review and edit below, then Submit to write. Leaving it as-is and Submitting writes the entry; Cancel discards it.",
                            "placeholder": "",
                            "value": draft,
                        },
                    }
                )
            except Exception:
                return draft
            # Timeout / disconnected / no answer -> keep the draft and write it.
            if isinstance(result, dict) and result.get("error"):
                return draft
            # Explicit cancel (None / False) -> discard.
            if result is None or result is False:
                return None
            # Edited text -> write that.
            if isinstance(result, str):
                return result
            return draft

        return _run()

    def _read_body(self, resp):
        """Unwrap Open Terminal /files/read responses.

        For text files the endpoint returns JSON {path, content, total_lines};
        binary files come back as raw bytes. Return the plain text content,
        falling back to the raw body when the response is not that JSON.
        """
        import json as _json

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
        path = _day_file_path(now, valves)
        zone = _valve(valves, "zone", "America/New_York")
        terminal_url = (_valve(valves, "terminal_url", "") or "").strip().rstrip("/")
        api_key = _valve(valves, "terminal_api_key", "") or ""

        if not terminal_url:
            return False, "terminal_url valve is not set"
        if not api_key:
            return False, "terminal_api_key valve is not set"
        if not path:
            return False, "vault_path valve is not set"

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        # Multi-user Open Terminal requires X-User-Id on every request.
        user_id = (__user__ or {}).get("id")
        if user_id:
            headers["X-User-Id"] = user_id

        # Read existing content from the terminal's vault via the Open Terminal API.
        # /files/read returns JSON {path, content, total_lines} — unwrap it; the
        # raw text is only a fallback for non-JSON responses.
        existing = ""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    f"{terminal_url}/files/read",
                    params={"path": path},
                    headers=headers,
                )
                if resp.status_code == 200:
                    existing = self._read_body(resp)
        except Exception as exc:
            return False, f"read failed: {exc.__class__.__name__}: {exc}"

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
                "# xLog — " + now.strftime("%Y-%m-%d") + "\n\n## Sessions\n"
            )
            content = header + block

        # Write to the terminal's filesystem via the Open Terminal API
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{terminal_url}/files/write",
                    json={"path": path, "content": content},
                    headers=headers,
                )
                if resp.status_code != 200:
                    return False, f"write failed: HTTP {resp.status_code}: {resp.text[:200]}"
            return True, f"wrote Session {next_num} to vault"
        except Exception as exc:
            return False, f"write failed: {exc.__class__.__name__}: {exc}"
