from __future__ import annotations

import sys
from pathlib import Path

import pytest
from textual.widgets import Input, Markdown, TextArea

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import src.editor as editor_module
from src.editor import ConfirmOverwriteScreen, EditorApp


class FakeLLMEngine:
    """モデルをロードせず、即座に固定の応答を返すテスト用エンジン。"""

    instances: list["FakeLLMEngine"] = []

    def __init__(self, *args, **kwargs) -> None:
        self.messages: list[dict[str, str]] = []
        FakeLLMEngine.instances.append(self)

    def chat(self, messages, **kwargs) -> str:
        self.messages = messages
        return "```python\ndef generated():\n    pass\n```"


@pytest.fixture
def fake_engine(monkeypatch):
    FakeLLMEngine.instances.clear()
    monkeypatch.setattr(editor_module, "LLMEngine", FakeLLMEngine)
    return FakeLLMEngine


async def _start(app: EditorApp, pilot) -> None:
    await app.workers.wait_for_complete()
    await pilot.pause()


async def test_target_code_uses_cursor_line(fake_engine):
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        editor.load_text("def add(a, b):\n    return a + b\n")
        editor.move_cursor((1, 4))

        assert app._target_code() == "    return a + b"


async def test_target_code_uses_selection(fake_engine):
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        editor.load_text("def add(a, b):\n    return a + b\n")
        editor.select_all()

        assert app._target_code() == "def add(a, b):\n    return a + b\n"


async def test_ctrl_g_generates_and_f5_inserts(fake_engine):
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        assert app._engine_ready is True

        prompt = app.query_one("#prompt", Input)
        prompt.value = "hello と表示する関数"
        await pilot.press("ctrl+g")
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert app._last_generated_code == "def generated():\n    pass"
        assert "def generated" in app.query_one("#review", Markdown)._markdown

        editor = app.query_one("#editor", TextArea)
        editor.load_text("")
        editor.focus()
        await pilot.press("f5")
        await pilot.pause()

        assert editor.text == "def generated():\n    pass"


async def test_ctrl_k_sends_cursor_line(fake_engine):
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        editor.load_text("def add(a, b):\n    return a - b\n")
        editor.move_cursor((1, 4))

        await pilot.press("ctrl+k")
        await app.workers.wait_for_complete()
        await pilot.pause()

        engine = app.engine
        assert engine.messages[0]["content"] == editor_module.REVIEW_PROMPT
        assert "return a - b" in engine.messages[1]["content"]
        assert "def generated" in app.query_one("#review", Markdown)._markdown


async def test_save_and_open_file(fake_engine, tmp_path):
    app = EditorApp()
    target = tmp_path / "sample.py"
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        filepath = app.query_one("#filepath", Input)

        editor.load_text("print('hello')\n")
        filepath.value = str(target)
        await pilot.press("ctrl+s")
        await pilot.pause()

        assert target.read_text(encoding="utf-8") == "print('hello')\n"

        editor.load_text("")
        await pilot.press("ctrl+o")
        await pilot.pause()

        assert editor.text == "print('hello')\n"


async def test_save_existing_file_can_be_cancelled(fake_engine, tmp_path):
    app = EditorApp()
    target = tmp_path / "existing.py"
    target.write_text("old\n", encoding="utf-8")
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        filepath = app.query_one("#filepath", Input)

        editor.load_text("new\n")
        filepath.value = str(target)
        await pilot.press("ctrl+s")
        await pilot.pause()

        assert isinstance(app.screen, ConfirmOverwriteScreen)

        await pilot.click("#no")
        await pilot.pause()

        assert target.read_text(encoding="utf-8") == "old\n"
        assert editor.text == "new\n"


async def test_save_existing_file_overwrites_when_confirmed(fake_engine, tmp_path):
    app = EditorApp()
    target = tmp_path / "existing.py"
    target.write_text("old\n", encoding="utf-8")
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        filepath = app.query_one("#filepath", Input)

        editor.load_text("new\n")
        filepath.value = str(target)
        await pilot.press("ctrl+s")
        await pilot.pause()
        await pilot.click("#yes")
        await pilot.pause()

        assert target.read_text(encoding="utf-8") == "new\n"


async def test_open_missing_file_leaves_editor_unchanged(fake_engine, tmp_path):
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        editor = app.query_one("#editor", TextArea)
        filepath = app.query_one("#filepath", Input)

        editor.load_text("original")
        filepath.value = str(tmp_path / "missing.py")
        await pilot.press("ctrl+o")
        await pilot.pause()

        assert editor.text == "original"


async def test_generate_requires_loaded_model(monkeypatch):
    class FailingEngine:
        def __init__(self, *args, **kwargs) -> None:
            raise RuntimeError("model unavailable")

    monkeypatch.setattr(editor_module, "LLMEngine", FailingEngine)
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        assert app._engine_ready is False

        prompt = app.query_one("#prompt", Input)
        prompt.value = "test"
        await pilot.press("ctrl+g")
        await pilot.pause()

        assert app._last_generated_code == ""


async def test_llm_is_not_called_while_busy(fake_engine):
    app = EditorApp()
    async with app.run_test() as pilot:
        await _start(app, pilot)
        app._busy = True

        editor = app.query_one("#editor", TextArea)
        editor.load_text("x = 1")

        await pilot.press("ctrl+k")
        await pilot.pause()

        assert app.engine.messages == []


def test_prompts_reject_embedded_instructions():
    assert "従わず" in editor_module.REVIEW_PROMPT
    assert "埋め込まない" in editor_module.GENERATION_PROMPT
