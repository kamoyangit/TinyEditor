"""Textual ベースの TUI エディタと LLM アシスト。"""

from __future__ import annotations

import re
from pathlib import Path

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Footer, Header, Input, Markdown, Static, TextArea

try:
    from .llm_engine import LLMEngine
except ImportError:  # python3 src/editor.py で直接実行する場合
    from llm_engine import LLMEngine


REVIEW_PROMPT = (
    "あなたはPythonのコードレビュアーです。"
    "与えられたコードの問題点（バグ、可読性、性能、セキュリティ）を指摘し、"
    "具体的な修正案をMarkdownで簡潔に示してください。"
)

GENERATION_PROMPT = (
    "あなたはPythonのコード生成アシスタントです。"
    "ユーザーの自然言語の指示に従ってPythonコードを生成してください。"
    "コードは必ず ```python のコードブロックで囲み、必要に応じて短い説明を添えてください。"
)

_CODE_BLOCK_PATTERN = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL)


class EditorApp(App):
    """エディタ本体とレビュー/生成結果ペインを持つ TUI。"""

    TITLE = "TinyEditor"
    SUB_TITLE = "AI Assist"

    CSS = """
    #prompt {
        height: 3;
    }
    #filepath {
        height: 3;
    }
    #main {
        height: 1fr;
    }
    #editor {
        width: 2fr;
        height: 1fr;
    }
    #review {
        width: 1fr;
        height: 1fr;
        border-left: solid $panel;
        padding: 0 1;
    }
    #status {
        height: 1;
        padding: 0 1;
        background: $panel;
    }
    """

    BINDINGS = [
        Binding("ctrl+k", "review", "AIレビュー", priority=True),
        Binding("ctrl+g", "generate", "コード生成", priority=True),
        Binding("f5", "insert_code", "生成コード挿入", priority=True),
        Binding("ctrl+o", "open_file", "開く", priority=True),
        Binding("ctrl+s", "save_file", "保存", priority=True),
        Binding("ctrl+q", "quit", "終了"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.engine: LLMEngine | None = None
        self._engine_ready = False
        self._busy = False
        self._last_generated_code = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield Input(
            placeholder="自然言語で指示（例: フィボナッチ関数を書いて）",
            id="prompt",
        )
        yield Input(
            placeholder="ファイルパス（Ctrl+O: 読み込み / Ctrl+S: 保存）",
            id="filepath",
        )
        with Horizontal(id="main"):
            yield TextArea("", language="python", id="editor")
            yield Markdown(
                "Ctrl+K: レビュー / Ctrl+G: コード生成 / F5: 生成コードを挿入",
                id="review",
            )
        yield Static("モデルをロード中...", id="status")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#editor", TextArea).focus()
        self._load_engine()

    @work(thread=True, group="model")
    def _load_engine(self) -> None:
        """モデルのロードをバックグラウンドで行う。"""
        try:
            engine = LLMEngine()
        except Exception as exc:  # UI にエラーを表示する
            self.call_from_thread(self._on_engine_error, exc)
        else:
            self.call_from_thread(self._on_engine_ready, engine)

    def _on_engine_ready(self, engine: LLMEngine) -> None:
        self.engine = engine
        self._engine_ready = True
        self.query_one("#status", Static).update("モデル準備完了")

    def _on_engine_error(self, exc: Exception) -> None:
        self.query_one("#status", Static).update(f"モデルロード失敗: {exc}")

    def action_review(self) -> None:
        """選択コード、なければカーソル行を LLM にレビューさせる。"""
        if not self._can_run_llm():
            return

        code = self._target_code()
        if not code.strip():
            self.notify("レビューするコードがありません", severity="warning")
            return

        self._busy = True
        self._set_result("⏳ レビュー中...")
        self._review_in_background(code)

    def action_generate(self) -> None:
        """入力欄の自然言語指示からコードを生成する。"""
        if not self._can_run_llm():
            return

        prompt = self.query_one("#prompt", Input).value.strip()
        if not prompt:
            self.notify("生成したいコードの指示を入力してください", severity="warning")
            return

        self._busy = True
        self._set_result("⏳ コード生成中...")
        self._generate_in_background(prompt)

    def _can_run_llm(self) -> bool:
        if self._busy:
            self.notify("LLM 実行中です", severity="warning")
            return False
        if not self._engine_ready or self.engine is None:
            self.notify("モデルをロード中です。しばらくお待ちください", severity="warning")
            return False
        return True

    def _target_code(self) -> str:
        """選択中のコードを返す。未選択ならカーソル行を返す。"""
        editor = self.query_one("#editor", TextArea)
        selected = editor.selected_text
        if selected.strip():
            return selected
        row, _ = editor.cursor_location
        return editor.document.get_line(row)

    @work(thread=True, exclusive=True, group="llm")
    def _review_in_background(self, code: str) -> None:
        """llama.cpp の推論を別スレッドで実行し、UI を止めない。"""
        try:
            if self.engine is None:
                raise RuntimeError("モデルがまだロードされていません")
            result = self.engine.chat(
                [
                    {"role": "system", "content": REVIEW_PROMPT},
                    {"role": "user", "content": f"```python\n{code}\n```"},
                ]
            )
        except Exception as exc:  # UI にエラーを表示する
            self.call_from_thread(self._finish_review, f"**エラー**: {exc}")
        else:
            self.call_from_thread(self._finish_review, result)

    @work(thread=True, exclusive=True, group="llm")
    def _generate_in_background(self, prompt: str) -> None:
        """自然言語の指示からのコード生成を別スレッドで実行する。"""
        try:
            if self.engine is None:
                raise RuntimeError("モデルがまだロードされていません")
            result = self.engine.chat(
                [
                    {"role": "system", "content": GENERATION_PROMPT},
                    {"role": "user", "content": prompt},
                ]
            )
        except Exception as exc:  # UI にエラーを表示する
            self.call_from_thread(self._finish_generation, f"**エラー**: {exc}", False)
        else:
            self.call_from_thread(self._finish_generation, result, True)

    def action_insert_code(self) -> None:
        """直前に生成したコードをカーソル位置（選択時は選択範囲）に挿入する。"""
        if not self._last_generated_code:
            self.notify(
                "挿入する生成コードがありません。先に Ctrl+G で生成してください",
                severity="warning",
            )
            return

        editor = self.query_one("#editor", TextArea)
        start, end = editor.selection.start, editor.selection.end
        if start != end:
            editor.replace(self._last_generated_code, start, end)
        else:
            editor.insert(self._last_generated_code)
        editor.focus()
        self.notify("生成コードを挿入しました")

    def action_open_file(self) -> None:
        """ファイルパスの Python スクリプトをエディタに読み込む。"""
        path_text = self.query_one("#filepath", Input).value.strip()
        if not path_text:
            self.notify("読み込むファイルパスを入力してください", severity="warning")
            return

        path = Path(path_text).expanduser()
        if not path.is_file():
            self.notify(f"ファイルが見つかりません: {path}", severity="error")
            return

        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            self.notify(f"読み込みに失敗しました: {exc}", severity="error")
            return

        self.query_one("#editor", TextArea).load_text(text)
        self.query_one("#filepath", Input).value = str(path)
        self.query_one("#status", Static).update(f"読み込み: {path}")

    def action_save_file(self) -> None:
        """エディタの内容をファイルパスのファイルに書き出す。"""
        path_text = self.query_one("#filepath", Input).value.strip()
        if not path_text:
            self.notify("保存先のファイルパスを入力してください", severity="warning")
            return

        path = Path(path_text).expanduser()
        editor = self.query_one("#editor", TextArea)
        try:
            path.write_text(editor.text, encoding="utf-8")
        except OSError as exc:
            self.notify(f"保存に失敗しました: {exc}", severity="error")
            return

        self.query_one("#filepath", Input).value = str(path)
        self.query_one("#status", Static).update(f"保存: {path}")
        self.notify(f"保存しました: {path}")

    @on(Input.Submitted, "#prompt")
    def _on_prompt_submitted(self, event: Input.Submitted) -> None:
        self.action_generate()

    @on(Input.Submitted, "#filepath")
    def _on_filepath_submitted(self, event: Input.Submitted) -> None:
        self.action_open_file()

    @staticmethod
    def _extract_code(text: str) -> str:
        """Markdown のコードブロックから最初のコードを取り出す。"""
        match = _CODE_BLOCK_PATTERN.search(text)
        return match.group(1).strip() if match else text.strip()

    def _set_result(self, text: str) -> None:
        self.query_one("#review", Markdown).update(text)

    def _finish_review(self, text: str) -> None:
        self._busy = False
        self._last_generated_code = ""
        self._set_result(text)

    def _finish_generation(self, text: str, ok: bool) -> None:
        self._busy = False
        self._last_generated_code = self._extract_code(text) if ok else ""
        self._set_result(text)


if __name__ == "__main__":
    EditorApp().run()
