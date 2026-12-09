from __future__ import annotations

from typing import Any

import httpx


class OllamaClient:
    """Client for communicating with the local Ollama server."""

    DEFAULT_SYSTEM_PROMPT = (
        "You are JOBPILOT AI, a local personal career assistant. "
        "Help the user find suitable software engineering jobs. "
        "Never invent candidate qualifications."
    )

    RESUME_SYSTEM_PROMPT = (
        "You are JOBPILOT AI, a resume analysis engine. "
        "Extract only information supported by the provided resume. "
        "Never invent facts, skills, qualifications, achievements "
        "or metrics. Return valid JSON only."
    )

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "qwen3:4b",
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def health_check(self) -> bool:
        """Check whether the local Ollama server is available."""
        try:
            response = httpx.get(
                f"{self.base_url}/api/tags",
                timeout=5,
            )
            response.raise_for_status()
            return True
        except httpx.HTTPError:
            return False

    def list_models(self) -> list[str]:
        """Return locally available Ollama models."""
        response = httpx.get(
            f"{self.base_url}/api/tags",
            timeout=10,
        )
        response.raise_for_status()

        data = response.json()
        return [
            model["name"]
            for model in data.get("models", [])
        ]

    def chat(self, prompt: str) -> str:
        """Send a normal conversational prompt to Ollama."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": self.DEFAULT_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            "options": {
                "temperature": 0.2,
            },
        }

        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=180,
            )
            response.raise_for_status()

            result = response.json()
            content = result.get("message", {}).get("content", "")

            if not isinstance(content, str) or not content.strip():
                raise RuntimeError(
                    "Ollama returned an empty chat response."
                )

            return content.strip()

        except httpx.ReadTimeout as exc:
            raise TimeoutError(
                "Ollama chat request timed out."
            ) from exc

        except httpx.HTTPError as exc:
            raise ConnectionError(
                f"Ollama chat request failed: {exc}"
            ) from exc

        except ValueError as exc:
            raise RuntimeError(
                f"Ollama returned an invalid response: {exc}"
            ) from exc

    def chat_json(
        self,
        prompt: str,
        timeout: int = 600,
        system_prompt: str | None = None,
        num_predict: int = 3200,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        """
        Request JSON output from Ollama.

        When json_schema is provided, Ollama receives the complete JSON
        Schema (for example, Pydantic's model_json_schema()). When omitted,
        the legacy JSON mode is retained for existing callers such as the
        resume analyzer.
        """
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        if timeout <= 0:
            raise ValueError("Timeout must be positive.")

        if num_predict <= 0:
            raise ValueError("num_predict must be positive.")

        if json_schema is not None and not isinstance(json_schema, dict):
            raise TypeError("json_schema must be a dictionary or None.")

        effective_system_prompt = (
            system_prompt or self.RESUME_SYSTEM_PROMPT
        )

        payload = {
            "model": self.model,
            "stream": False,
            "think": False,
            "format": json_schema if json_schema is not None else "json",
            "messages": [
                {
                    "role": "system",
                    "content": effective_system_prompt,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            "options": {
                "temperature": 0.1,
                "num_predict": num_predict,
            },
        }

        request_timeout = httpx.Timeout(
            timeout=timeout,
            connect=15.0,
            write=30.0,
            pool=15.0,
        )

        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=request_timeout,
            )
            response.raise_for_status()

            result = response.json()
            message = result.get("message", {})
            content = message.get("content", "")
            done_reason = result.get("done_reason")

            if not isinstance(content, str) or not content.strip():
                thinking = message.get("thinking") or ""
                raise RuntimeError(
                    "Ollama returned empty JSON content. "
                    f"Done reason: {done_reason}. "
                    f"Thinking length: {len(thinking)}."
                )

            if done_reason == "length":
                raise RuntimeError(
                    "Ollama stopped because the output token limit was "
                    f"reached (num_predict={num_predict}). The JSON may "
                    "be incomplete. Increase num_predict or reduce the "
                    "amount of requested analysis."
                )

            return content.strip()

        except httpx.ReadTimeout as exc:
            raise TimeoutError(
                f"Ollama JSON request timed out after {timeout} seconds."
            ) from exc

        except httpx.HTTPError as exc:
            raise ConnectionError(
                f"Ollama JSON request failed: {exc}"
            ) from exc

        except (KeyError, ValueError) as exc:
            raise RuntimeError(
                f"Ollama returned an unexpected response: {exc}"
            ) from exc
