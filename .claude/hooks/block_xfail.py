#!/usr/bin/env python3
"""PreToolUse hook: block Edit/Write/MultiEdit calls that skip, xfail or deselect tests.

Project rule (CLAUDE.md): only a human adds xfail, skip or skipif. A failing
property is a finding and must be reported, not silenced.

Checked files: *.py (tests, conftest.py, this hook itself) and the pytest config
files in CONFIG_FILES. Everything else (Markdown, CLAUDE.md, ...) passes, because
a marker in a document cannot skip a test.

Input: the tool call as JSON on stdin. Exit 2 blocks the call; stderr is sent to Claude.
Only the NEW content is checked (Write: content, Edit: new_string,
MultiEdit: every edits[].new_string), so removing a marker is still possible.

Not covered: writes through Bash, and weakening a property without a marker
(assume/reject, narrower strategies, looser tolerances). CLAUDE.md and review cover those.
"""
import json
import os
import re
import sys

CONFIG_FILES = {"pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini"}

# Markers and calls that skip a test or expect it to fail. Checked in .py and config files.
MARKER_PATTERNS = {
    "xfail": r"xfail",  # mark.xfail, pytest.xfail(), xfail_strict
    "mark.skip/skipif": r"\bmark\.skip",
    "pytest.skip()": r"\bpytest\.skip\b",
    "from pytest import skip": r"from\s+pytest\s+import[^\n]*\bskip\b",
    "importorskip": r"\bimportorskip\b",
    "unittest skip/expectedFailure": r"\bunittest\.skip|\bskip(?:If|Unless)\b|\bexpectedFailure\b",
    "pytest_deselected": r"\bpytest_deselected\b",
}

# Options that drop tests from a run. Checked only in config files.
CONFIG_PATTERNS = {
    "--deselect": r"--deselect\b",
    "--ignore": r"--ignore",
    "-k": r"(?:^|[\s\"'\[,])-k(?:[\s=\"']|$)",
}


def new_content(tool_name, tool_input):
    if tool_name == "Write":
        return [tool_input.get("content", "")]
    if tool_name == "Edit":
        return [tool_input.get("new_string", "")]
    if tool_name == "MultiEdit":
        return [e.get("new_string", "") for e in tool_input.get("edits", [])]
    return []


def patterns_for(path):
    name = os.path.basename(path)
    if name in CONFIG_FILES:
        return {**MARKER_PATTERNS, **CONFIG_PATTERNS}
    if name.endswith(".py"):
        return MARKER_PATTERNS
    return {}


def main():
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError as exc:
        # Exit 1 = non-blocking error: shown in the transcript, the call goes on.
        print(f"block_xfail.py: could not parse hook input: {exc}", file=sys.stderr)
        return 1

    tool_name = event.get("tool_name", "")
    tool_input = event.get("tool_input", {}) or {}
    path = tool_input.get("file_path", "") or ""
    texts = new_content(tool_name, tool_input)
    patterns = patterns_for(path)

    found = sorted(
        label for label, pattern in patterns.items()
        if any(re.search(pattern, text or "", re.MULTILINE) for text in texts)
    )
    if found:
        print(
            f"Blocked {tool_name} on {path}: new content contains {', '.join(found)}. "
            "Skipping, xfail-ing or deselecting tests is only allowed by a human. "
            "Report the failing property as a finding instead, and say why you thought it was needed.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())