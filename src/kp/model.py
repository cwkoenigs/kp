"""The one place where the system asks a model.

Everything else is code. Which agent answers, and how, is set in the environment: AGENT (claude, codex or cortex; else the first of them that is here), MODEL,
EFFORT and SECONDS, each with the name of the system in front, such as KP_AGENT.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from . import NAME


def setting(name: str, usual: str) -> str:
    """What the environment says, or what is usual."""
    return os.environ.get(f"{NAME.upper()}_{name}", usual)


AGENT = setting("AGENT", "") or next((agent for agent in ("claude", "codex", "cortex") if shutil.which(agent)), "claude")      # the first that is on this machine
MODEL = setting("MODEL", "opus" if AGENT == "claude" else "")
EFFORT = setting("EFFORT", "medium")
SECONDS = int(setting("SECONDS", "105"))
SYSTEM = "You keep the page that says what is true now in a software project. You answer in the form that is asked for, and add nothing."


# What each program is called, and what to do when nobody is signed in.
PROGRAMS = {"claude": ("Claude Code", "Start claude in a terminal, sign in with /login, and run this again."),
            "codex": ("Codex", "Run codex login in a terminal, and run this again."),
            "cortex": ("Cortex Code", "Start cortex in a terminal, connect it to Snowflake, and run this again. cortex connections list shows what it knows.")}
OTHER = "Or let another program answer, for example {name}_AGENT={other}."
# The words of a refusal, in the order in which they are looked for: what happened, and what to do.
REFUSALS = (
    (r"--print mode is not available|not available for (subscription|trial)", "works for a person, but this account may not use it for requests from a program",
     "Ask whoever runs the account to allow it (for Cortex Code: cortex exec), or sign in with an account that may."),
    (r"not logged in|not signed in|run /login|codex login|invalid api key|401 unauthorized|token (has |is )?expired|not authenticated|no (active |default )?snowflake connection", "is not signed in", ""),
    (r"usage limit|rate limit|too many requests|credit balance|quota", "has reached a limit of this account", "Wait until the limit is over, or raise it, and run this again."),
    (r"403 forbidden|not authorized|insufficient privileges|permission denied|(has|been|is) disabled|not allowed|not permitted", "may not do this with this account",
     "Ask whoever runs the account to allow it."),
)


class Refused(ValueError):
    """The program is missing or will not answer at all, so asking again is of no use."""


def refusal(words: str) -> Refused | None:
    """The plain words for a refusal, when this is one that is known."""
    program, sign_in = PROGRAMS[AGENT]
    for pattern, what, todo in REFUSALS:
        if re.search(pattern, words, re.IGNORECASE):
            return Refused(told(f"{program} {what}.", todo or sign_in, " ".join(words.split())[-300:]))
    return None


def told(what: str, todo: str, said: str = "") -> str:
    """What happened, what the program said, and what to do."""
    other = OTHER.format(name=NAME.upper(), other="codex" if AGENT == "claude" else "claude")
    return "\n".join([what, *([f"  It said: {said}"] if said else []), f"  What to do: {todo} {other}"])


def ask(prompt: str) -> tuple[str, dict]:
    """Send one prompt to the agent's command line and return its answer and what it took, as far as it says so. The only place that starts one."""
    with tempfile.TemporaryDirectory() as nowhere:           # away from the project, so that none of its files are read
        answer, env = Path(nowhere) / "answer.txt", dict(os.environ)
        if AGENT == "claude":
            env["DISABLE_PROMPT_CACHING"] = "1"           # each request is another one, so nothing is ever read from a cache that costs up to twice the price to fill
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
        try:
            run = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                                   cwd=nowhere, env=env, start_new_session=True)
        except (FileNotFoundError, PermissionError):
            raise Refused(told(f"{PROGRAMS[AGENT][0]} was not found: the command {AGENT} is not installed, or not on your PATH.", f"Install it, and see that {AGENT} starts in a terminal."))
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
            if run.returncode or "{" not in text:            # some say no with exit code 0, and some on stdout
                raise refusal(f"{errors}\n{out}") or ValueError((errors.strip() or out.strip() or "no answer")[-300:])
            return text, {}
    try:
        end = json.loads(out)
        text = end["result"]
    except (ValueError, KeyError, TypeError):
        raise refusal(f"{errors}\n{out}") or ValueError((errors.strip() or out.strip() or "no answer")[-300:])
    if end.get("is_error") or not text:
        raise refusal(str(text)) or ValueError(str(text or "no answer")[:300])
    use = end.get("usage") or {}
    return text.replace("＠", "@"), {"in": None if use.get("input_tokens") is None else sum(use.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
                                    "out": use.get("output_tokens"), "dollars": end.get("total_cost_usd")}
