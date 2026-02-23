import json
import logging

import anthropic

from legal_intake.config import settings

logger = logging.getLogger(__name__)

_client: anthropic.AsyncAnthropic | None = None


def get_client() -> anthropic.AsyncAnthropic | None:
    """Return an async Anthropic client, or None if no API key is configured."""
    global _client
    if not settings.ai_enabled:
        return None
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


async def call_claude(system_prompt: str, user_prompt: str) -> dict | None:
    """Make a Claude API call and parse the JSON response.

    Returns parsed JSON dict, or None if AI is not available or call fails.
    """
    client = get_client()
    if client is None:
        return None

    try:
        message = await client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = message.content[0].text.strip()
        # Extract JSON from markdown code blocks if present
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first and last lines (``` markers)
            json_lines = []
            inside = False
            for line in lines:
                if line.startswith("```") and not inside:
                    inside = True
                    continue
                elif line.startswith("```") and inside:
                    break
                elif inside:
                    json_lines.append(line)
            text = "\n".join(json_lines)
        return json.loads(text)
    except (anthropic.APIError, json.JSONDecodeError, IndexError, KeyError) as e:
        logger.warning("AI call failed, falling back to keyword method: %s", e)
        return None
