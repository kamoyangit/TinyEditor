# TinyEditor

Early-stage Python project to embed a local GGUF model (Qwen3.5-4B) via `llama-cpp-python` into an editor app.

## Project
- Stack: Python (pyproject targets `>=3.11`; the local interpreter is 3.10.9), `llama-cpp-python`, `PyYAML`, `textual` (declared, not yet used in code).
- Only module: `src/llm_engine.py` (`LLMEngine`). No CLI entry point exists yet — `pyproject.toml` points at `python_editor_ai.__main__:main`, which is not implemented.
- Local model: `models/qwen3.5-4b.gguf` (~2.6 GB). Model/inference settings live in `model_config.yaml`.
- Dev-agent config: `reasonix.toml` (model `deepseek-v4-flash`, tools limited to bash/read_file/write_file).

## Commands
- Install dependencies: `python3 -m pip install llama-cpp-python pyyaml` (not installed locally; `llama-cpp-python` compiles llama.cpp, so CMake is required).
- Run tests: `.venv/bin/python -m pytest` (install dev deps with `.venv/bin/python -m pip install -r requirements-dev.txt`).
- Smoke-test the engine from the repo root:
  `python3 -c "from src.llm_engine import LLMEngine; print(LLMEngine().chat([{'role':'user','content':'hi'}]))"`

## Architecture
- `src/llm_engine.py` — `LLMEngine` reads `model_config.yaml` (`model` + `inference` sections), loads the model once in `__init__`, and exposes `chat(messages) -> str` returning `choices[0].message.content`.
  - If `model.model_path` is set, loads that local GGUF with `Llama(model_path=...)`; otherwise downloads via `Llama.from_pretrained(repo_id, filename)`.
  - All inference params (`n_ctx`, `n_threads`, `n_gpu_layers`, `verbose`) come from `inference`.
- `model_config.yaml` — the single source of truth for model and sampling/context settings.
- `src/llama-cpp-python.py` — standalone usage snippet/probe, not imported by the app.

## Conventions
- Use `llama-cpp-python`'s `Llama` class directly; do not run a separate `llama-server`.
- Load model config through `model_config.yaml` instead of hard-coding paths or params (see `.reasonix/skills/llama-cpp-python.md`).
- Read config with `Path(...).read_text()` + `yaml.safe_load`; keep config comments in Japanese.

## Notes
- To use the bundled model, uncomment/set `model_path: "./models/qwen3.5-4b.gguf"` in `model_config.yaml`; as written, `LLMEngine` will try to fetch `unsloth/Qwen3.5-4B-GGUF` from Hugging Face.
- The `python_editor_ai` package, its `__main__`, and the `python-editor-ai` script target do not exist yet; packaging/import layout still needs to be set up.
