"""Provider clients behind one call interface."""
from base64 import b64encode
from dataclasses import dataclass
from hashlib import sha256
from os import environ
from random import Random
from typing import Protocol

from nakshabench.config import Config
from nakshabench.schemas import Answer, Task

KEY_NAMES = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY",
             "anthropic": "ANTHROPIC_API_KEY", "openrouter": "OPENROUTER_API_KEY"}


@dataclass(frozen=True)
class Reply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class Adapter(Protocol):
    def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
        """Return raw text and any available provider usage."""


def valid_answers(task: Task, config: Config) -> list[Answer]:
    if task.answer_type == "yes_no":
        return ["yes", "no"]
    if task.answer_type == "choice":
        return list(task.choices or {})
    if task.family == "area_compare":
        return list(task.plot_ids)
    if task.answer_type == "plot_id":
        labels = task.visible_labels
        if task.family == "direction":
            labels = [label for label in labels if label != task.plot_ids[0]]
        return list(labels)
    low, high = config.adjacency_bounds if task.family == "adjacency_count" else config.block_bounds
    return list(range(low, high + 1))


class Offline:
    def __init__(self, mode: str, config: Config) -> None:
        self.mode, self.config = mode, config

    def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
        if self.mode == "oracle":
            answer = task.answer
        else:
            digest = sha256(f"{self.config.seed}/{task.task_id}/random".encode("utf-8")).hexdigest()
            answer = Random(int(digest, 16)).choice(valid_answers(task, self.config))
        return Reply(f"ANSWER: {answer}")


class OpenAICompatible:
    def __init__(self, provider: str, model: str, config: Config) -> None:
        from openai import OpenAI

        settings = {"base_url": "https://openrouter.ai/api/v1"} if provider == "openrouter" else {}
        self.client = OpenAI(api_key=environ[KEY_NAMES[provider]], max_retries=0,
                             timeout=config.timeout_seconds, **settings)
        self.model = model
        limit = "max_tokens" if provider == "openrouter" else "max_completion_tokens"
        self.options = {limit: config.max_output_tokens}
        if model not in config.temperature_zero_exceptions:
            self.options["temperature"] = 0

    def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
        content = [{"type": "text", "text": prompt}]
        if image is not None:
            uri = "data:image/png;base64," + b64encode(image).decode("ascii")
            content.append({"type": "image_url", "image_url": {"url": uri}})
        reply = self.client.chat.completions.create(
            model=self.model, messages=[{"role": "user", "content": content}], **self.options,
        )
        usage = reply.usage
        return Reply(reply.choices[0].message.content or "" if reply.choices else "",
                     getattr(usage, "prompt_tokens", None), getattr(usage, "completion_tokens", None))


class Gemini:
    def __init__(self, model: str, config: Config) -> None:
        from google import genai
        from google.genai import types

        self.client = genai.Client(
            api_key=environ[KEY_NAMES["gemini"]],
            http_options=types.HttpOptions(timeout=round(1000 * config.timeout_seconds),
                                           retry_options=types.HttpRetryOptions(attempts=1)),
        )
        self.model = model
        self.types = types
        self.options = types.GenerateContentConfig(
            temperature=None if model in config.temperature_zero_exceptions else 0,
            max_output_tokens=config.max_output_tokens,
        )

    def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
        content = [prompt]
        if image is not None:
            content.append(self.types.Part.from_bytes(data=image, mime_type="image/png"))
        reply = self.client.models.generate_content(model=self.model, contents=content, config=self.options)
        usage = reply.usage_metadata
        return Reply(reply.text or "", getattr(usage, "prompt_token_count", None),
                     getattr(usage, "candidates_token_count", None))


class Anthropic:
    def __init__(self, model: str, config: Config) -> None:
        from anthropic import Anthropic as Client

        self.client = Client(api_key=environ[KEY_NAMES["anthropic"]], max_retries=0,
                             timeout=config.timeout_seconds)
        self.model = model
        self.max_tokens = config.max_output_tokens
        self.options = {"temperature": 0} if model not in config.temperature_zero_exceptions else {}
        if config.anthropic_effort is not None:
            self.options["extra_body"] = {"output_config": {"effort": config.anthropic_effort}}

    def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
        content = [{"type": "text", "text": prompt}]
        if image is not None:
            source = {"type": "base64", "media_type": "image/png", "data": b64encode(image).decode("ascii")}
            content.append({"type": "image", "source": source})
        reply = self.client.messages.create(model=self.model, max_tokens=self.max_tokens,
                                            messages=[{"role": "user", "content": content}], **self.options)
        usage = reply.usage
        return Reply("\n".join(block.text for block in reply.content if block.type == "text"),
                     getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None))


def adapter_for(provider: str, model: str, config: Config) -> Adapter:
    if provider == "offline":
        return Offline(model, config)
    if provider == "gemini":
        return Gemini(model, config)
    if provider == "anthropic":
        return Anthropic(model, config)
    return OpenAICompatible(provider, model, config)
