"""Providers, model capabilities and read-only probes.

Probes call list/show endpoints only (no generation), so they cost nothing on
paid APIs. Keys are read from environment variables named in the catalog or the
user's providers.yaml and are never written anywhere.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from azkit.util import ROOT, KitError, config_dir, data_dir, dump_yaml, load_yaml, read_json, write_json, write_text

PROVIDERS_FILE = ROOT / "catalog" / "providers" / "providers.yaml"
FAMILIES_FILE = ROOT / "catalog" / "models" / "families.yaml"
CAPABILITY_FIELDS = ("context_window", "output_limit", "tool_calling", "structured_output", "vision", "audio", "embeddings",
                     "reasoning", "streaming", "parallel_tool_calls", "local", "languages", "hardware", "cost", "availability")


def catalog() -> dict[str, dict]:
    return {p["id"]: p for p in (load_yaml(PROVIDERS_FILE) or {}).get("providers", [])}


def families() -> list[dict]:
    return (load_yaml(FAMILIES_FILE) or {}).get("families", [])


def user_settings() -> dict:
    path = config_dir() / "providers.yaml"
    data = load_yaml(path) if path.is_file() else {}
    return (data or {}).get("providers", {}) or {}


def provider(pid: str) -> dict:
    base = catalog().get(pid)
    override = user_settings().get(pid, {})
    if not base and not override:
        raise KitError(f"unknown provider {pid!r}; see `azkit providers list`")
    merged = {**(base or {"id": pid, "kind": "api", "api": "openai", "probe": "openai-models"}), **override}
    return merged


def configure(pid: str, *, base_url: str | None = None, key_env: str | None = None, default_model: str | None = None,
              enabled: bool | None = None) -> Path:
    if key_env and not re.fullmatch(r"[A-Z_][A-Z0-9_]*", key_env):
        raise KitError("key_env is the NAME of an environment variable (for example OPENAI_API_KEY), not the key itself")
    if base_url and not re.match(r"^https?://", base_url):
        raise KitError("base_url must start with http:// or https://")
    if base_url and base_url.startswith("http://") and not re.match(r"^http://(127\.0\.0\.1|localhost|\[::1\]|[\w.-]+\.local)(:|/|$)", base_url):
        raise KitError("plain http is only accepted for local endpoints; use https for remote providers")
    path = config_dir() / "providers.yaml"
    data = (load_yaml(path) if path.is_file() else None) or {"providers": {}}
    entry = data.setdefault("providers", {}).setdefault(pid, {})
    for key, value in (("base_url", base_url), ("key_env", key_env), ("default_model", default_model), ("enabled", enabled)):
        if value is not None:
            entry[key] = value
    write_text(path, "# Provider settings. Keys are NOT stored here; only the names of environment variables.\n" + dump_yaml(data), mode=0o600)
    return path


def _request(url: str, headers: dict[str, str], body: dict | None = None, timeout: float = 15) -> Any:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Accept": "application/json", **headers},
                                 method="POST" if body is not None else "GET")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - URL comes from the catalog or user config
            return json.loads(resp.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as exc:
        raise KitError(f"HTTP {exc.code} from {url.split('?')[0]}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise KitError(f"cannot reach {url.split('?')[0]}: {getattr(exc, 'reason', exc)}") from None
    except json.JSONDecodeError:
        raise KitError(f"{url.split('?')[0]} did not return JSON") from None


def _auth(info: dict) -> dict[str, str]:
    env = info.get("key_env")
    if not env:
        return {}
    key = os.environ.get(env)
    if not key:
        raise KitError(f"set the environment variable {env} to test {info['id']} (the key is not stored by the kit)")
    if info.get("api") == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    if info.get("api") == "gemini":
        return {"x-goog-api-key": key}
    if info.get("key_header"):
        return {info["key_header"]: key}
    return {"Authorization": f"Bearer {key}"}


def probe(pid: str, *, details: bool = True, limit: int = 50) -> dict:
    """List models and record the capabilities the endpoint itself reports."""
    info = provider(pid)
    base = (info.get("base_url") or "").rstrip("/")
    if not base:
        raise KitError(f"{pid} needs a base URL: azkit providers configure {pid} --base-url URL")
    kind = info.get("probe", "openai-models")
    headers = _auth(info)
    models: dict[str, dict] = {}
    if kind == "ollama":
        tags = _request(f"{base}/api/tags", headers)
        for item in (tags or {}).get("models", [])[:limit]:
            name = item.get("name")
            entry: dict[str, Any] = {"parameter_size": (item.get("details") or {}).get("parameter_size"),
                                     "quantization": (item.get("details") or {}).get("quantization_level"), "local": True}
            if details:
                show = _request(f"{base}/api/show", headers, {"model": name})
                caps = set((show or {}).get("capabilities") or [])
                info_block = (show or {}).get("model_info") or {}
                ctx = next((v for k, v in info_block.items() if k.endswith(".context_length")), None)
                entry.update({"context_window": ctx, "tool_calling": "tools" in caps, "vision": "vision" in caps,
                              "embeddings": "embedding" in caps, "reasoning": "thinking" in caps,
                              "completion": "completion" in caps, "streaming": True})
            models[name] = entry
    elif kind in ("openai-models", "openrouter-models", "lmstudio", "llamacpp", "vllm"):
        listing = _request(f"{base}/models", headers)
        for item in ((listing or {}).get("data") or [])[:limit]:
            entry = {"local": info.get("kind") == "local"}
            if kind == "openrouter-models":
                entry["context_window"] = item.get("context_length")
                params = set(item.get("supported_parameters") or [])
                entry["tool_calling"] = "tools" in params
                entry["structured_output"] = "structured_outputs" in params or "response_format" in params
                arch = item.get("architecture") or {}
                entry["vision"] = "image" in (arch.get("input_modalities") or [])
            if kind == "vllm" and item.get("max_model_len"):
                entry["context_window"] = item["max_model_len"]
            models[item.get("id")] = entry
        if kind == "lmstudio" and details:
            try:
                native = _request(base.rsplit("/v1", 1)[0] + "/api/v0/models", headers)
                for item in (native or {}).get("data", []):
                    if item.get("id") in models:
                        models[item["id"]]["context_window"] = item.get("max_context_length")
                        models[item["id"]]["embeddings"] = item.get("type") == "embeddings"
            except KitError:
                pass
        if kind == "llamacpp" and details:
            try:
                props = _request(base.rsplit("/v1", 1)[0] + "/props", headers)
                ctx = ((props or {}).get("default_generation_settings") or {}).get("n_ctx")
                for entry in models.values():
                    entry["context_window"] = ctx
            except KitError:
                pass
    elif kind == "anthropic-models":
        listing = _request(f"{base}/models?limit={min(limit, 100)}", headers)
        for item in (listing or {}).get("data", []):
            models[item.get("id")] = {"local": False}
    elif kind == "gemini-models":
        listing = _request(f"{base}/models?pageSize={min(limit, 100)}", headers)
        for item in (listing or {}).get("models", []):
            name = str(item.get("name", "")).removeprefix("models/")
            methods = set(item.get("supportedGenerationMethods") or [])
            models[name] = {"local": False, "context_window": item.get("inputTokenLimit"), "output_limit": item.get("outputTokenLimit"),
                            "embeddings": "embedContent" in methods}
    else:
        raise KitError(f"unknown probe type {kind!r}")
    stamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    store = read_json(_checks_path(), {}) or {}
    for name, entry in models.items():
        store[f"{pid}:{name}"] = {**{k: v for k, v in entry.items() if v is not None}, "checked": stamp, "source": f"probe:{kind}"}
    write_json(_checks_path(), store)
    return {"provider": pid, "endpoint": base, "models": models, "checked": stamp}


def _checks_path() -> Path:
    return data_dir() / "model-checks.json"


def family_for(model: str) -> dict | None:
    for fam in families():
        if re.search(fam["match"], model, re.I):
            return fam
    return None


def capabilities(pid: str, model: str) -> dict:
    """Merge vendor claims (family) with verified probe data. Verified values win."""
    fam = family_for(model) or {}
    claimed = dict(fam.get("claimed") or {})
    verified = (read_json(_checks_path(), {}) or {}).get(f"{pid}:{model}", {})
    local_override = ((user_settings().get(pid) or {}).get("models") or {}).get(model, {})
    result = {"provider": pid, "model": model, "family": fam.get("id"), "claimed": claimed,
              "verified": {k: v for k, v in verified.items() if k not in ("checked", "source")},
              "local_settings": local_override, "checked": verified.get("checked")}
    effective = {**claimed, **local_override, **result["verified"]}
    result["effective"] = effective
    return result


def host_capabilities(caps: dict, host: str | None) -> set[str]:
    """Capabilities usable for routing: what the model has and what the host can do with it."""
    eff = caps.get("effective", {})
    found = {"text"}
    if eff.get("tool_calling") is True:
        found.add("tool-calling")
    if eff.get("vision") is True:
        found.add("vision")
    if eff.get("structured_output") in (True, "api"):
        found.add("structured-output")
    if (eff.get("context_window") or 0) >= 100_000:
        found.add("long-context")
    if host in ("codex", "claude-code", "gemini-cli", "aider", "az-ai-center"):
        found.update({"file-access", "shell"})
    return found


def chat(pid: str, model: str, messages: list[dict], *, max_tokens: int = 512, timeout: float = 180) -> dict:
    """One non-streaming completion. Used by evaluations; callers enforce budgets."""
    info = provider(pid)
    base = (info.get("base_url") or "").rstrip("/")
    headers = _auth(info)
    api = info.get("api")
    if api == "ollama":
        body = {"model": model, "messages": messages, "stream": False, "think": False,
                "options": {"num_predict": max_tokens, "temperature": 0}}
        try:
            # Thinking models would spend the token budget on hidden reasoning; ask for the answer only.
            reply = _request(f"{base}/api/chat", headers, body, timeout)
        except KitError as exc:
            if "HTTP 400" not in str(exc):
                raise
            body.pop("think")  # model without a thinking switch
            reply = _request(f"{base}/api/chat", headers, body, timeout)
        return {"text": (reply.get("message") or {}).get("content", ""), "input_tokens": reply.get("prompt_eval_count", 0),
                "output_tokens": reply.get("eval_count", 0)}
    if api == "anthropic":
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        rest = [m for m in messages if m["role"] != "system"]
        reply = _request(f"{base}/messages", headers, {"model": model, "max_tokens": max_tokens, "system": system,
                                                       "messages": rest, "temperature": 0}, timeout)
        text = "".join(block.get("text", "") for block in reply.get("content", []) if block.get("type") == "text")
        usage = reply.get("usage") or {}
        return {"text": text, "input_tokens": usage.get("input_tokens", 0), "output_tokens": usage.get("output_tokens", 0)}
    if api == "gemini":
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                    for m in messages if m["role"] != "system"]
        body = {"contents": contents, "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0}}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        reply = _request(f"{base}/models/{model}:generateContent", headers, body, timeout)
        cand = (reply.get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
        usage = reply.get("usageMetadata") or {}
        return {"text": text, "input_tokens": usage.get("promptTokenCount", 0), "output_tokens": usage.get("candidatesTokenCount", 0)}
    reply = _request(f"{base}/chat/completions", headers, {"model": model, "messages": messages, "max_tokens": max_tokens,
                                                          "temperature": 0}, timeout)
    choice = (reply.get("choices") or [{}])[0]
    usage = reply.get("usage") or {}
    return {"text": (choice.get("message") or {}).get("content") or "", "input_tokens": usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("completion_tokens", 0)}
