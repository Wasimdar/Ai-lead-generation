import ollama
from app.config import settings


class OllamaService:
    def __init__(self):
        self.client = ollama.Client(host=settings.ollama_base_url)
        # Default to a common model name if env value is missing or invalid
        self.model = settings.qwen_model or "llama3"

    def generate_text(self, prompt: str, max_tokens: int = 500) -> str:
        """Generate text using Ollama. Falls back gracefully if the model is unavailable."""
        try:
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                options={"num_predict": max_tokens},
            )
            return response.get("response", "")
        except Exception as e:
            # Log and return a safe fallback so the API doesn't crash the whole request
            print(f"[OllamaService] generate_text failed: {e}")
            return "AI generation is currently unavailable. Please check the Ollama model configuration."

    def chat(self, messages: list, max_tokens: int = 500) -> str:
        """Chat with the model. Falls back gracefully if the model is unavailable."""
        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                options={"num_predict": max_tokens},
            )
            return response.get("message", {}).get("content", "")
        except Exception as e:
            print(f"[OllamaService] chat failed: {e}")
            return "AI chat is currently unavailable. Please check the Ollama model configuration."


ollama_service = OllamaService()


def query_ollama(prompt: str, max_tokens: int = 500) -> str:
    """
    Convenience helper used by various services to generate text from Ollama.
    """
    return ollama_service.generate_text(prompt, max_tokens=max_tokens)