"""Lớp Agent: giữ tính cách, lịch sử hội thoại và gọi Claude hoặc ChatGPT."""
import json
import os
from pathlib import Path

HISTORY_FILE = Path(__file__).with_name("history.json")
DEFAULT_MODELS = {"claude": "claude-sonnet-5-6", "openai": "gpt-6.1-sol"}
KEY_NAMES = {"claude": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}
MAX_MESSAGES = 40  # chỉ gửi các tin nhắn gần nhất để tiết kiệm


class Agent:
    def __init__(self, provider: str, system_prompt: str):
        if provider not in DEFAULT_MODELS:
            raise ValueError("Provider phải là 'claude' hoặc 'openai'")
        if not os.getenv(KEY_NAMES[provider]):
            raise ValueError(f"Thiếu {KEY_NAMES[provider]} trong file .env")

        self.provider = provider
        self.system_prompt = system_prompt
        self.model = os.getenv(f"{provider.upper()}_MODEL") or DEFAULT_MODELS[provider]

        if provider == "claude":
            from anthropic import Anthropic
            self.client = Anthropic()
        else:
            from openai import OpenAI
            self.client = OpenAI()

        self.history = self._load()

    def _load(self) -> list:
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            HISTORY_FILE.replace(HISTORY_FILE.with_suffix(".bak"))
            return []

    def _save(self) -> None:
        HISTORY_FILE.write_text(
            json.dumps(self.history, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def reset(self) -> None:
        self.history = []
        self._save()

    def _stream(self, messages: list):
        if self.provider == "claude":
            with self.client.messages.stream(
                model=self.model,
                max_tokens=4096,
                system=self.system_prompt,
                messages=messages,
            ) as stream:
                yield from stream.text_stream
        else:
            events = self.client.responses.create(
                model=self.model,
                instructions=self.system_prompt,
                input=messages,
                stream=True,
            )
            for event in events:
                if event.type == "response.output_text.delta":
                    yield event.delta
                elif event.type in ("error", "response.failed"):
                    raise RuntimeError(f"{self.provider} không tạo được câu trả lời")

    def chat(self, user_text: str):
        """Trả về từng đoạn chữ; chỉ lưu lịch sử khi trả lời xong."""
        question = {"role": "user", "content": user_text}
        # lịch sử lưu theo cặp nên luôn bắt đầu bằng tin nhắn của user
        recent = self.history[-MAX_MESSAGES:] + [question]
        parts = []
        for chunk in self._stream(recent):
            parts.append(chunk)
            yield chunk
        answer = "".join(parts)
        if answer:
            self.history += [question, {"role": "assistant", "content": answer}]
            self._save()
