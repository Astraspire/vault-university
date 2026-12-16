---
name: vault-xlog
description: Log daily sessions to the vault xLog format (one file per day, organized by year/month).

metadata:
  author: Danny Fetter
  version: "2.5.0"
---
# Vault XLog Skill

## Purpose

Log daily sessions to the vault xLog format. This is the vault-specific logging system.

## THE BUTTON RULE — READ THIS FIRST

When the user prompts the agent to write the xLog — by button, by message, or by any other prompt — the agent writes the entry following the protocol below. The agent never writes an xLog entry unprompted. Otherwise, the agent reads the day-file for grounding and stays available. Source of truth is the workspace `vault-xlog` skill; this terminal folder is a mirror copy.

## The shared logging sink

`vault-xlog` is the one logging skill. Every other vault skill calls it, and it calls none of them:

*   **vault-course-builder** logs after it builds a course (its Step 12).
    
*   **vault-professor** logs after every lesson/segment ends (its Logging section).
    
*   **vault-linking** logs after it wires the vault (its Step 8).
    

If any of those skills runs, run `vault-xlog` too — the trail is what makes the vault persist across sessions. Log last, after the work is done and (for builder/professor) the course is linked.

## THE LOGGING STANDARD — link together with logging

Logging and linking run together: every xLog entry is accompanied by the `vault-linking` skill. After writing an entry, run vault-linking to tag and wire up every note or change the session produced, so notes, links, and the Comfort Index stay connected. The professor and course-builder skills follow the same pattern — they run vault-linking before/around their logging.

## THE LOGGING STANDARD — follow each line exactly

These rules are the correct way to timestamp, order, and insert session entries. Follow each line exactly.

### 1\. TIMESTAMP ZONE — the vault's configured zone is the source of truth

The vault's configured zone is set during setup (detected once, then recorded in `VAULT_ROOT/_templates/VAULT-CONFIG.md`). Compute the correct time with:

```bash
TZ="<VAULT_TZ>" date "+%Y-%m-%d %H:%M %Z"
```

*   If `VAULT-CONFIG.md` is missing the zone: detect the system's local zone with `date +%Z`, record it in `VAULT_ROOT/_templates/VAULT-CONFIG.md`, then use it.
    
*   The `date` field in the filename and the `HH:MM` in the session bullet both come from the `TZ=... date` command above — the source of truth for every timestamp.
    
*   When the command's date differs from an assumed date, use the command's date.
    

### 2\. FILE PATH — built from the vault-zone date

*   Path: `VAULT_ROOT/xlog/YYYY/MM/YYYY-MM-DD.md`
    
*   The `YYYY-MM-DD` is the vault-zone date from Step 1.
    
*   If the file is missing, create it with the exact front-matter + structure below.
    

### 3\. FILE STRUCTURE (create when the file is missing)

```markdown
---
title: "Month DD, YYYY"
date: YYYY-MM-DD
tags: [xlog, daily]
---

# Month DD, YYYY

## Sessions

## Notes

## Pending Items
1.
```

### 4\. SESSION BULLET FORMAT — exact

```
- [HH:MM TZ] Session N — <brief description>
```

*   `HH:MM` = 24-hour time from the vault-zone date command.
    
*   `Session N` = the next integer after the highest session number already in the file. Count existing `Session N` bullets. If the file is new, N = 1.
    
*   `<brief description>` = what actually happened, in factual, plain terms.
    

### 5\. INSERTION — entry goes under `## Sessions`, keep chronological order

*   Find the `## Sessions` header in the file.
    
*   Append the new bullet as the LAST bullet under `## Sessions`.
    
*   If existing entries are out of chronological order, place the new entry in its correct time position (after the last entry whose timestamp is earlier, before any entry whose timestamp is later).
    
*   The edit adds only the new bullet; existing entries stay exactly as they are.
    

### 6\. SESSION NUMBERING — global per-day counter

*   Session numbers increment across the entire day file. If the last entry is `Session 20`, the next is `Session 21`.
    
*   Each session number in the day file is unique.
    

## WRITING AN ENTRY (step-by-step — when prompted to log)

1.  Run `TZ="<VAULT_TZ>" date "+%Y-%m-%d %H:%M %Z"` — record the vault-zone date and time.
    
2.  Build the path `VAULT_ROOT/xlog/YYYY/MM/YYYY-MM-DD.md` from that date.
    
3.  Check if the file exists. If missing, create it with the structure in Step 3.
    
4.  Count existing `Session N` bullets. The new number = highest + 1.
    
5.  Append the bullet under `## Sessions` in correct chronological position (usually last).
    

## NOTES

*   Default behavior is READ the day-file for grounding; write only when prompted — never unprompted.
    
*   Keep entries concise and factual.
    
*   Always use the vault xLog path pattern: `VAULT_ROOT/xlog/YYYY/MM/YYYY-MM-DD.md`.
