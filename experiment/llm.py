"""Minimal OpenAI-compatible client and strict refinement-action validation."""

import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.request


VALID_ACTIONS = {"split", "dynamic_split", "split_cases", "loop_unroll",
                 "widen_hint", "stop"}


def load_env_file(path: Path) -> dict[str, str]:
    values = {}
    if not path.is_file():
        return values
    for number, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"{path}:{number}: expected NAME=value")
        name, value = line.split("=", 1)
        name = name.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError(f"{path}:{number}: invalid variable name")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name] = value
    return values


def _json_object(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    try:
        value = json.loads(stripped)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    for index, char in enumerate(stripped):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError("LLM response does not contain a JSON object")


def validate_action(raw: dict, candidates: dict, allowed_unroll: set[int]) -> dict:
    action = raw.get("action")
    if action not in VALID_ACTIONS:
        raise ValueError(f"invalid action {action!r}")
    diagnosis = raw.get("diagnosis")
    expected = raw.get("expected_effect")
    if not isinstance(diagnosis, str) or not diagnosis.strip():
        raise ValueError("diagnosis must be a non-empty string")
    if not isinstance(expected, str) or not expected.strip():
        raise ValueError("expected_effect must be a non-empty string")
    result = {"diagnosis": diagnosis.strip()[:2000], "action": action,
              "expected_effect": expected.strip()[:2000]}
    if action == "stop":
        result["candidate_id"] = None
        return result
    candidate_id = raw.get("candidate_id")
    if candidate_id not in candidates:
        raise ValueError(f"candidate_id must be one of {sorted(candidates)}")
    candidate = candidates[candidate_id]
    result["candidate_id"] = candidate_id
    if action in {"split", "dynamic_split"}:
        expression = raw.get("expression")
        permitted = {candidate.condition, *candidate.identifiers}
        if expression not in permitted:
            raise ValueError("split expression must be the selected condition or one of its identifiers")
        result["expression"] = expression
    if action == "split_cases" and candidate.kind not in {"if", "switch"}:
        raise ValueError("split_cases requires an if or switch candidate")
    if action in {"loop_unroll", "widen_hint"} and candidate.kind not in {"for", "while"}:
        raise ValueError(f"{action} requires a loop candidate")
    if action == "loop_unroll":
        amount = raw.get("amount")
        if amount not in allowed_unroll:
            raise ValueError(f"amount must be one of {sorted(allowed_unroll)}")
        result["amount"] = amount
    if action == "widen_hint":
        variable = raw.get("variable")
        threshold = raw.get("threshold")
        if variable not in candidate.identifiers:
            raise ValueError("widen_hint variable must occur in the selected condition")
        if not isinstance(threshold, int) or not -(2 ** 31) <= threshold < 2 ** 31:
            raise ValueError("widen_hint threshold must be a signed 32-bit integer")
        result.update({"variable": variable, "threshold": threshold})
    return result


def chat_completion(base_url: str, api_key: str, model: str, system: str,
                    user: str, max_tokens: int, reasoning_effort: str | None = None,
                    evidence_dir: Path | None = None):
    body = {"model": model, "messages": [{"role": "system", "content": system},
                                            {"role": "user", "content": user}],
            "max_tokens": max_tokens}
    if reasoning_effort:
        body["reasoning_effort"] = reasoning_effort
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST")
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")[:2000]
        raise RuntimeError(f"LLM API returned HTTP {error.code}: {detail}") from error
    elapsed = time.monotonic() - started
    if evidence_dir is not None:
        (evidence_dir / "api-response.json").write_text(json.dumps(payload, indent=2) + "\n")
        (evidence_dir / "api-metrics.json").write_text(json.dumps({
            "seconds": elapsed, "usage": payload.get("usage") or {},
            "requested_model": model, "returned_model": payload.get("model")}, indent=2) + "\n")
    choices = payload.get("choices") or []
    if not choices:
        raise RuntimeError("LLM API response has no choices")
    content = choices[0].get("message", {}).get("content")
    if not isinstance(content, str):
        raise RuntimeError("LLM API response has no text content")
    return _json_object(content), content, payload.get("usage") or {}, elapsed
