import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

_client: anthropic.AsyncAnthropic | None = None


def get_llm_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        kwargs = {"api_key": os.environ["ANTHROPIC_API_KEY"]}
        base_url = os.getenv("ANTHROPIC_BASE_URL")
        if base_url and base_url != "YOUR_API_URL_HERE":
            kwargs["base_url"] = base_url
        _client = anthropic.AsyncAnthropic(**kwargs)
    return _client
