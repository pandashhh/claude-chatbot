# Claude CLI Chatbot

A lightweight terminal chatbot powered by the [Anthropic API](https://www.anthropic.com/) — with real-time streaming, persistent conversation history, and a fully configurable system prompt.

---

## Features

- **Streaming output** — tokens appear as they are generated, no waiting for the full response
- **Conversation history** — full multi-turn context is maintained across the entire session
- **Configurable system prompt** — set once via CLI flag, environment variable, or change it live mid-conversation with `/system`
- **Model selection** — switch between any Claude model via flag or env var
- **Graceful error handling** — typed Anthropic exceptions surface clear messages without crashing
- **Zero-dependency config** — a single `.env` file is all you need

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| LLM API | [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) |
| Env management | [python-dotenv](https://github.com/theskumar/python-dotenv) |
| Testing | [pytest](https://pytest.org/) + `unittest.mock` |

---

## Installation

**Requirements:** Python 3.11+, an [Anthropic API key](https://console.anthropic.com/)

```bash
# 1. Clone the repository
git clone https://github.com/pandashhh/claude-chatbot.git
cd claude-chatbot

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env
# Open .env and set ANTHROPIC_API_KEY=sk-ant-...
```

---

## Usage

### Basic start

```bash
python main.py
```

### Custom system prompt

```bash
python main.py --system "You are a senior Python engineer. Be concise and use type hints."
```

### Choose a model

```bash
python main.py --model claude-opus-4-7
```

### Increase response length

```bash
python main.py --max-tokens 4096
```

### All options

```
usage: main.py [-h] [--system SYSTEM] [--model MODEL] [--max-tokens MAX_TOKENS]

options:
  --system       System prompt (default: env SYSTEM_PROMPT or built-in default)
  --model        Claude model to use   (default: env MODEL or claude-sonnet-4-6)
  --max-tokens   Maximum tokens per response (default: 1024)
```

---

## Screenshot

<!-- Replace with an actual screenshot: docs/screenshot.png -->
![Claude CLI Chatbot in action](docs/screenshot.png)

> **Example session:**
>
> ```
> ╔══════════════════════════════════════╗
> ║         Claude CLI Chatbot           ║
> ╚══════════════════════════════════════╝
>   Model : claude-sonnet-4-6
>   System: You are a helpful AI assistant. Be concise and clear.
>
>   exit / quit    — stop the chatbot
>   clear          — reset conversation history
>   /system TEXT   — change the system prompt live
> ──────────────────────────────────────────
>
> You: What is the difference between a list and a tuple in Python?
>
> Assistant: Both store ordered sequences, but:
> - **list** is mutable — elements can be added, removed, or changed.
> - **tuple** is immutable — once created, it cannot be modified.
>
> Use tuples for fixed data (e.g. coordinates), lists for collections that change.
>
> You: /system You are a Git expert. Answer only with shell commands.
>   [System prompt updated: You are a Git expert. Answer only with shell commands.]
>
> You: How do I undo the last commit but keep the changes staged?
>
> Assistant: git reset --soft HEAD~1
> ```

---

## In-Chat Commands

| Command | Description |
|---|---|
| `exit` / `quit` | Exit the chatbot |
| `clear` | Reset conversation history (context window stays clean) |
| `/system TEXT` | Replace the system prompt without restarting |

---

## Configuration

All CLI flags can be set permanently via `.env`:

```env
ANTHROPIC_API_KEY=sk-ant-...
SYSTEM_PROMPT=You are a helpful AI assistant. Be concise and clear.
MODEL=claude-sonnet-4-6
```

CLI flags always take precedence over environment variables.

---

## Project Structure

```
claude-chatbot/
├── main.py              # Chatbot entry point — CLI, streaming loop, history
├── requirements.txt     # anthropic, python-dotenv
├── .env.example         # Environment variable template
├── .gitignore
├── README.md
└── tests/
    ├── __init__.py
    └── test_main.py     # pytest — stream params, history, empty-input skip
```

---

## Running Tests

```bash
pytest tests/ -v
```

```
tests/test_main.py::TestStreamResponseParameters::test_passes_model       PASSED
tests/test_main.py::TestStreamResponseParameters::test_passes_system      PASSED
tests/test_main.py::TestStreamResponseParameters::test_passes_max_tokens  PASSED
tests/test_main.py::TestStreamResponseParameters::test_passes_messages    PASSED
tests/test_main.py::TestStreamResponseParameters::test_returns_concatenated_chunks PASSED
tests/test_main.py::TestStreamResponseParameters::test_prints_chunks_to_stdout     PASSED
tests/test_main.py::TestConversationHistory::test_user_message_appended   PASSED
tests/test_main.py::TestConversationHistory::test_assistant_message_appended      PASSED
tests/test_main.py::TestConversationHistory::test_history_length_after_one_turn   PASSED
tests/test_main.py::TestConversationHistory::test_history_grows_across_turns      PASSED
tests/test_main.py::TestConversationHistory::test_roles_alternate         PASSED
tests/test_main.py::TestEmptyInputSkipped::test_empty_string_skips_api_call       PASSED
tests/test_main.py::TestEmptyInputSkipped::test_whitespace_only_skips_api_call    PASSED
tests/test_main.py::TestEmptyInputSkipped::test_multiple_empty_then_exit  PASSED
14 passed in 0.36s
```

---

## License

MIT
