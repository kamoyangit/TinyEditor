---
name: llama-cpp-python
description: llama.cppをPythonバインディングで直接使う際の実装ガイド
runAs: subagent
tools: [read_file, write_file]
---
PythonアプリにLLMを内蔵する際は、llama-serverを立てず `llama-cpp-python` の `Llama` クラスを直接使う。
モデルはGGUF形式（例: unsloth/Qwen3.5-4B-GGUF）を `Llama.from_pretrained` でロードする。
推論は `llm.create_chat_completion(messages=[...])` を呼ぶ。