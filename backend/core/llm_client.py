"""LLM client using LiteLLM - simple synchronous wrapper."""
from typing import List, Dict, Optional
import litellm
from backend.storage.config import get_api_key

# Configure LiteLLM
litellm.suppress_debug_info = True


class LLMClient:
    """Simple LLM client using LiteLLM."""

    def __init__(self):
        """Initialize with API keys from environment."""
        providers = ["anthropic", "openai", "google"]
        for provider in providers:
            key = get_api_key(provider)
            if not key:
                print(f"Warning: No API key for {provider}")

    def complete(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096
    ) -> Dict:
        """Send completion request."""
        try:
            response = litellm.completion(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            content = response.choices[0].message.content
            metadata = {
                "model": response.model,
                "finish_reason": response.choices[0].finish_reason,
            }
            if hasattr(response, 'usage') and response.usage:
                metadata["tokens"] = {
                    "input": response.usage.prompt_tokens,
                    "output": response.usage.completion_tokens,
                    "total": response.usage.total_tokens
                }
            return {
                "content": content,
                "metadata": metadata
            }
        except Exception as e:
            raise Exception(f"LLM API error: {str(e)}")

    def complete_stream(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096
    ):
        """
        Stream completion request, yielding text chunks as they arrive.
        Returns an iterator of text chunks.
        """
        try:
            for chunk in litellm.completion(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            ):
                # Each chunk is a partial message
                delta = getattr(chunk.choices[0], "delta", None)
                if delta and hasattr(delta, "content"):
                    content = delta.content
                    if content is not None and content != "":
                        yield content
        except Exception as e:
            yield f"[STREAM ERROR] {str(e)}"
