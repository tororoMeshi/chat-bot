"""Run the three synthetic quality cases against the current model once each."""

import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import time


MODEL = "gemini-2.5-flash-lite"
ROOT = Path(__file__).resolve().parents[3]
CASES = {
    "persona": [("user", "葵: 最近仕事を頑張ってるんだ。私を励ましてくれる？")],
    "chat": [("user", "葵: 雨の日って眠くなるよね。温かい飲み物でも飲もうかな。")],
    "context": [
        ("user", "葵: 今度の土曜日に京都へ行くよ。抹茶が好きなんだ。"),
        ("model", "京都へ行くのね。抹茶のお店も楽しみね。"),
        ("user", "葵: 旅行の日にちと、私が好きなものを覚えてる？"),
    ],
}


def api_key():
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        match = re.search(
            r"(?m)^\s*(?:export\s+)?GEMINI_API_KEY\s*=\s*(.*)$",
            (ROOT / ".env.secret").read_text(),
        )
        key = match[1].strip().strip("'\"") if match else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
        raise SystemExit("API key unavailable")
    return key


def system_instruction():
    source = (ROOT / "chat-bot/src/main.rs").read_text()
    builder = source.split("fn build_system_instruction(", 1)[1].split("fn build_contents(", 1)[0]
    literal = re.search(r'"(\{prompt\}.*?)(?<!\\)"', builder, re.S)[1]
    instruction = json.loads('"' + re.sub(r"\\\n[ \t]+", "", literal) + '"')
    return instruction.replace("{prompt}", (ROOT / "chat-bot/prompt_q.md").read_text(), 1)


def quota_details(error):
    # Free-form messages, subjects, links and consumer/project metadata are omitted.
    details = []
    for item in error.get("details", []):
        kind = item.get("@type", "").rsplit("/", 1)[-1]
        if kind == "google.rpc.QuotaFailure":
            violations = []
            for violation in item.get("violations", []):
                safe = {
                    field: value
                    for field, value in violation.items()
                    if field in {"quotaId", "quotaMetric", "quotaValue"}
                    and re.fullmatch(r"[A-Za-z0-9_.:/-]{1,200}", str(value))
                }
                violations.append(safe)
            details.append({"type": kind, "violations": violations})
        elif kind == "google.rpc.RetryInfo":
            delay = item.get("retryDelay")
            if isinstance(delay, str) and re.fullmatch(r"\d+(?:\.\d{1,9})?s", delay):
                details.append({"type": kind, "retryDelay": delay})
        elif kind == "google.rpc.ErrorInfo":
            reason = item.get("reason")
            if isinstance(reason, str) and re.fullmatch(r"[A-Z][A-Z0-9_]{0,99}", reason):
                details.append({"type": kind, "reason": reason})
    return details


def retry_after(response):
    value = response.getheader("Retry-After", "").strip()
    if value.isascii() and value.isdecimal() and len(value) <= 12:
        return value
    try:
        date = parsedate_to_datetime(value)
        return date.isoformat() if date.tzinfo else None
    except (ValueError, TypeError, OverflowError):
        return None


def measure(case, turns, instruction, key):
    payload = {
        "systemInstruction": {"parts": [{"text": instruction}]},
        "contents": [{"role": role, "parts": [{"text": text}]} for role, text in turns],
    }
    row = {
        "datetime": datetime.now(timezone.utc).isoformat(),
        "case": case,
        "model": MODEL,
        "http": None,
        "answer": "",
        "usageMetadata": None,
    }
    connection = HTTPSConnection("generativelanguage.googleapis.com", timeout=20)
    start = time.monotonic()
    try:
        connection.request(
            "POST",
            f"/v1beta/models/{MODEL}:generateContent",
            json.dumps(payload, ensure_ascii=False).encode(),
            {"x-goog-api-key": key, "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        row["http"] = response.status
        row["retry_after"] = retry_after(response)
        body = response.read()
        row["response_received_at"] = datetime.now(timezone.utc).isoformat()
        data = json.loads(body)
        candidate = (data.get("candidates") or [{}])[0]
        parts = (candidate.get("content") or {}).get("parts", [])
        error = data.get("error") or {}
        row.update(
            modelVersion=data.get("modelVersion"),
            usageMetadata=data.get("usageMetadata"),
            finish=candidate.get("finishReason"),
            answer="".join(part.get("text", "") for part in parts if not part.get("thought")),
            error=error.get("status"),
            error_details=quota_details(error),
        )
    except (OSError, HTTPException, ValueError) as exc:
        row["error"] = type(exc).__name__
    finally:
        connection.close()
    row["seconds"] = round(time.monotonic() - start, 3)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New JSONL file")
    args = parser.parse_args()
    key = api_key()
    instruction = system_instruction()
    with args.output.open("x") as log:
        for index, (case, turns) in enumerate(CASES.items()):
            if index:
                time.sleep(5)
            row = measure(case, turns, instruction, key)
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()
            print(case, row["http"], row["seconds"], flush=True)
            if row["http"] != 200 or row.get("finish") != "STOP" or not row["answer"].strip():
                raise SystemExit("Stopped after unsuccessful response")


if __name__ == "__main__":
    main()
