"""One place for model calls, so every stage parses replies the same way.

Backend is headless Claude Code (`claude -p`), which uses the local login and needs no API key.
Vision works by telling the model to Read the image file; cwd is the figure directory so the
prompt carries a bare filename.
"""
import json, random, re, subprocess, time
from common import CACHE


def extract_json(s):
    """First balanced {...} in the reply, tolerant of fences, trailing prose and raw newlines
    inside strings (which `claude -p` occasionally emits and json.loads rejects)."""
    i = s.find("{")
    while i != -1:
        depth, in_str, esc = 0, False, False
        for j in range(i, len(s)):
            c = s[j]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            elif c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    blob = s[i:j + 1]
                    for attempt in (blob, re.sub(r"(?<!\\)[\x00-\x1f]", " ", blob)):
                        try:
                            return json.loads(attempt, strict=False)
                        except json.JSONDecodeError:
                            pass
                    break
        i = s.find("{", i + 1)
    raise ValueError("no parsable JSON object in reply: " + s[:300])


def ask(prompt, img=None, model="sonnet", tries=5, timeout=900):
    """Returns (parsed_json, cost_usd).

    Retries on an unparsable reply and on a failed invocation, backing off with jitter: at the
    concurrency a full-corpus run needs, rate limiting is normal and a dropped paper is not.
    """
    tools = ""
    if img:
        prompt = re.sub(r"(Read|view|Look at) the (figure )?image( first)?",
                        lambda m: f"Use the Read tool to view the figure image at {img}", prompt, count=1)
        tools = "Read"
    last = None
    for attempt in range(tries):
        if attempt:
            time.sleep(min(60, 4 * 2 ** (attempt - 1)) * (0.5 + random.random()))
        r = subprocess.run(["claude", "-p", prompt, "--model", model, "--allowedTools", tools,
                            "--output-format", "json"], capture_output=True, text=True,
                           timeout=timeout, cwd=str(CACHE / "figs"))
        if r.returncode != 0:
            last = RuntimeError(r.stderr[-400:] or "claude exited nonzero"); continue
        if not r.stdout.strip():
            last = RuntimeError("empty reply"); continue
        out = json.loads(r.stdout)
        cost = out.get("total_cost_usd") or 0.0
        try:
            return extract_json(out["result"]), cost
        except ValueError as e:
            last = e
            prompt += "\n\nReturn ONLY a single JSON object. No prose, no code fences, no newlines inside string values."
    raise last
