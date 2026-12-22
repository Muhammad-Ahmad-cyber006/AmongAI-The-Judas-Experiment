# Optional language rendering. Structured game decisions remain authoritative.
import json
import os
import urllib.request
from concurrent.futures import Future
from functools import lru_cache
from pathlib import Path
from threading import Thread

from core.messages import ACCUSE, ADMIT, ANSWER, ASK, CHALLENGE, COUNTER, DEFEND, DENY, SAW, SHARE

API_FILE = Path(__file__).resolve().parents[1] / "api"

PLAIN = {
    SHARE: "I was in {r}.",
    SAW: "I saw {t} in {r}.",
    ACCUSE: "I think {t} is the Impostor.",
    DEFEND: "I am not the Impostor.",
    ASK: "{t}, where were you?",
    ANSWER: "{t}, I was in {r}.",
    DENY: "{t}, I am not the Impostor.",
    COUNTER: "{t}, I suspect you are the Impostor.",
    CHALLENGE: "{t}, what evidence do you have?",
    ADMIT: "{t}, I admit I am an Impostor.",
    "dodge": "{t}, I decline to answer.",
    "defend_other": "I do not think {t} is the Impostor.",
}


@lru_cache(maxsize=1)
def api_settings():
    # Read local key=value settings once. Environment variables override the file.
    settings = {}
    try:
        for line in API_FILE.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.partition("=")
            if sep and name.strip() in ("GEMINI_API_KEY", "GEMINI_MODEL"):
                settings[name.strip()] = value.strip()
    except (OSError, UnicodeError):
        pass
    return (
        os.getenv("GEMINI_API_KEY") or settings.get("GEMINI_API_KEY", ""),
        os.getenv("GEMINI_MODEL") or settings.get("GEMINI_MODEL") or "gemini-3.5-flash-lite",
    )


def message_parts(msg, names):
    fill = dict(t=names[msg.target] if msg.target is not None else "", r=msg.room or "")
    kind = msg.kind
    if kind == ANSWER and msg.room is None:
        kind = "dodge"
    elif kind == DEFEND and msg.target is not None:
        kind = "defend_other"
    return kind, fill


def plain_claim(msg, names):
    kind, fill = message_parts(msg, names)
    return PLAIN[kind].format(**fill)


def say(character, msg, names, use_llm=False):
    kind, fill = message_parts(msg, names)
    if use_llm:
        plain = PLAIN[kind].format(**fill)
        line = _llm(character.name, plain)
        if line:
            return line + " [" + plain + "]"
    options = character.words.get(kind, [PLAIN[kind]])
    return character.lines.pick(("say", kind), options).format(**fill)


def _request(prompt, timeout=5):
    key, model = api_settings()
    if not key or key == "YOUR_GEMINI_API_KEY":
        return None
    try:
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
            {"Content-Type": "application/json", "x-goog-api-key": key})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            parts = json.load(response)["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        # A failed optional API request must never interrupt the simulation.
        return None


def _short_line(line):
    return " ".join(line.split()) if isinstance(line, str) and 0 < len(line.strip()) <= 160 else None


def _llm(name, plain):
    prompt = (
        f"Write one short fictional social-deduction dialogue line in the voice of {name}. "
        "Use only the supplied claim. Do not invent people, locations, events or evidence. "
        f"Preserve its meaning: {plain}"
    )
    return _short_line(_request(prompt))


def render_meeting(items):
    # One request per meeting, not one request per statement.
    prompt = (
        "Rephrase each claim in its character's voice for a fictional social-deduction game. "
        "Use only the supplied claim; no new people, locations, events, evidence or lore. "
        "Return only a JSON array of strings, exactly one per item, in the same order. "
        "Keep each line under 160 characters. Items: "
        + json.dumps([{"character": name, "claim": claim} for name, claim in items])
    )
    raw = _request(prompt, timeout=15)
    if not raw:
        return None
    try:
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        lines = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(lines, list) or len(lines) != len(items):
        return None
    # The structured claim stays visible even if Gemini rephrases it incorrectly.
    return [f"{line} [{claim}]" if (line := _short_line(value)) else None
            for value, (_, claim) in zip(lines, items)]


def request_meeting(items):
    future = Future()

    def work():
        try:
            future.set_result(render_meeting(items))
        except Exception as exc:
            future.set_exception(exc)

    # The viewer can close immediately, even while the network request is stalled.
    try:
        Thread(target=work, daemon=True).start()
    except RuntimeError:
        future.set_result(None)
    return future
