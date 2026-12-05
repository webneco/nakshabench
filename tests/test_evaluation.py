from pathlib import Path
from time import monotonic

import pytest

from nakshabench.config import load_config
from nakshabench.evaluate import runner
from nakshabench.evaluate.adapters import Reply
from nakshabench.evaluate.baselines import run_baselines
from nakshabench.evaluate.cache import Cache, exclusive_run
from nakshabench.evaluate.parser import parse_answer
from nakshabench.evaluate.runner import Model, RateLimiter, run_evaluation, selected_models
from nakshabench.generate.pipeline import generate
from nakshabench.io import read_jsonl
from nakshabench.schemas import Task


@pytest.mark.parametrize("text,kind,expected", [
    ("ANSWER: 109\nANSWER: ४७", "plot_id", 47),
    ("The count is 7. It looks clear.", "integer", 7),
    ("ANSWER: 1.25", "integer", None),
    ("Answer: TRUE", "yes_no", "yes"),
    ("ANSWER: नहीं", "yes_no", "no"),
    ("[d]", "choice", "D"),
    ("The appropriate option is (c).", "choice", "C"),
    ("Unreadable", "plot_id", None),
])
def test_parser(text: str, kind: str, expected: str | int | None) -> None:
    assert parse_answer(text, kind) == expected


def test_offline_evaluation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = load_config(n_maps=4, n_tasks=14)
    start = monotonic()
    dataset = tmp_path / "tiny dataset"
    results = tmp_path / "offline results"
    generate(config, dataset)
    path = dataset / "tasks.jsonl"
    models = selected_models(config, "mock")
    index = run_evaluation(path, results, config, models)
    assert index["models"]["oracle"]["correct"] == 14
    assert index["models"]["oracle"]["call_errors"] == 0
    cached = run_evaluation(path, results, config, models)
    assert all(entry["cached"] == 14 for entry in cached["models"].values())
    assert len(read_jsonl(results / "attempts.jsonl")) == 28
    baseline = run_baselines(path, results, config, blind=False)
    assert baseline["blind"]["status"] == "pending"
    assert baseline["chance"]["random_support_valid"]
    assert monotonic() - start < 90

    class Retryable(Exception):
        status_code = 429

    class FlakyAdapter:
        calls = 0

        def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
            self.calls += 1
            if self.calls == 1:
                raise Retryable()
            return Reply("ANSWER: yes")

    monkeypatch.setattr(runner, "sleep", lambda _seconds: None)
    settings = config.model_copy(update={"max_calls_per_model": 2})
    task = Task.model_validate(read_jsonl(path)[0])
    model = Model("gemini", "test-fixture")
    flaky = FlakyAdapter()
    physical = tmp_path / "budget"
    with exclusive_run(physical):
        reply, _, error = runner._request(flaky, model, "", None, task, RateLimiter(100), settings, Cache(physical))
        assert error is None and reply.text == "ANSWER: yes"
    with exclusive_run(physical):
        _, _, error = runner._request(flaky, model, "", None, task, RateLimiter(100), settings, Cache(physical))
        assert error == "call_budget_exhausted"
        assert flaky.calls == 2
