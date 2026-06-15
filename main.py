#!/usr/bin/env python3
# Einstiegspunkt für den Claude CLI Chatbot — macht die Datei direkt ausführbar
import asyncio      # Für die async Event-Loop (asyncio.run am Ende)
import os           # Für os.getenv, um Umgebungsvariablen auszulesen
import sys          # Für sys.exit und sys.stderr (Fehlermeldungen)
import argparse     # Zum Parsen von CLI-Argumenten (--model, --system, ...)
import anthropic    # Das offizielle Anthropic-SDK für Claude-API-Aufrufe
from dotenv import load_dotenv  # Lädt .env-Datei in os.environ, damit API-Key verfügbar ist

load_dotenv()  # Muss vor dem ersten os.getenv-Aufruf stehen, sonst fehlt der Key

# Fallback-Werte, wenn weder CLI-Argument noch Umgebungsvariable gesetzt ist
DEFAULT_SYSTEM_PROMPT = "You are a helpful AI assistant. Be concise and clear."
DEFAULT_MODEL = "claude-sonnet-4-6"


def parse_args() -> argparse.Namespace:
    """Parst CLI-Argumente und gibt sie als Namespace zurück.

    Argumente:
        --system     Überschreibt den System-Prompt (Standard: env SYSTEM_PROMPT)
        --model      Wählt das Claude-Modell (Standard: env MODEL)
        --max-tokens Maximale Tokens pro Antwort (Standard: 1024)

    Rückgabe:
        argparse.Namespace mit den Feldern system, model, max_tokens
    """
    parser = argparse.ArgumentParser(
        description="Claude CLI Chatbot",
        formatter_class=argparse.RawDescriptionHelpFormatter,  # Bewahrt Zeilenumbrüche im epilog
        epilog="""
Commands during chat:
  exit / quit       Exit the chatbot
  clear             Reset conversation history
  /system TEXT      Change the system prompt mid-conversation
        """,
    )
    parser.add_argument(
        "--system",
        default=os.getenv("SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT),  # Env-Var hat Vorrang vor Konstante
        help="System prompt (default: env SYSTEM_PROMPT or built-in default)",
    )
    parser.add_argument(
        "--model",
        default=os.getenv("MODEL", DEFAULT_MODEL),  # Erlaubt Modellwechsel ohne Code-Änderung
        help="Claude model to use (default: env MODEL or claude-sonnet-4-6)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=1024,  # 1024 reicht für kurze Antworten und hält Kosten niedrig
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
    """Sendet eine Nachricht an Claude und streamt die Antwort zeichenweise auf stdout.

    Durch Streaming sieht der User die Antwort sofort, statt auf den kompletten Text zu warten.

    Parameter:
        client     AsyncAnthropic-Instanz für API-Aufrufe
        model      Claude-Modell-ID (z.B. 'claude-sonnet-4-6')
        system     System-Prompt, der Claudes Verhalten steuert
        messages   Bisheriger Gesprächsverlauf als Liste von role/content-Dicts
        max_tokens Obergrenze für die Antwortlänge in Tokens

    Rückgabe:
        Der vollständige Antworttext als String (alle Chunks zusammengefügt)
    """
    full_response = ""  # Sammelt alle gestreamten Chunks für die History
    async with client.messages.stream(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    ) as stream:
        async for text in stream.text_stream:  # Jeder Chunk trifft ein, sobald er generiert wird
            print(text, end="", flush=True)    # end="" verhindert Zeilenumbruch zwischen Chunks
            full_response += text              # Chunk zum Gesamttext hinzufügen
    print()        # Zeilenumbruch nach der vollständigen Antwort für saubere Ausgabe
    return full_response


async def main() -> None:
    """Hauptschleife des Chatbots: liest Eingaben, ruft Claude auf und zeigt Antworten."""
    args = parse_args()  # CLI-Argumente einlesen bevor irgendetwas anderes passiert

    # API-Key aus .env oder Umgebung holen — ohne Key kein sinnvoller Start
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY is not set.", file=sys.stderr)
        print("Create a .env file from .env.example and add your API key.", file=sys.stderr)
        sys.exit(1)  # Mit Exit-Code 1 beenden, damit Skripte den Fehler erkennen können

    # AsyncAnthropic statt Anthropic, weil stream_response async/await nutzt
    client = anthropic.AsyncAnthropic(api_key=api_key)
    conversation_history: list[dict] = []  # Wächst mit jeder Runde — gibt Claude Kontext
    system_prompt = args.system            # Kann per /system-Befehl während der Session geändert werden

    # Willkommensbanner mit aktuellen Einstellungen anzeigen
    print("╔══════════════════════════════════════╗")
    print("║         Claude CLI Chatbot           ║")
    print("╚══════════════════════════════════════╝")
    print(f"  Model : {args.model}")
    print(f"  System: {system_prompt[:60]}{'...' if len(system_prompt) > 60 else ''}")  # Kürzen bei sehr langen Prompts
    print()
    print("  exit / quit    — beenden")
    print("  clear          — Verlauf löschen")
    print("  /system TEXT   — System Prompt ändern")
    print("─" * 42)

    while True:
        try:
            user_input = input("\nYou: ").strip()  # strip() entfernt führende/endende Leerzeichen
        except (KeyboardInterrupt, EOFError):
            # Ctrl+C oder Ctrl+D sauber behandeln statt mit Traceback abzustürzen
            print("\nTschüss!")
            sys.exit(0)

        if not user_input:
            continue  # Leere Eingabe ignorieren — kein sinnloser API-Call

        lower = user_input.lower()  # Einmalig klein schreiben, damit Vergleiche case-insensitiv sind

        if lower in ("exit", "quit"):
            print("Tschüss!")
            sys.exit(0)

        if lower == "clear":
            conversation_history.clear()  # History leeren, damit Claude keinen alten Kontext mehr hat
            print("  [Konversationsverlauf gelöscht]")
            continue

        if lower.startswith("/system "):
            # Originale Eingabe nutzen (nicht lower), damit Groß-/Kleinschreibung im Prompt erhalten bleibt
            system_prompt = user_input[len("/system "):].strip()
            preview = system_prompt[:60] + ("..." if len(system_prompt) > 60 else "")
            print(f"  [System Prompt aktualisiert: {preview}]")
            continue

        # Nutzernachricht zur History hinzufügen bevor der API-Call passiert
        conversation_history.append({"role": "user", "content": user_input})

        print("\nAssistant: ", end="", flush=True)  # flush nötig, damit der Text vor dem Stream erscheint

        try:
            response_text = await stream_response(
                client=client,
                model=args.model,
                system=system_prompt,
                messages=conversation_history,
                max_tokens=args.max_tokens,
            )
        except anthropic.AuthenticationError:
            # Falscher oder abgelaufener API-Key — User muss .env prüfen
            print("\nFehler: Ungültiger API-Key. Prüfe ANTHROPIC_API_KEY.", file=sys.stderr)
            conversation_history.pop()  # Fehlgeschlagene Nachricht wieder entfernen, um History konsistent zu halten
            continue
        except anthropic.RateLimitError:
            # API-Kontingent ausgeschöpft — kurze Pause hilft meist
            print("\nFehler: Rate Limit erreicht. Kurz warten und erneut versuchen.", file=sys.stderr)
            conversation_history.pop()
            continue
        except anthropic.APIStatusError as e:
            # Alle anderen HTTP-Fehler (4xx/5xx) von der API-Seite
            print(f"\nAPI-Fehler ({e.status_code}): {e.message}", file=sys.stderr)
            conversation_history.pop()
            continue
        except anthropic.APIConnectionError:
            # Netzwerkfehler — kein DNS, kein Internet, Firewall o.Ä.
            print("\nFehler: Verbindung fehlgeschlagen. Internetverbindung prüfen.", file=sys.stderr)
            conversation_history.pop()
            continue

        # Nur bei Erfolg zur History hinzufügen — so bleibt user/assistant immer abwechselnd
        conversation_history.append({"role": "assistant", "content": response_text})


if __name__ == "__main__":
    asyncio.run(main())  # asyncio.run erstellt die Event-Loop und führt main() aus
