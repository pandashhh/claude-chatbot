import asyncio
import sys
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent))
from main import stream_response, DEFAULT_MODEL, DEFAULT_SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_mock_client(chunks: list[str]) -> MagicMock:
    """Gibt einen Mock-Anthropic-Client zurück, dessen Stream die gegebenen Chunks liefert."""
    mock_stream = MagicMock()

    # Async-Generator, der die Chunks nacheinander ausgibt
    async def async_text_stream():
        for chunk in chunks:
            yield chunk

    mock_stream.text_stream = async_text_stream()

    # Async-Context-Manager, der mock_stream beim Eintritt zurückgibt
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_stream)
    mock_cm.__aexit__ = AsyncMock(return_value=False)

    mock_client = MagicMock()
    mock_client.messages.stream.return_value = mock_cm
    return mock_client


# ---------------------------------------------------------------------------
# 1. stream_response gibt korrekte Parameter an die API weiter
# ---------------------------------------------------------------------------

class TestStreamResponseParameters:
    @pytest.mark.asyncio
    async def test_passes_model(self, capsys):
        client = make_mock_client(["hello"])
        await stream_response(client, model="claude-sonnet-4-6", system="sys", messages=[], max_tokens=512)
        _, kwargs = client.messages.stream.call_args
        assert kwargs["model"] == "claude-sonnet-4-6"

    @pytest.mark.asyncio
    async def test_passes_system(self, capsys):
        client = make_mock_client(["hi"])
        await stream_response(client, model=DEFAULT_MODEL, system="Be brief.", messages=[], max_tokens=256)
        _, kwargs = client.messages.stream.call_args
        assert kwargs["system"] == "Be brief."

    @pytest.mark.asyncio
    async def test_passes_max_tokens(self, capsys):
        client = make_mock_client(["ok"])
        await stream_response(client, model=DEFAULT_MODEL, system="s", messages=[], max_tokens=1024)
        _, kwargs = client.messages.stream.call_args
        assert kwargs["max_tokens"] == 1024

    @pytest.mark.asyncio
    async def test_passes_messages(self, capsys):
        messages = [{"role": "user", "content": "Hello"}]
        client = make_mock_client(["hi"])
        await stream_response(client, model=DEFAULT_MODEL, system="s", messages=messages, max_tokens=256)
        _, kwargs = client.messages.stream.call_args
        assert kwargs["messages"] == messages

    @pytest.mark.asyncio
    async def test_returns_concatenated_chunks(self, capsys):
        client = make_mock_client(["foo", " ", "bar"])
        result = await stream_response(client, model=DEFAULT_MODEL, system="s", messages=[], max_tokens=256)
        assert result == "foo bar"

    @pytest.mark.asyncio
    async def test_prints_chunks_to_stdout(self, capsys):
        client = make_mock_client(["Hello", " World"])
        await stream_response(client, model=DEFAULT_MODEL, system="s", messages=[], max_tokens=256)
        captured = capsys.readouterr()
        assert "Hello" in captured.out
        assert "World" in captured.out


# ---------------------------------------------------------------------------
# 2. conversation_history wird nach einer Antwort korrekt erweitert
# ---------------------------------------------------------------------------

class TestConversationHistory:
    async def _run_one_turn(self, user_input: str, assistant_reply: str) -> list[dict]:
        """Simuliert einen Chat-Durchlauf und gibt die History danach zurück."""
        history: list[dict] = []
        history.append({"role": "user", "content": user_input})

        client = make_mock_client(list(assistant_reply))
        response_text = await stream_response(
            client, model=DEFAULT_MODEL, system="s", messages=history, max_tokens=256
        )
        history.append({"role": "assistant", "content": response_text})
        return history

    @pytest.mark.asyncio
    async def test_user_message_appended(self):
        history = await self._run_one_turn("Hi", "Hello!")
        assert history[0] == {"role": "user", "content": "Hi"}

    @pytest.mark.asyncio
    async def test_assistant_message_appended(self):
        history = await self._run_one_turn("Hi", "Hello!")
        assert history[1] == {"role": "assistant", "content": "Hello!"}

    @pytest.mark.asyncio
    async def test_history_length_after_one_turn(self):
        history = await self._run_one_turn("Ping", "Pong")
        assert len(history) == 2

    @pytest.mark.asyncio
    async def test_history_grows_across_turns(self):
        history: list[dict] = []
        for user_text, reply in [("Q1", "A1"), ("Q2", "A2")]:
            history.append({"role": "user", "content": user_text})
            client = make_mock_client(list(reply))
            text = await stream_response(client, model=DEFAULT_MODEL, system="s", messages=history, max_tokens=256)
            history.append({"role": "assistant", "content": text})
        assert len(history) == 4
        assert history[2]["content"] == "Q2"
        assert history[3]["content"] == "A2"

    @pytest.mark.asyncio
    async def test_roles_alternate(self):
        history: list[dict] = []
        for user_text, reply in [("a", "b"), ("c", "d")]:
            history.append({"role": "user", "content": user_text})
            client = make_mock_client([reply])
            text = await stream_response(client, model=DEFAULT_MODEL, system="s", messages=history, max_tokens=256)
            history.append({"role": "assistant", "content": text})
        roles = [m["role"] for m in history]
        assert roles == ["user", "assistant", "user", "assistant"]


# ---------------------------------------------------------------------------
# 3. Leere Eingaben werden übersprungen (kein API-Call, History unverändert)
# ---------------------------------------------------------------------------

class TestEmptyInputSkipped:
    """
    Die main()-Schleife macht `if not user_input: continue`.
    Wir testen dies, indem wir main() mit einer Eingabesequenz antreiben,
    bei der zuerst leere Eingaben kommen und dann 'exit' — und prüfen,
    dass kein API-Call stattgefunden hat.
    """

    def _run_main_with_inputs(self, inputs: list[str]) -> MagicMock:
        """Führt main() mit den gegebenen Eingaben aus und gibt den Mock-Client zurück."""
        mock_client = MagicMock()
        input_iter = iter(inputs)

        with (
            patch("main.os.getenv", side_effect=lambda k, d=None: "fake-key" if k == "ANTHROPIC_API_KEY" else d),
            patch("main.anthropic.AsyncAnthropic", return_value=mock_client),
            patch("builtins.input", side_effect=lambda _: next(input_iter)),
            patch("builtins.print"),
        ):
            with pytest.raises(SystemExit):
                import main as m
                asyncio.run(m.main())

        return mock_client

    def test_empty_string_skips_api_call(self):
        mock_client = self._run_main_with_inputs(["", "exit"])
        mock_client.messages.stream.assert_not_called()

    def test_whitespace_only_skips_api_call(self):
        mock_client = self._run_main_with_inputs(["   ", "\t", "exit"])
        mock_client.messages.stream.assert_not_called()

    def test_multiple_empty_then_exit(self):
        mock_client = self._run_main_with_inputs(["", "", "", "quit"])
        mock_client.messages.stream.assert_not_called()
