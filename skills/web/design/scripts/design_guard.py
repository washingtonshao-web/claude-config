#!/usr/bin/env python3
"""PreToolUse hook: remind Claude or Codex to load the design skill before it writes or publishes something Yang will look at.

Fires on Write/Edit of .html/.htm/.css/.svg files, Artifact publishes and publish_static_site. It stays silent once the
transcript shows that the text of the current SKILL.md reached the agent (Skill call, /design, or the file read); a path,
a skill list, a failed read or an older version of the rules does not count. Otherwise it adds a one-line reminder to the
agent's context. It never blocks the call. Codex sends file edits as apply_patch (paths in the
patch text) and gets the same hook through ~/.codex/hooks.json (wired by the ai-config sync). Wire it in ~/.claude/settings.json:
  "PreToolUse": [{"matcher": "^(Write|Edit|Artifact)$|__publish_static_site$",
                  "hooks": [{"type": "command", "command": "python \"$HOME/.claude/skills/design/scripts/design_guard.py\" 2>/dev/null || true", "timeout": 10}]}]
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

VISUAL_EXT = (".html", ".htm", ".css", ".svg")
RULES = Path(__file__).resolve().parents[1] / "SKILL.md"
PLAIN = re.compile(r"[ !#-%'-;=?-\[\]-~]{40,}")   # ASCII that every JSON writer stores unescaped
REMINDER = ("Design rules not loaded in this session. Before writing or publishing this visual output, invoke the "
            "`design` skill (Skill tool, skill: design) and follow it: kit fonts only (never SimSun), restraint list, "
            "maps.md for maps, review.md before delivery.")
CODEX_REMINDER = ("Design rules not loaded in this session. Before writing or publishing this visual output, read "
                  "~/.codex/skills/design/SKILL.md and its references/codex.md and follow them: kit fonts only (never SimSun), "
                  "restraint list, maps.md for maps, review.md before delivery.")
PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update) File: (.+)$", re.M)


def relevant(name: str, inp: dict) -> bool:
    if name in ("Write", "Edit"):
        return str(inp.get("file_path", "")).lower().endswith(VISUAL_EXT)
    if name == "apply_patch":  # Codex: the patch text names the files
        text = inp.get("command", "") if isinstance(inp, dict) else str(inp)
        text = " ".join(text) if isinstance(text, list) else str(text)
        return any(f.strip().lower().endswith(VISUAL_EXT) for f in PATCH_FILE.findall(text))
    if name == "Artifact":
        return inp.get("action", "publish") == "publish" and not inp.get("asset")
    return name.endswith("__publish_static_site")


def fingerprints(rules: str) -> list[bytes]:
    """One plain-ASCII stretch of every long line of the rules' body: together they show that the whole text was read."""
    body = re.sub(r"\A---\n.*?\n---\n", "", rules.replace("\r\n", "\n"), flags=re.S)
    runs = (PLAIN.findall(line) for line in body.splitlines())
    return [max(found, key=len).strip().encode() for found in runs if found]


def given_to_agent(line: bytes) -> bool:
    """A transcript row the agent received (tool result, skill text, user message), not one it wrote itself."""
    try:
        row = json.loads(line)
    except ValueError:
        return False
    if not isinstance(row, dict):
        return False
    if row.get("type") in ("user", "attachment"):   # Claude
        return True
    item = row.get("payload")
    if row.get("type") != "response_item" or not isinstance(item, dict):   # Codex
        return False
    return str(item.get("type", "")).endswith("_output") or (item.get("type") == "message" and item.get("role") != "assistant")


def was_read(data: bytes, prints: list[bytes]) -> bool:
    if any(p not in data for p in prints):
        return False
    missing = set(prints)
    for line in data.split(b"\n"):
        here = {p for p in missing if p in line}
        if here and given_to_agent(line):
            missing -= here
            if not missing:
                return True
    return False


def loaded(transcript: str, session: str, agent: str = "") -> bool:
    try:
        rules = RULES.read_text(encoding="utf-8")
        chats = [(Path(transcript).read_bytes(), session)]
    except OSError:
        return True  # can't tell: stay quiet rather than nag
    if agent:   # a subagent's own rows are in a file beside the session's
        try:
            own = Path(transcript).with_suffix("") / "subagents" / f"agent-{agent}.jsonl"
            chats.append((own.read_bytes(), session and f"{session}-{agent}"))
        except OSError:
            pass
    prints = fingerprints(rules)
    version = hashlib.sha256(rules.encode()).hexdigest()[:12]   # new rules: read them again
    for data, chat in chats:
        cache = Path(tempfile.gettempdir()) / "claude-design-guard" / f"{chat}-{version}.ok" if chat else None
        if cache and cache.exists():
            return True
        if was_read(data, prints):
            if cache:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text("1")
            return True
    return False


def main() -> None:
    try:
        ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except ValueError:
        return
    if os.environ.get("DESIGN_GUARD_OFF") or not relevant(ev.get("tool_name", ""), ev.get("tool_input") or {}):
        return
    if loaded(ev.get("transcript_path", ""), ev.get("session_id", ""), ev.get("agent_id", "")):
        return
    codex = "turn_id" in ev or ev.get("tool_name") == "apply_patch"
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                        "additionalContext": CODEX_REMINDER if codex else REMINDER}}))


if __name__ == "__main__":
    main()
