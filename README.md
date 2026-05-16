# subhankar-agent-roadmap 🎯

**Phase 1 deliverable** — A minimal tool-using agent built from scratch (no frameworks).

## What it does

A CLI agent that answers questions using **web search**. Built using the **Augmented LLM** pattern:
- **Write**: LLM generates responses
- **Select**: LLM decides when to use web_search
- **Compress**: LLM synthesizes search results into answers
- **Isolate**: Web search runs in a sandboxed API call

## Architecture

```
User Query
    │
    ▼
┌─────────────────┐
│  Agent Loop      │
│  (model decides) │
└──────┬──────────┘
       │
   ┌───┴───┐
   │       │
   ▼       ▼
 Reply   Tool Call
          │
          ▼
      web_search()
          │
          ▼
     Search Result
          │
          ▼
    Model synthesizes
          │
          ▼
      Final Answer
```

**Key design decisions:**
- No LangChain, no CrewAI — raw function calling API
- Model-agnostic (works with any OpenRouter model — DeepSeek, Qwen, GLM-5, etc.)
- Tavily for web search (fast, structured results)
- Tool error handling built into the loop

## Usage

```bash
# Set a different model (optional — default: DeepSeek V4)
export AGENT_MODEL="openrouter/qwen/qwen-2.5-72b-instruct"

# Ask anything
python3 agent.py "What happened in AI this week?"
```

## What I learned

1. **The harness matters more than the model.** A simple 150-line loop with web search outperforms a complex framework with a weaker architecture.

2. **Tool calling format is universal.** OpenAI-compatible function definitions work across DeepSeek, Qwen, GLM-5, and Claude. The schema is the standard.

3. **Error handling is non-negotiable.** When web search fails, the agent needs to tell the user honestly — not hallucinate an answer.

4. **Max turns are a safety valve.** Without a turn limit, a confused agent can loop forever calling tools. This is the "Isolate" primitive in action.

5. **Temperature matters for tool use.** Too high → model invents tool arguments. 0.3 is the sweet spot for reliable function calling.

## Stack

| Component | Choice | Why |
|-----------|--------|-----|
| Model | DeepSeek V4 (OpenRouter) | Open weights, excellent tool calling |
| Web Search | Tavily | Fast, structured, includes summary |
| Agent Loop | Raw Python | Learn the primitives without framework abstraction |
| API Format | OpenAI-compatible | Works across all major model providers |

## Next steps (Phase 2)

- Add memory (persist conversation history)
- Add more tools (calculator, file read, code execution)
- Build a Deep Research agent with multi-turn search planning

---

Built as part of [Agent Engineering Roadmap 2026](https://github.com/codejunkie99/agent-roadmap-2026)
