"""Tool definitions for the web-search agent."""
from typing import Any
import requests

# Load from environment variable (set via .env or export)
import os
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")

# ---------------------------------------------------------------------------
# Tool schema (OpenAI-compatible function-calling format)
# ---------------------------------------------------------------------------
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current information. Use this for any question about recent events, facts, or topics you're unsure about.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query string"
                    },
                    "count": {
                        "type": "integer",
                        "description": "Number of results to return (1-10)",
                        "default": 5
                    }
                },
                "required": ["query"]
            }
        }
    }
]

TOOL_NAMES = {t["function"]["name"] for t in TOOL_DEFINITIONS}


def web_search(query: str, count: int = 5) -> str:
    """Execute a web search via Tavily and return formatted results."""
    if not TAVILY_API_KEY or TAVILY_API_KEY == "YOUR_TAVILY_API_KEY":
        return "Error: Tavily API key not configured. Set TAVILY_API_KEY."

    try:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": min(count, 10),
                "include_answer": True,
                "include_raw_content": False,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        lines = []
        if data.get("answer"):
            lines.append(f"Summary: {data['answer']}\n")

        for i, result in enumerate(data.get("results", []), 1):
            title = result.get("title", "No title")
            url = result.get("url", "")
            content = result.get("content", "")
            lines.append(f"{i}. {title}")
            lines.append(f"   URL: {url}")
            lines.append(f"   {content[:300]}")
            lines.append("")

        return "\n".join(lines) if lines else "No results found."

    except Exception as e:
        return f"Search error: {e}"
