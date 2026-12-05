from llama_cpp import Llama

llm = Llama.from_pretrained(
    repo_id="unsloth/Qwen3.5-4B-GGUF",
    filename="Qwen3.5-4B-Q4_K_M.gguf",
    n_ctx=8192,
    n_threads=8,
    n_gpu_layers=-1,  # GPU使用時
    verbose=False,
)
response = llm.create_chat_completion(
    messages=[{"role": "user", "content": "..."}],
)