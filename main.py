#!/usr/bin/env python3
import asyncio
import os
import sys
import argparse
import anthropic
from dotenv import load_dotenv

load_dotenv()

DEFAULT_SYSTEM_PROMPT = "You are a helpful AI assistant. Be concise and clear."
DEFAULT_MODEL = "claude-sonnet-4-6"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Claude CLI Chatbot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands during chat:
  exit / quit       Exit the chatbot
  clear             Reset conversation history
  /system TEXT      Change the system prompt mid-conversation
        """,
    )
    parser.add_argument(
        "--system",
        default=os.getenv("SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT),
        help="System prompt (default: env SYSTEM_PROMPT or built-in default)",
    )
    parser.add_argument(
        "--model",
        default=os.getenv("MODEL", DEFAULT_MODEL),
        help="Claude model to use (default: env MODEL or claude-sonnet-4-6)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=1024,
        help="Maximum tokens per response (default: 1024)",
    )
    return parser.parse_args()


async def stream_response(
    client: anthropic.AsyncAnthropic,
    model: str,
    system: str,
    messages: list[dict],
    max_tokens: int,
) -> str:
    full_response = ""
    async with client.messages.stream(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    ) as stream:
        async for text in stream.text_stream:
            print(text, end="", flush=True)
            full_response += text
    print()
    return full_response


async def main() -> None:
    args = parse_args()

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY is not set.", file=sys.stderr)
        print("Create a .env file from .env.example and add your API key.", file=sys.stderr)
        sys.exit(1)

    client = anthropic.AsyncAnthropic(api_key=api_key)
    conversation_history: list[dict] = []
    system_prompt = args.system

    print("╔══════════════════════════════════════╗")
    print("║         Claude CLI Chatbot           ║")
    print("╚══════════════════════════════════════╝")
    print(f"  Model : {args.model}")
    print(f"  System: {system_prompt[:60]}{'...' if len(system_prompt) > 60 else ''}")
    print()
    print("  exit / quit    — beenden")
    print("  clear          — Verlauf löschen")
    print("  /system TEXT   — System Prompt ändern")
    print("─" * 42)

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nTschüss!")
            sys.exit(0)

        if not user_input:
            continue

        lower = user_input.lower()

        if lower in ("exit", "quit"):
            print("Tschüss!")
            sys.exit(0)

        if lower == "clear":
            conversation_history.clear()
            print("  [Konversationsverlauf gelöscht]")
            continue

        if lower.startswith("/system "):
            system_prompt = user_input[len("/system "):].strip()
            preview = system_prompt[:60] + ("..." if len(system_prompt) > 60 else "")
            print(f"  [System Prompt aktualisiert: {preview}]")
            continue

        conversation_history.append({"role": "user", "content": user_input})

        print("\nAssistant: ", end="", flush=True)

        try:
            response_text = await stream_response(
                client=client,
                model=args.model,
                system=system_prompt,
                messages=conversation_history,
                max_tokens=args.max_tokens,
            )
        except anthropic.AuthenticationError:
            print("\nFehler: Ungültiger API-Key. Prüfe ANTHROPIC_API_KEY.", file=sys.stderr)
            conversation_history.pop()
            continue
        except anthropic.RateLimitError:
            print("\nFehler: Rate Limit erreicht. Kurz warten und erneut versuchen.", file=sys.stderr)
            conversation_history.pop()
            continue
        except anthropic.APIStatusError as e:
            print(f"\nAPI-Fehler ({e.status_code}): {e.message}", file=sys.stderr)
            conversation_history.pop()
            continue
        except anthropic.APIConnectionError:
            print("\nFehler: Verbindung fehlgeschlagen. Internetverbindung prüfen.", file=sys.stderr)
            conversation_history.pop()
            continue

        conversation_history.append({"role": "assistant", "content": response_text})


if __name__ == "__main__":
    asyncio.run(main())
