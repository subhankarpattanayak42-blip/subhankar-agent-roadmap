#!/usr/bin/env python3
"""
subhankar-agent-roadmap — Phase 1: Tool-Using Agent

A minimal tool-using agent built from scratch (no frameworks).
Architecture: Augmented LLM + tool loop (Write/Select/Compress primitives).

Usage:
    python3 agent.py "What is the latest on AI agents in 2026?"

Model: OpenRouter (open-weights models supported: DeepSeek, Qwen, GLM-5, etc.)
Tool:  Web search via Tavily
"""

import json
import os
import sys
from typing import Any

import requests

from tools import TOOL_DEFINITIONS, TOOL_NAMES, web_search

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
MODEL = os.environ.get("AGENT_MODEL", "deepseek/deepseek-v4-flash")

SYSTEM_PROMPT = """You are a helpful AI assistant with access to web search.

You have one tool available:
- **web_search(query, count)**: Search the web for current information.

When the user asks a question that requires current or factual information:
1. Use web_search to find relevant results
2. Synthesize the results into a clear answer

When the user asks something you confidently know, you may answer directly without searching.

Always cite your sources by mentioning the URLs from search results.
Be concise but thorough. Use bullet points for lists of information.

If a search fails or returns no results, let the user know honestly."""

# ---------------------------------------------------------------------------
# Tool dispatcher
# ---------------------------------------------------------------------------

def dispatch_tool(name: str, args: dict[str, Any]) -> str:
    """Call the specified tool with the given arguments."""
    if name == "web_search":
        return web_search(args.get("query", ""), args.get("count", 5))
    return f"Error: unknown tool '{name}'"

# ---------------------------------------------------------------------------
# OpenRouter API helpers
# ---------------------------------------------------------------------------

def call_model(messages: list[dict]) -> dict:
    """Send messages to OpenRouter and return the full response JSON."""
    # Build request body compatible with OpenAI chat completions format
    body = {
        "model": MODEL,
        "messages": messages,
        "tools": TOOL_DEFINITIONS,
        "tool_choice": "auto",
        "temperature": 0.3,
    }

    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY environment variable not set")

    resp = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json=body,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def extract_choice(data: dict) -> dict:
    """Extract the first choice from an OpenRouter response."""
    choice = data["choices"][0]
    msg = choice["message"]

    return {
        "role": msg.get("role", "assistant"),
        "content": msg.get("content") or "",
        "tool_calls": msg.get("tool_calls", []),
        "finish_reason": choice.get("finish_reason", "stop"),
    }

# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

def run_agent(user_query: str, max_turns: int = 5) -> None:
    """Run the tool-using agent loop."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_query},
    ]

    print(f"\n🤖 Agent (model: {MODEL.split('/')[-1]})")
    print(f"💬 User: {user_query}\n")

    for turn in range(1, max_turns + 1):
        # --- Step 1: Model decides (Write / Select) ---
        raw = call_model(messages)
        choice = extract_choice(raw)

        # Print token usage (first turn only, or every turn)
        usage = raw.get("usage", {})
        if usage:
            print(f"   [tokens: {usage.get('total_tokens', '?')} | "
                  f"prompt: {usage.get('prompt_tokens', '?')} | "
                  f"completion: {usage.get('completion_tokens', '?')}]")

        tool_calls = choice.get("tool_calls", [])

        if not tool_calls:
            # --- Step 2a: Model replied directly (Stop) ---
            content = choice.get("content", "")
            if content:
                print(f"🤖 {content}\n")
            break

        # --- Step 2b: Model wants to use a tool ---
        for tc in tool_calls:
            fn_name = tc["function"]["name"]
            fn_args = json.loads(tc["function"]["arguments"])
            print(f"🔧 Tool call #{turn}: {fn_name}({json.dumps(fn_args)})")

            # Execute the tool
            result = dispatch_tool(fn_name, fn_args)
            print(f"   Result: {result[:200]}...\n" if len(result) > 200 else f"   Result: {result}\n")

            # Append assistant message with tool call
            messages.append({
                "role": "assistant",
                "content": choice.get("content") or None,
                "tool_calls": [
                    {
                        "id": tc.get("id", f"call_{turn}"),
                        "type": "function",
                        "function": {
                            "name": fn_name,
                            "arguments": tc["function"]["arguments"],
                        },
                    }
                ],
            })

            # Append tool result
            messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id", f"call_{turn}"),
                "content": result,
            })

        # If no more tools called, loop continues to get final response
        if turn == max_turns:
            print("⚠️ Max turns reached. Some results may be incomplete.\n")
            # Do one final call without tool access to synthesize
            raw = call_model(messages)
            choice = extract_choice(raw)
            content = choice.get("content", "")
            if content:
                print(f"🤖 {content}\n")

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 agent.py \"your question here\"")
        sys.exit(1)
    run_agent(" ".join(sys.argv[1:]))
