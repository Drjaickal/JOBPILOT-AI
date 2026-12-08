
import json

from jobpilot.ai.ollama_client import OllamaClient


def main():
    client = OllamaClient(model="qwen3:4b")

    print("Checking Ollama...")

    if not client.health_check():
        raise RuntimeError("Ollama is unavailable.")

    print("Ollama available.")
    print("Model:", client.model)

    prompt = """
Return a JSON object with exactly these fields:

{
  "project_name": "string",
  "summary": "string",
  "technologies": ["string"],
  "features": ["string"]
}

Use this information:
Project name: EnterpriseIQ
Description: Enterprise knowledge intelligence platform
Technologies: Python, FastAPI, PostgreSQL

Return JSON only. No Markdown.
"""

    print("\nSending small JSON test request...")

    response = client.chat_json(
        prompt,
        timeout=300,
        system_prompt=(
            "You are a structured JSON generation engine. "
            "Follow the requested JSON structure exactly. "
            "Return valid JSON only."
        ),
        num_predict=500,
    )

    print("\nRAW RESPONSE:")
    print(response)

    try:
        parsed = json.loads(response)
    except json.JSONDecodeError as exc:
        print("\nJSON VALIDATION FAILED:", exc)
        raise

    print("\nJSON VALIDATION PASSED")
    print(json.dumps(parsed, indent=2))


if __name__ == "__main__":
    main()
