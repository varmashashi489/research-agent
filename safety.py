"""Stage 5: small safety checks used by the agent and the report writer."""
import os
import re

MAX_TOPIC_LENGTH = 200


def validate_topic(topic: str) -> str:
    """Clean the topic and reject empty or oversized input."""
    topic = re.sub(r"[\x00-\x1f\x7f]+", " ", topic or "").strip()
    topic = re.sub(r"\s+", " ", topic)
    if not topic:
        raise ValueError("Please enter a topic to research.")
    if len(topic) > MAX_TOPIC_LENGTH:
        raise ValueError(f"The topic is too long ({len(topic)} characters). Keep it under {MAX_TOPIC_LENGTH}.")
    return topic


def contains_secret(text: str) -> bool:
    """True if the text contains one of your own API keys (it never should)."""
    for name in ("GEMINI_API_KEY", "TAVILY_API_KEY"):
        value = os.getenv(name, "")
        if len(value) > 8 and value in text:
            return True
    return False
