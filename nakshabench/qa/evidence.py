"""Summarize recorded physical calls, cache reuse and token usage."""
from collections import Counter
from pathlib import Path

from nakshabench.config import Config
from nakshabench.io import read_json, read_jsonl


def recorded_usage(results: Path, config: Config) -> dict:
    attempts = Counter(row["model_id"] for row in read_jsonl(results / "attempts.jsonl") if row["provider"] != "offline")
    index = read_json(results / "index.json")["models"]
    cached: Counter[str] = Counter()
    for entry in index.values():
        if entry["provider"] != "offline":
            cached[entry["model_id"]] += entry["cached"]
    responses = [row["result"] for row in read_jsonl(results / "response_cache.jsonl")
                 if row["result"]["provider"] != "offline"]
    by_model = {}
    for name in sorted(attempts):
        returned = [row for row in responses if row["model_id"] == name]
        measured = [row for row in returned if row["input_tokens"] is not None and row["output_tokens"] is not None]
        input_tokens = sum(row["input_tokens"] for row in measured)
        output_tokens = sum(row["output_tokens"] for row in measured)
        prices = config.token_prices.get(name)
        cost = (input_tokens * prices.input_usd_per_token + output_tokens * prices.output_usd_per_token
                if prices is not None else None)
        by_model[name] = {"api_calls": attempts[name], "cached_calls": cached[name], "responses_with_usage": len(measured),
                          "input_tokens": input_tokens, "output_tokens": output_tokens, "estimated_cost_usd": cost}
    return {"models": by_model, "api_calls": attempts.total(), "cached_calls": sum(cached.values()),
            "cost_note": "Null when per-token prices are absent. Estimates cover only recorded token usage.",
            "usage_note": "Tokens count each saved provider response once. Cache hits come from the current run index."}
