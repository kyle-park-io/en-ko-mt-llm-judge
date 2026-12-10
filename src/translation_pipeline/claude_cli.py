"""Call Claude through the subscription's `claude -p`, isolated, optionally with images.

Isolation is the one measured for grading in studies/translation-quality-evaluation
(grade_production_drafts.py): no setting sources, hooks, CLAUDE.md, auto memory, slash
commands, session files or MCP servers, run from an empty folder. With images, only the
Read tool is enabled and the images are copied into that folder, so the model can open
them and nothing else of this machine is in reach. A page image read this way took 5.1 s
on 2026-12-03 (Pepper&Carrot E01P01, claude-sonnet-5-5).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

ENV = {**os.environ, "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
BASE_ARGS = ["claude", "-p", "--setting-sources", "", "--settings", '{"disableAllHooks":true}',
             "--disable-slash-commands", "--no-session-persistence", "--strict-mcp-config",
             "--output-format", "json"]
# One image call took 5.1 s and text grading calls had a median of 7.7 s (2026-12-03).
# 300 s is far above both; a call that long is treated as hung.
TIMEOUT_S = 300


@dataclass
class Reply:
    text: str
    seconds: float
    cost_usd: float | None
    usage: dict


def ask(prompt: str, *, model: str, system: str | None = None, images: dict[str, Path] | None = None) -> Reply:
    """images maps the file name the prompt uses (page.jpg) to the file to copy in."""
    with tempfile.TemporaryDirectory(prefix="claude-cli-") as tmp:
        for name, src in (images or {}).items():
            shutil.copyfile(src, Path(tmp) / name)
        args = [*BASE_ARGS, "--model", model, "--tools", "Read" if images else ""]
        if images:
            args += ["--allowedTools", "Read"]
        if system:
            args += ["--system-prompt", system]
        started = time.monotonic()
        r = subprocess.run(args, input=prompt, capture_output=True, text=True, cwd=tmp, env=ENV, timeout=TIMEOUT_S)
    seconds = time.monotonic() - started
    if r.returncode != 0:
        raise RuntimeError(f"claude -p exit {r.returncode}: {(r.stderr or r.stdout)[:200]}")
    d = json.loads(r.stdout)
    if d.get("is_error"):
        raise RuntimeError(f"claude -p error: {str(d.get('result'))[:200]}")
    return Reply(d["result"], seconds, d.get("total_cost_usd"), d.get("usage", {}))
