"""
title: xLog Session
author: Danny Fetter
version: 0.1.0
description: Log the current chat session to the vault xLog with model-summarized state changes and a large, parked-and-restored Approve/Revise editor. Drafts park server-side under vault/xlog/._pending-<chat_id>.md and autosave to the browser, so leaving/switching chats never loses them; re-clicking the button restores the draft instead of regenerating. Writes via the Open Terminal API so the file lands in the terminal's filesystem.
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

# ---------------------------------------------------------------------------
# Why v0.1.0 replaced the native {"type": "input"} popup:
#
# * The native input dialog takes only {title, message, placeholder, value,
#   type} — there is no size/height option, so it is always a fixed small
#   box. A 40-line entry never fits it.
# * It is bound to the live WebSocket session for the open chat view. Leave
#   the chat, close the tab, or switch sections and the call errors or times
#   out; the 0.0.5 code then wrote the unreviewed draft blindly.
#
# v0.1.0 therefore uses:
#   1. A custom editor injected with {"type": "execute"} — a tall, resizable,
#      expandable textarea rendered in the page itself.
#   2. A server-side parked draft (through the same Open Terminal API that
#      writes the xLog) plus browser localStorage autosave on every keystroke.
#      Re-clicking the button restores the parked draft instead of generating
#      a new summary.
#   3. Disconnects never write. The draft stays parked and re-opens on click.
# ---------------------------------------------------------------------------

_EDITOR_JS_TEMPLATE = r"""
(function() {
    try {
        var CHAT_KEY = __CHAT_KEY_JSON__;
        var INITIAL = __INITIAL_JSON__;
        var SERVER_EPOCH = __SERVER_EPOCH__;
        var LS_KEY = 'xlogDraft:' + CHAT_KEY;
        var RESTORED_FROM_BROWSER = false;

        function loadBrowserDraft() {
            try {
                var raw = localStorage.getItem(LS_KEY);
                if (!raw) return null;
                var parsed = JSON.parse(raw);
                if (!parsed || typeof parsed.text !== 'string') return null;
                return parsed;
            } catch (e) { return null; }
        }
        function saveBrowserDraft(text) {
            try {
                var now = Date.now();
                localStorage.setItem(LS_KEY, JSON.stringify({ text: text, saved_at: now }));
                return now;
            } catch (e) { return null; }
        }
        function clearBrowserDraft() {
            try { localStorage.removeItem(LS_KEY); } catch (e) {}
        }

        var startText = INITIAL;
        var browserDraft = loadBrowserDraft();
        if (browserDraft && (browserDraft.saved_at || 0) > SERVER_EPOCH) {
            startText = browserDraft.text;
            RESTORED_FROM_BROWSER = true;
        }

        var existing = document.getElementById('xlog-editor-overlay');
        if (existing) existing.remove();

        var overlay = document.createElement('div');
        overlay.id = 'xlog-editor-overlay';
        overlay.style.cssText = 'position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,0.55);display:flex;align-items:center;justify-content:center;padding:16px;box-sizing:border-box;';

        var panel = document.createElement('div');
        panel.style.cssText = 'background:#fff;color:#111;width:min(980px,100%);height:62vh;display:flex;flex-direction:column;border-radius:12px;box-shadow:0 18px 60px rgba(0,0,0,0.35);overflow:hidden;font-family:system-ui,sans-serif;';

        var header = document.createElement('div');
        header.style.cssText = 'display:flex;align-items:center;gap:8px;padding:12px 14px;border-bottom:1px solid #e5e5e5;flex-wrap:wrap;';
        var title = document.createElement('strong');
        title.textContent = 'Log Session — review & edit';
        title.style.fontSize = '15px';
        header.appendChild(title);

        var badge = document.createElement('span');
        badge.style.cssText = 'font-size:12px;padding:2px 8px;border-radius:999px;background:#eef2ff;color:#3730a3;';
        badge.textContent = RESTORED_FROM_BROWSER
            ? 'Restored from your last edit (browser autosave)'
            : 'New draft — parked on the server';
        header.appendChild(badge);

        var spacer = document.createElement('span');
        spacer.style.flex = '1';
        header.appendChild(spacer);

        var meta = document.createElement('span');
        meta.style.cssText = 'font-size:12px;color:#666;';
        header.appendChild(meta);

        function styleBtn(btn, primary) {
            btn.style.cssText = 'cursor:pointer;border:1px solid ' + (primary ? '#2563eb' : '#ccc') +
                ';background:' + (primary ? '#2563eb' : '#fff') + ';color:' + (primary ? '#fff' : '#111') +
                ';border-radius:8px;padding:7px 13px;font-size:13px;';
            return btn;
        }
        var expandBtn = styleBtn(document.createElement('button'), false);
        expandBtn.type = 'button';
        expandBtn.textContent = 'Expand';
        header.appendChild(expandBtn);
        panel.appendChild(header);

        var ta = document.createElement('textarea');
        ta.value = startText;
        ta.spellcheck = true;
        ta.style.cssText = 'flex:1 1 auto;min-height:320px;width:100%;box-sizing:border-box;border:0;outline:none;resize:vertical;padding:14px;font:15px/1.55 system-ui,sans-serif;white-space:pre-wrap;';
        panel.appendChild(ta);

        var footer = document.createElement('div');
        footer.style.cssText = 'display:flex;align-items:center;gap:8px;padding:12px 14px;border-top:1px solid #e5e5e5;flex-wrap:wrap;';

        var submitBtn = styleBtn(document.createElement('button'), true);
        submitBtn.type = 'button';
        submitBtn.textContent = 'Submit & write to xLog';
        var parkBtn = styleBtn(document.createElement('button'), false);
        parkBtn.type = 'button';
        parkBtn.textContent = 'Park & close (keep draft)';
        var discardBtn = styleBtn(document.createElement('button'), false);
        discardBtn.type = 'button';
        discardBtn.textContent = 'Discard draft';
        var hint = document.createElement('span');
        hint.style.cssText = 'flex:1;font-size:12px;color:#666;';
        hint.textContent = 'Every keystroke autosaves. Leaving the chat is safe — click Log Session again to resume.';
        footer.appendChild(submitBtn);
        footer.appendChild(parkBtn);
        footer.appendChild(discardBtn);
        footer.appendChild(hint);
        panel.appendChild(footer);

        overlay.appendChild(panel);
        document.body.appendChild(overlay);

        function updateMeta() {
            var lines = ta.value.split('\n').length;
            var words = (ta.value.trim().match(/\S+/g) || []).length;
            meta.textContent = lines + ' lines · ' + words + ' words';
        }
        ta.addEventListener('input', function() { updateMeta(); saveBrowserDraft(ta.value); });
        updateMeta();

        var expanded = false;
        expandBtn.addEventListener('click', function() {
            expanded = !expanded;
            panel.style.height = expanded ? '90vh' : '62vh';
            expandBtn.textContent = expanded ? 'Shrink' : 'Expand';
        });

        return new Promise(function(resolve) {
            function finish(decision, clearBrowser) {
                if (clearBrowser) clearBrowserDraft();
                overlay.remove();
                resolve({ decision: decision, text: ta.value, saved_at: Date.now() });
            }
            submitBtn.addEventListener('click', function() { finish('submit', true); });
            parkBtn.addEventListener('click', function() { finish('park', false); });
            discardBtn.addEventListener('click', function() {
                if (window.confirm('Discard this parked draft? The next click will generate a fresh summary.')) {
                    finish('discard', true);
                }
            });
            overlay.addEventListener('keydown', function(e) {
                if (e.key === 'Escape') finish('park', false);
            });
            ta.focus();
        });
    } catch (err) {
        return { decision: 'error', error: String(err) };
    }
})();
"""


def _valve(valves, key, default=""):
    if isinstance(valves, dict):
        return valves.get(key, default)
    return getattr(valves, key, default)


def _vault_root(valves) -> str:
    return (_valve(valves, "vault_path", "") or "").strip().rstrip("/")


def _day_file_path(now, valves) -> str:
    return f"{_vault_root(valves)}/vault/xlog/{now.year}/{now.month:02d}/{now.strftime('%Y-%m-%d')}.md"


def _pending_path(vault_root: str, chat_key: str) -> str:
    """Flat file in the xlog dir (no new subdirectories to create)."""
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", str(chat_key or "global")) or "global"
    return f"{vault_root}/vault/xlog/._pending-{key}.md"


def _serialize_pending(text: str, chat_key: str, epoch: float, status: str = "parked") -> str:
    return (
        "---\n"
        f"status: {status}\n"
        f"chat_id: {chat_key}\n"
        f"saved_at_epoch: {int(epoch)}\n"
        f"saved_at: {datetime.fromtimestamp(epoch, ZoneInfo('America/New_York')).isoformat()}\n"
        "---\n\n"
        + (text.strip() + "\n" if status == "parked" and text.strip() else "")
    )


def _parse_pending(raw: Optional[str]):
    """Return (draft_text, saved_at_epoch) for a parked file, else None."""
    if not raw or not raw.strip():
        return None
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    meta = {}
    for idx, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = idx
            break
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    if end is None or meta.get("status") != "parked":
        return None
    body = "\n".join(lines[end + 1:]).strip()
    if not body:
        return None
    try:
        epoch = float(meta.get("saved_at_epoch") or 0)
    except (TypeError, ValueError):
        epoch = 0.0
    return body, epoch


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
        # body["chat_id"] is the chat; body["id"] is the pressed message.
        chat_key = (
            (body or {}).get("chat_id") or (body or {}).get("session_id") or "global"
        )
        await self._status(__event_emitter__, "Log Session: starting", done=False)

        # A parked draft wins over a fresh summary: returning to the button
        # resumes review instead of throwing the user's edits away.
        parked, parked_epoch = await self._load_pending(chat_key, valves, __user__)
        if parked:
            draft = parked
            draft_epoch = parked_epoch or 0.0
            await self._status(
                __event_emitter__,
                "Restored parked draft — no new summary generated",
                done=True,
            )
        else:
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

            await self._status(__event_emitter__, "Summary ready — parking draft", done=True)
            # Park BEFORE opening the editor. From here on, the draft exists
            # server-side even if the browser disappears.
            draft_epoch = await self._park_pending(
                draft, chat_key, valves, __user__
            )

        if _valve(valves, "skip_confirmation", False):
            approved = draft
        else:
            decision, approved = await self._review_editor(
                draft, draft_epoch, chat_key, __event_call__
            )
            if decision == "park":
                await self._park_pending(approved, chat_key, valves, __user__)
                await self._emit_parked_embed(__event_emitter__, approved)
                await self._status(
                    __event_emitter__,
                    "Draft parked — click Log Session again to resume",
                    done=True,
                )
                await self._notify(
                    __event_emitter__,
                    "info",
                    "Log Session: draft parked. Click the button again to resume editing.",
                )
                return None
            if decision == "discard":
                await self._clear_pending(chat_key, valves, __user__)
                await self._status(
                    __event_emitter__, "Draft discarded — nothing written", done=True
                )
                return None
            if decision in ("disconnected", "unavailable"):
                # Never auto-write an unreviewed draft. The parked file and
                # the browser autosave both hold it; re-clicking resumes.
                await self._status(
                    __event_emitter__,
                    "Editor closed before submit — draft parked, click Log Session again",
                    done=True,
                )
                await self._notify(
                    __event_emitter__,
                    "warning",
                    "Log Session: draft parked, nothing written yet. Click the button again to resume.",
                )
                return None

        if not approved or not approved.strip():
            await self._fail(__event_emitter__, "empty entry — nothing written")
            return False
        draft = approved.strip()

        await self._status(__event_emitter__, "Writing to vault xLog via Open Terminal…", done=False)
        now = datetime.now(ZoneInfo(_valve(valves, "zone", "America/New_York")))
        ok, detail = await self._write_xlog(draft, now, valves, __user__)
        if ok:
            await self._clear_pending(chat_key, valves, __user__)
            await self._clear_embeds(__event_emitter__)
            await self._status(__event_emitter__, detail, done=True)
            await self._notify(__event_emitter__, "success", "Log Session: " + detail)
            if _valve(valves, "remind_after_log", False):
                await self._remind_push(__event_emitter__, body)
        else:
            await self._fail(__event_emitter__, detail)
        return None

    # ---- parked drafts (server-side, via the Open Terminal API) ----

    def _terminal_config(self, valves, __user__):
        terminal_url = (_valve(valves, "terminal_url", "") or "").strip().rstrip("/")
        api_key = _valve(valves, "terminal_api_key", "") or ""
        if not terminal_url or not api_key or not _vault_root(valves):
            return None
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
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

    async def _load_pending(self, chat_key, valves, __user__):
        cfg = self._terminal_config(valves, __user__)
        if not cfg:
            return None, 0.0
        terminal_url, headers = cfg
        raw = await self._terminal_read(
            terminal_url, headers, _pending_path(_vault_root(valves), chat_key)
        )
        parsed = _parse_pending(raw)
        if not parsed:
            return None, 0.0
        return parsed

    async def _park_pending(self, text, chat_key, valves, __user__) -> float:
        cfg = self._terminal_config(valves, __user__)
        if not cfg or not (text or "").strip():
            return 0.0
        terminal_url, headers = cfg
        epoch = time.time()
        ok = await self._terminal_write(
            terminal_url,
            headers,
            _pending_path(_vault_root(valves), chat_key),
            _serialize_pending(text, chat_key, epoch),
        )
        return epoch if ok else 0.0

    async def _clear_pending(self, chat_key, valves, __user__):
        cfg = self._terminal_config(valves, __user__)
        if not cfg:
            return
        terminal_url, headers = cfg
        await self._terminal_write(
            terminal_url,
            headers,
            _pending_path(_vault_root(valves), chat_key),
            _serialize_pending("", chat_key, time.time(), status="cleared"),
        )

    # ---- editor ----

    async def _review_editor(self, draft, server_epoch, chat_key, event_call):
        """Show the tall editor. Returns (decision, text).

        decision is one of: submit, park, discard, disconnected, unavailable.
        Disconnected / unavailable / ambiguous results are NEVER submitted —
        the caller parks and waits for a re-click.
        """
        if not event_call:
            return "unavailable", draft
        code = (
            _EDITOR_JS_TEMPLATE.replace("__CHAT_KEY_JSON__", json.dumps(str(chat_key)))
            .replace("__INITIAL_JSON__", json.dumps(draft, ensure_ascii=False))
            .replace("__SERVER_EPOCH__", str(int(server_epoch or 0)))
        )
        try:
            result = await event_call({"type": "execute", "data": {"code": code}})
        except Exception:
            return "disconnected", draft
        if isinstance(result, dict):
            if result.get("error"):
                return "disconnected", draft
            decision = result.get("decision")
            text = result.get("text")
            if decision == "submit":
                return "submit", text if isinstance(text, str) and text.strip() else draft
            if decision == "park":
                return "park", text if isinstance(text, str) and text.strip() else draft
            if decision == "discard":
                return "discard", None
            # Unknown / error-shaped dict: keep the parked draft, don't write.
            return "disconnected", draft
        if isinstance(result, str) and result.strip():
            return "submit", result
        return "disconnected", draft

    async def _emit_parked_embed(self, emitter, draft):
        """Persist a read-only copy of the parked draft in the chat itself.

        Uses the short "embeds" name with replace=True (persisted to the DB
        and re-rendered on chat reopen); one parked embed, never a stack.
        """
        if not emitter:
            return
        escaped = html.escape(draft or "")
        html_doc = (
            "<!doctype html><html><body style='margin:0;font-family:system-ui,sans-serif;"
            "color:#111;background:#fff;'>"
            "<div style='padding:12px 14px;border-bottom:1px solid #e5e5e5;font-weight:600;'>"
            "Parked xLog draft — click Log Session again to edit in the large editor"
            "</div>"
            f"<pre style='margin:0;padding:14px;white-space:pre-wrap;word-break:break-word;"
            f"font:14px/1.55 system-ui,sans-serif;'>{escaped}</pre>"
            "</body></html>"
        )
        try:
            await emitter(
                {"type": "embeds", "data": {"embeds": [html_doc], "replace": True}}
            )
        except Exception:
            pass

    async def _clear_embeds(self, emitter):
        if not emitter:
            return
        try:
            await emitter({"type": "embeds", "data": {"embeds": [], "replace": True}})
        except Exception:
            pass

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
            if not (_valve(valves, "terminal_url", "") or "").strip():
                return False, "terminal_url valve is not set"
            if not (_valve(valves, "terminal_api_key", "") or ""):
                return False, "terminal_api_key valve is not set"
            return False, "vault_path valve is not set"
        terminal_url, headers = cfg
        path = _day_file_path(now, valves)
        zone = _valve(valves, "zone", "America/New_York")

        # 404 = new day file (safe to create). Transport errors / other
        # statuses must fail here — falling back to an empty draft would
        # overwrite the existing day file on write.
        read_status, existing, read_err = await self._terminal_read_status(
            terminal_url, headers, path
        )
        if read_status == 0:
            return False, f"read failed: {read_err}"
        if read_status not in (200, 404):
            return False, f"read failed: {read_err}"
        existing = existing or ""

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
        ok = await self._terminal_write(terminal_url, headers, path, content)
        if not ok:
            return False, "write failed: Open Terminal POST /files/write did not return 200"
        return True, f"wrote Session {next_num} to vault"
