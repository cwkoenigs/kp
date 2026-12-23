"""The one place where the system asks a model.

Everything else is code. Which agent answers, and how, is set in the environment: AGENT (claude, codex or cortex), MODEL,
EFFORT and SECONDS, each with the name of the system in front, such as CORE_AGENT.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path

from . import NAME


def setting(name: str, usual: str) -> str:
    """What the environment says, or what is usual."""
    return os.environ.get(f"{NAME.upper()}_{name}", usual)


AGENT = setting("AGENT", "claude")
MODEL = setting("MODEL", "opus" if AGENT == "claude" else "")
EFFORT = setting("EFFORT", "medium")
SECONDS = int(setting("SECONDS", "105"))
SYSTEM = "You keep the page that says what is true now in a software project. You answer in the form that is asked for, and add nothing."


def ask(prompt: str) -> tuple[str, dict]:
    """Send one prompt to the agent's command line and return its answer and what it took, as far as it says so. The only place that starts one."""
    with tempfile.TemporaryDirectory() as nowhere:           # away from the project, so that none of its files are read
        answer = Path(nowhere) / "answer.txt"
        if AGENT == "claude":
            command = ["claude", "-p", "--model", MODEL, "--effort", EFFORT, "--safe-mode", "--setting-sources", "", "--strict-mcp-config", "--tools", "",
                       "--no-session-persistence", "--system-prompt", SYSTEM, "--output-format", "json"]
            prompt = prompt.replace("@", "＠")               # claude would open the file in "@/some/path"
        elif AGENT == "codex":
            command = ["codex", "exec", *(["--model", MODEL] if MODEL else []), "-c", f"model_reasoning_effort={EFFORT}", "--sandbox", "read-only",
                       "--skip-git-repo-check", "--ephemeral", "--output-last-message", str(answer), "-"]
            prompt = f"{SYSTEM}\n\n{prompt}"
        elif AGENT == "cortex":
            command = ["cortex", "exec", *(["--model", MODEL] if MODEL else []), "--effort", EFFORT, "--no-history", "--no-mcp", "--max-turns", "1",
                       "--output-last-message", str(answer)]
            prompt = f"{SYSTEM}\n\n{prompt}"
        else:
            raise ValueError(f"{NAME.upper()}_AGENT is {AGENT!r}; it can be claude, codex or cortex")
        run = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                               cwd=nowhere, start_new_session=True)
        try:
            out, errors = run.communicate(prompt, timeout=SECONDS)
        except subprocess.TimeoutExpired:
            raise ValueError(f"no answer in {SECONDS} seconds")
        finally:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(run.pid, signal.SIGKILL)           # and whatever it started
            run.wait()
        if AGENT != "claude":
            text = answer.read_text(encoding="utf-8") if answer.exists() else out
            if run.returncode or not text.strip():
                raise ValueError((errors.strip() or "no answer")[-300:])
            return text, {}
    try:
        end = json.loads(out)
        text = end["result"]
    except (ValueError, KeyError, TypeError):
        raise ValueError((errors.strip() or out.strip() or "no answer")[-300:])
    if end.get("is_error") or not text:
        raise ValueError(str(text or "no answer")[:300])
    use = end.get("usage") or {}
    return text.replace("＠", "@"), {"in": None if use.get("input_tokens") is None else sum(use.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
                                    "out": use.get("output_tokens"), "dollars": end.get("total_cost_usd")}
