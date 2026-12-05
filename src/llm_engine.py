"""llama-cpp-python の ``Llama`` をラップする推論エンジン。

llama-server を立てず、HTTP クライアントも使わずに、プロセス内で GGUF モデルを
直接ロードしてチャット推論を行う。
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from llama_cpp import Llama


class LLMEngine:
    """GGUF モデルをロードし、チャット推論を提供する。

    ``model_config.yaml`` の ``model`` / ``inference`` / ``generation``
    セクションを読み、``llama_cpp.Llama`` を直接呼び出す。
    """

    REQUIRED_MODEL_KEYS = ("repo_id", "filename")
    REQUIRED_INFERENCE_KEYS = ("n_ctx", "n_threads", "n_gpu_layers", "verbose")

    def __init__(self, config_path: str | Path = "model_config.yaml") -> None:
        self.config_path = Path(config_path).resolve()
        self.config = self._load_config(self.config_path)
        self._model_cfg: dict[str, Any] = self.config["model"]
        self._generation_cfg: dict[str, Any] = self.config.get("generation") or {}
        self.llm: Llama = self._load_model()

    @staticmethod
    def _load_config(config_path: Path) -> dict[str, Any]:
        """設定ファイルを読み込み、必須キーを検証して返す。"""
        if not config_path.is_file():
            raise FileNotFoundError(f"設定ファイルが見つかりません: {config_path}")

        try:
            config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ValueError(f"設定ファイルの YAML が不正です: {config_path}") from exc

        if not isinstance(config, dict):
            raise ValueError(f"設定ファイルの形式が不正です: {config_path}")

        for section in ("model", "inference"):
            if not isinstance(config.get(section), dict):
                raise ValueError(
                    f"設定ファイルに '{section}' セクションがありません: {config_path}"
                )

        for key in LLMEngine.REQUIRED_INFERENCE_KEYS:
            if key not in config["inference"]:
                raise ValueError(
                    f"設定ファイルの 'inference.{key}' がありません: {config_path}"
                )

        model_cfg = config["model"]
        if "model_path" not in model_cfg:
            for key in LLMEngine.REQUIRED_MODEL_KEYS:
                if key not in model_cfg:
                    raise ValueError(
                        f"設定ファイルの 'model.{key}' がありません: {config_path}"
                    )

        return config

    def _load_model(self) -> Llama:
        """設定に従って ``Llama`` インスタンスを生成する。

        ``llama_cpp`` の import をここに遅延させることで、モデルをロードせずに
        設定ファイルの検証だけを行うこともできる。
        """
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise ImportError(
                "llama-cpp-python がインストールされていません。"
                "'python3 -m pip install llama-cpp-python' を実行してください。"
            ) from exc

        infer_cfg: dict[str, Any] = self.config["inference"]
        kwargs: dict[str, Any] = {
            "n_ctx": infer_cfg["n_ctx"],
            "n_threads": infer_cfg["n_threads"],
            "n_gpu_layers": infer_cfg["n_gpu_layers"],
            "verbose": infer_cfg["verbose"],
        }

        model_path = self._model_cfg.get("model_path")
        if model_path:
            path = Path(model_path)
            if not path.is_absolute():
                # 設定ファイルからの相対パスとして解決する
                path = self.config_path.parent / path
            if not path.is_file():
                raise FileNotFoundError(f"GGUF モデルが見つかりません: {path}")
            return Llama(model_path=str(path), **kwargs)

        return Llama.from_pretrained(
            repo_id=self._model_cfg["repo_id"],
            filename=self._model_cfg["filename"],
            **kwargs,
        )

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """チャット形式のメッセージを送り、応答テキストを返す。

        ``generation`` セクションの値を既定の生成パラメータとして使い、
        ``kwargs`` で個別に上書きできる（例: ``temperature=0.7``）。
        """
        params: dict[str, Any] = {**self._generation_cfg, **kwargs}
        out = self.llm.create_chat_completion(messages=messages, **params)
        return out["choices"][0]["message"]["content"] or ""
