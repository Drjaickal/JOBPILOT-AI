
import httpx


class OllamaClient:
    """Client for communicating with the local Ollama server."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "qwen3:4b",
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def health_check(self) -> bool:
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
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are JOBPILOT AI, a local personal "
                        "career assistant. Help the user find "
                        "suitable software engineering jobs. "
                        "Never invent candidate qualifications."
                    ),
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

        response = httpx.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=180,
        )

        response.raise_for_status()

        result = response.json()

        return result["message"]["content"]
