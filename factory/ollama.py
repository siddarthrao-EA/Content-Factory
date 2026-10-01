"""Ollama HTTP client (Rev 5 §5). The model only writes content; Python does every action.

Every request: num_ctx 16384, num_gpu 0, think false, temperature 0.2, and a JSON schema
that Ollama enforces; the answer is checked again here (validate) before it is used.
"""
import json
import time

import requests

from . import config
from .runner.core import StopRun


class ModelError(Exception):
    """The model's answer can't be used (bad JSON, wrong structure). Carries the call's stats."""

    def __init__(self, message, stats=None):
        super().__init__(message)
        self.stats = stats or {}


def loaded_models() -> list[str]:
    try:
        r = requests.get(f"{config.OLLAMA_URL}/api/ps", timeout=10)
        return [m.get("name", "") for m in r.json().get("models", [])]
    except (requests.RequestException, ValueError):
        return []


def is_loaded(model=None) -> bool:
    return (model or config.MODEL) in loaded_models()


def unload(model=None):
    try:
        requests.post(f"{config.OLLAMA_URL}/api/generate",
                      json={"model": model or config.MODEL, "keep_alive": 0}, timeout=60)
    except requests.RequestException:
        pass


def chat(messages, schema, keep_alive=None, num_predict=4096):
    """One request. Returns (answer_dict, stats). Raises ModelError for unusable answers."""
    body = {
        "model": config.MODEL, "stream": False, "think": False, "format": schema,
        "keep_alive": keep_alive or config.BATCH_KEEP_ALIVE,
        "options": {**config.MODEL_OPTIONS, "num_predict": num_predict},
        "messages": messages,
    }
    t = time.time()
    try:
        r = requests.post(f"{config.OLLAMA_URL}/api/chat", json=body, timeout=config.MODEL_TIMEOUT_S)
        data = r.json()
    except requests.RequestException as e:
        kind = "timed out" if isinstance(e, requests.Timeout) else "didn't answer"
        raise StopRun(f"Ollama {kind} at {config.OLLAMA_URL}. Check the service on the HP "
                      f"(systemctl status ollama), then resume the run.")
    except ValueError:
        raise RuntimeError(f"Ollama sent something that isn't JSON (HTTP {r.status_code}).")
    if "error" in data:
        raise RuntimeError(f"Ollama error: {data['error']}")
    stats = {
        "seconds": round(time.time() - t, 1),
        "load_s": round(data.get("load_duration", 0) / 1e9, 1),
        "prompt_tokens": data.get("prompt_eval_count"),
        "prompt_s": round(data.get("prompt_eval_duration", 0) / 1e9, 1),
        "answer_tokens": data.get("eval_count"),
        "answer_s": round(data.get("eval_duration", 0) / 1e9, 1),
        "done_reason": data.get("done_reason"),
    }
    text = data.get("message", {}).get("content", "")
    if stats["done_reason"] == "length":
        raise ModelError(f"the answer was cut off at {num_predict} tokens", stats)
    try:
        answer = json.loads(text)
    except ValueError:
        raise ModelError("the answer wasn't valid JSON", stats)
    problems = validate(answer, schema)
    if problems:
        raise ModelError("the answer didn't match the structure: " + "; ".join(problems[:5]), stats)
    return answer, stats


def validate(value, schema, path="answer") -> list[str]:
    """Small JSON-schema check (type, enum, required, properties, items) — no extra package."""
    out = []
    types = schema.get("type")
    if types:
        types = types if isinstance(types, list) else [types]
        ok = {"object": lambda v: isinstance(v, dict), "array": lambda v: isinstance(v, list),
              "string": lambda v: isinstance(v, str), "null": lambda v: v is None,
              "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
              "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              "boolean": lambda v: isinstance(v, bool)}
        if not any(ok[t](value) for t in types):
            return [f"{path} should be {'/'.join(types)}"]
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path} = {value!r} is not one of {schema['enum']}")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                out.append(f"{path}.{k} is missing")
        for k, sub in schema.get("properties", {}).items():
            if k in value:
                out += validate(value[k], sub, f"{path}.{k}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            out += validate(v, schema["items"], f"{path}[{i}]")
    if isinstance(value, str) and schema.get("minLength") and len(value.strip()) < schema["minLength"]:
        out.append(f"{path} is empty")
    return out
