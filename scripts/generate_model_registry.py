#!/usr/bin/env python3
"""Generate the HiTechCloud NVIDIA AI Hub custom model registry.

Expands curated model families (LLM, code, vision, embedding, rerank, ASR, TTS,
safety, reasoning, agent/tools, domain, Vietnamese) into per-model YAML
manifests under ``registry/models/<category>/<slug>.yaml`` plus an ``index.yaml``
used by the Hub backend (``/api/models/registry``) and the MCP server.

Usage:
    python3 scripts/generate_model_registry.py [--out registry/models]

The output is deterministic so the registry can be regenerated and diffed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path

import yaml

SCHEMA_VERSION = 1
GENERATOR_VERSION = "1.0.0"

# Category metadata: label + bilingual descriptions.
CATEGORIES = {
    "llm": {
        "label": "General LLM",
        "task": "text-generation",
        "desc_en": "General-purpose large language model for chat, summarization and reasoning.",
        "desc_vi": "Mô hình ngôn ngữ lớn đa dụng cho hội thoại, tóm tắt và suy luận.",
    },
    "code": {
        "label": "Code LLM",
        "task": "code-generation",
        "desc_en": "Code-focused model for generation, completion, refactoring and debugging.",
        "desc_vi": "Mô hình chuyên về sinh code, hoàn thiện, tái cấu trúc và gỡ lỗi.",
    },
    "reasoning": {
        "label": "Reasoning LLM",
        "task": "text-generation",
        "desc_en": "Reasoning-tuned model with long chain-of-thought for math, science and planning.",
        "desc_vi": "Mô hình tinh chỉnh suy luận chuỗi tư duy dài cho toán, khoa học và lập kế hoạch.",
    },
    "agent": {
        "label": "Agent & Tools",
        "task": "text-generation",
        "desc_en": "Tool-calling / function-calling model tuned for agents and automation.",
        "desc_vi": "Mô hình hỗ trợ gọi công cụ (function calling) cho agent và tự động hóa.",
    },
    "vision": {
        "label": "Vision & VLM",
        "task": "image-text-to-text",
        "desc_en": "Vision-language model for image understanding, OCR and visual Q&A.",
        "desc_vi": "Mô hình thị giác-ngôn ngữ cho hiểu ảnh, OCR và hỏi đáp hình ảnh.",
    },
    "multimodal": {
        "label": "Multimodal",
        "task": "multimodal",
        "desc_en": "Multimodal model handling text, image, audio or video together.",
        "desc_vi": "Mô hình đa phương thức xử lý text, ảnh, âm thanh hoặc video.",
    },
    "embedding": {
        "label": "Embedding",
        "task": "feature-extraction",
        "desc_en": "Text embedding model for semantic search, RAG and clustering.",
        "desc_vi": "Mô hình embedding cho tìm kiếm ngữ nghĩa, RAG và phân cụm.",
    },
    "rerank": {
        "label": "Reranker",
        "task": "text-ranking",
        "desc_en": "Reranking model to improve retrieval precision in RAG pipelines.",
        "desc_vi": "Mô hình rerank tăng độ chính xác truy vấn trong pipeline RAG.",
    },
    "asr": {
        "label": "Speech Recognition",
        "task": "automatic-speech-recognition",
        "desc_en": "Speech-to-text model for transcription and voice pipelines.",
        "desc_vi": "Mô hình chuyển giọng nói thành văn bản cho bản ghi và pipeline giọng nói.",
    },
    "tts": {
        "label": "Text-to-Speech",
        "task": "text-to-speech",
        "desc_en": "Speech synthesis model for natural voice generation.",
        "desc_vi": "Mô hình tổng hợp giọng nói tự nhiên.",
    },
    "safety": {
        "label": "Safety & Moderation",
        "task": "text-classification",
        "desc_en": "Guardrail model for prompt safety, content moderation and policy checks.",
        "desc_vi": "Mô hình guardrail kiểm duyệt nội dung, an toàn prompt và chính sách.",
    },
    "domain": {
        "label": "Domain Expert",
        "task": "text-generation",
        "desc_en": "Domain-specialized model (medical, finance, legal, science).",
        "desc_vi": "Mô hình chuyên ngành (y tế, tài chính, pháp lý, khoa học).",
    },
    "vietnamese": {
        "label": "Vietnamese NLP",
        "task": "text-generation",
        "desc_en": "Vietnamese language model tuned for local NLP workloads.",
        "desc_vi": "Mô hình tiếng Việt tinh chỉnh cho các tác vụ NLP bản địa.",
    },
}

RECIPE_HINTS = {
    "llm": ["ollama-runtime", "open-webui", "anythingllm", "litellm-proxy", "llamacpp-server"],
    "code": ["ollama-runtime", "llamacpp-server", "litellm-proxy", "open-webui"],
    "reasoning": ["ollama-runtime", "open-webui", "litellm-proxy"],
    "agent": ["ollama-runtime", "litellm-proxy", "n8n-ai-starter", "flowise-rag-preset"],
    "vision": ["ollama-runtime", "live-vlm-webui", "open-webui"],
    "multimodal": ["ollama-runtime", "open-webui", "live-vlm-webui"],
    "embedding": ["infinity-embeddings-runtime", "anythingllm", "llamaindex-starter", "haystack-studio"],
    "rerank": ["infinity-embeddings-runtime", "haystack-studio", "llamaindex-starter"],
    "asr": ["ollama-runtime", "whisper-starter"],
    "tts": ["ollama-runtime"],
    "safety": ["ollama-runtime", "litellm-proxy"],
    "domain": ["ollama-runtime", "open-webui", "anythingllm"],
    "vietnamese": ["ollama-runtime", "open-webui", "anythingllm"],
}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9.]+", "-", value)
    return value.strip("-")


def _params_float(size: str) -> float | None:
    m = re.match(r"^([0-9.]+)\s*([bBmM])$", size.strip())
    if not m:
        return None
    val = float(m.group(1))
    return round(val / 1000.0, 3) if m.group(2).lower() == "m" else val


def _min_gpu_ram(params_b: float | None) -> int:
    if params_b is None:
        return 4
    return max(4, int(round(params_b * 1.2 + 2)))


# ---------------------------------------------------------------------------
# Curated family specs. Each family expands sizes x variants into entries.
# ---------------------------------------------------------------------------

FAMILIES: list[dict] = [
    # ---------------- General LLM ----------------
    dict(family="Qwen2.5", publisher="Qwen", category="llm", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["0.5B", "1.5B", "3B", "7B", "14B", "32B", "72B"],
         variants=[dict(suffix="", caps=["completion"], ollama_suffix=""),
                   dict(suffix="-Instruct", caps=["chat", "tools", "json-mode"], ollama_suffix="")],
         hf="Qwen/Qwen2.5-{size}{suffix}", gguf="Qwen/Qwen2.5-{size}{suffix}-GGUF",
         ollama="qwen2.5:{size_ollama}{ollama_suffix}"),
    dict(family="Qwen2.5-Coder", publisher="Qwen", category="code", license="apache-2.0", context=32768,
         languages=["en", "multilingual"],
         sizes=["0.5B", "1.5B", "3B", "7B", "14B", "32B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "code", "tools", "fill-in-middle"], ollama_suffix="")],
         hf="Qwen/Qwen2.5-Coder-{size}{suffix}", gguf="Qwen/Qwen2.5-Coder-{size}{suffix}-GGUF",
         ollama="qwen2.5-coder:{size_ollama}"),
    dict(family="Qwen2.5-Math", publisher="Qwen", category="reasoning", license="apache-2.0", context=4096,
         languages=["en", "zh"],
         sizes=["1.5B", "7B", "72B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "math", "reasoning"], ollama_suffix="")],
         hf="Qwen/Qwen2.5-Math-{size}{suffix}", gguf="Qwen/Qwen2.5-Math-{size}{suffix}-GGUF",
         ollama="qwen2.5-math:{size_ollama}"),
    dict(family="Qwen3", publisher="Qwen", category="llm", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["0.6B", "1.7B", "4B", "8B", "14B", "32B", "30B-A3B", "235B-A22B"],
         variants=[dict(suffix="", caps=["chat", "tools", "json-mode", "hybrid-thinking"], ollama_suffix="")],
         hf="Qwen/Qwen3-{size}", gguf="Qwen/Qwen3-{size}-GGUF",
         ollama="qwen3:{size_ollama}"),
    dict(family="Qwen3-Thinking", publisher="Qwen", category="reasoning", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["4B", "8B", "14B", "32B", "30B-A3B", "235B-A22B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math"], ollama_suffix="")],
         hf="Qwen/Qwen3-{size}-Thinking", gguf="Qwen/Qwen3-{size}-Thinking-GGUF",
         ollama="qwen3:{size_ollama}-thinking"),
    dict(family="Llama-3.1", publisher="Meta", category="llm", license="llama3.1", context=131072,
         languages=["en", "multilingual"],
         sizes=["8B", "70B", "405B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "tools", "json-mode"], ollama_suffix="")],
         hf="meta-llama/Llama-3.1-{size}{suffix}", gguf="bartowski/Meta-Llama-3.1-{size}{suffix}-GGUF",
         ollama="llama3.1:{size_ollama}"),
    dict(family="Llama-3.2", publisher="Meta", category="llm", license="llama3.2", context=131072,
         languages=["en", "multilingual"],
         sizes=["1B", "3B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "tools"], ollama_suffix="")],
         hf="meta-llama/Llama-3.2-{size}{suffix}", gguf="bartowski/Llama-3.2-{size}{suffix}-GGUF",
         ollama="llama3.2:{size_ollama}"),
    dict(family="Gemma-2", publisher="Google", category="llm", license="gemma", context=8192,
         languages=["en", "multilingual"],
         sizes=["2B", "9B", "27B"],
         variants=[dict(suffix="-it", caps=["chat"], ollama_suffix="")],
         hf="google/gemma-2-{size}{suffix}", gguf="bartowski/gemma-2-{size}{suffix}-GGUF",
         ollama="gemma2:{size_ollama}"),
    dict(family="Gemma-3", publisher="Google", category="llm", license="gemma", context=131072,
         languages=["en", "multilingual"],
         sizes=["1B", "4B", "12B", "27B"],
         variants=[dict(suffix="-it", caps=["chat", "multilingual"], ollama_suffix="")],
         hf="google/gemma-3-{size}{suffix}", gguf="google/gemma-3-{size}{suffix}-GGUF",
         ollama="gemma3:{size_ollama}"),
    dict(family="Phi-3", publisher="Microsoft", category="llm", license="mit", context=131072,
         languages=["en"],
         sizes=["3.8B", "7B", "14B"],
         variants=[dict(suffix="-instruct", caps=["chat", "json-mode"], ollama_suffix="")],
         hf="microsoft/Phi-3-{size_fam}{suffix}", gguf="bartowski/Phi-3-{size_fam}{suffix}-GGUF",
         ollama="phi3:{size_ollama}", size_fam_map={"3.8B": "mini", "7B": "small", "14B": "medium"}),
    dict(family="Phi-4", publisher="Microsoft", category="llm", license="mit", context=16384,
         languages=["en"],
         sizes=["14B", "3.8B"],
         variants=[dict(suffix="-instruct", caps=["chat", "reasoning"], ollama_suffix="")],
         hf="microsoft/Phi-4-{size_fam}{suffix}", gguf="bartowski/Phi-4-{size_fam}{suffix}-GGUF",
         ollama="phi4:{size_ollama}", size_fam_map={"14B": "", "3.8B": "-mini"}),
    dict(family="Mistral", publisher="Mistral AI", category="llm", license="apache-2.0", context=32768,
         languages=["en", "multilingual"],
         sizes=["7B", "12B", "24B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "tools"], ollama_suffix="")],
         hf="mistralai/Mistral-{size_fam}{suffix}", gguf="bartowski/Mistral-{size_fam}{suffix}-GGUF",
         ollama="mistral:{size_ollama}", size_fam_map={"7B": "-7B-v0.3", "12B": "-Nemo", "24B": "-Small-3.2-24B-Instruct"}),
    dict(family="Mixtral", publisher="Mistral AI", category="llm", license="apache-2.0", context=65536,
         languages=["en", "multilingual"],
         sizes=["8x7B", "8x22B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "tools"], ollama_suffix="")],
         hf="mistralai/Mixtral-{size}{suffix}", gguf="bartowski/Mixtral-{size}{suffix}-GGUF",
         ollama="mixtral:{size_ollama}"),
    dict(family="OLMo-2", publisher="AI2", category="llm", license="apache-2.0", context=4096,
         languages=["en"],
         sizes=["7B", "13B", "32B"],
         variants=[dict(suffix="-Instruct", caps=["chat"], ollama_suffix="")],
         hf="allenai/OLMo-2-{size_fam}{suffix}", gguf="bartowski/OLMo-2-{size_fam}{suffix}-GGUF",
         ollama="olmo2:{size_ollama}", size_fam_map={"7B": "-1124", "13B": "-1124", "32B": "-0325"}),
    dict(family="Falcon3", publisher="TII", category="llm", license="falcon", context=32768,
         languages=["en", "multilingual"],
         sizes=["1B", "3B", "7B", "10B"],
         variants=[dict(suffix="-Instruct", caps=["chat"], ollama_suffix="")],
         hf="tiiuae/Falcon3-{size}{suffix}", gguf="bartowski/Falcon3-{size}{suffix}-GGUF",
         ollama="falcon3:{size_ollama}"),
    dict(family="Yi-1.5", publisher="01.AI", category="llm", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["6B", "9B", "34B"],
         variants=[dict(suffix="-Chat", caps=["chat"], ollama_suffix="")],
         hf="01-ai/Yi-1.5-{size}{suffix}", gguf="bartowski/Yi-1.5-{size}{suffix}-GGUF",
         ollama="yi1.5:{size_ollama}"),
    dict(family="GLM-4", publisher="Zhipu AI", category="llm", license="apache-2.0", context=131072,
         languages=["en", "zh"],
         sizes=["9B", "32B"],
         variants=[dict(suffix="-Chat", caps=["chat", "tools"], ollama_suffix="")],
         hf="THUDM/GLM-4-{size}{suffix}", gguf="bartowski/GLM-4-{size}{suffix}-GGUF",
         ollama="glm4:{size_ollama}"),
    dict(family="InternLM2.5", publisher="Shanghai AI Lab", category="llm", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["1.8B", "7B", "20B"],
         variants=[dict(suffix="-Chat", caps=["chat", "tools"], ollama_suffix="")],
         hf="internlm/internlm2_5-{size_fam}{suffix}", gguf="bartowski/internlm2_5-{size_fam}{suffix}-GGUF",
         ollama="internlm2:{size_ollama}", size_fam_map={"1.8B": "-1_8b", "7B": "-7b", "20B": "-20b"}),
    dict(family="Command-R", publisher="Cohere", category="llm", license="cc-by-nc-4.0", context=131072,
         languages=["en", "multilingual"],
         sizes=["7B", "35B", "104B"],
         variants=[dict(suffix="", caps=["chat", "tools", "rag"], ollama_suffix="")],
         hf="CohereForAI/c4ai-command-r{size_fam}", gguf="bartowski/c4ai-command-r{size_fam}-GGUF",
         ollama="command-r:{size_ollama}", size_fam_map={"7B": "-7b", "35B": "-v01", "104B": "-plus-v01"}),
    dict(family="Granite-3", publisher="IBM", category="llm", license="apache-2.0", context=131072,
         languages=["en", "multilingual"],
         sizes=["2B", "8B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "tools"], ollama_suffix="")],
         hf="ibm-granite/granite-3.3-{size}{suffix}", gguf="bartowski/granite-3.3-{size}{suffix}-GGUF",
         ollama="granite3.3:{size_ollama}"),
    dict(family="SmolLM2", publisher="Hugging Face", category="llm", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["135M", "360M", "1.7B"],
         variants=[dict(suffix="-Instruct", caps=["chat"], ollama_suffix="")],
         hf="HuggingFaceTB/SmolLM2-{size}{suffix}", gguf="HuggingFaceTB/SmolLM2-{size}{suffix}-GGUF",
         ollama="smollm2:{size_ollama}"),
    dict(family="SmolLM3", publisher="Hugging Face", category="llm", license="apache-2.0", context=131072,
         languages=["en", "multilingual"],
         sizes=["3B"],
         variants=[dict(suffix="", caps=["chat", "hybrid-thinking", "multilingual"], ollama_suffix="")],
         hf="HuggingFaceTB/SmolLM3-3B", gguf="HuggingFaceTB/SmolLM3-3B-GGUF",
         ollama="smollm3:3b"),
    # ---------------- Code ----------------
    dict(family="StarCoder2", publisher="BigCode", category="code", license="bigcode-openrail-m", context=16384,
         languages=["multilingual-code"],
         sizes=["3B", "7B", "15B"],
         variants=[dict(suffix="", caps=["code", "fill-in-middle"], ollama_suffix="")],
         hf="bigcode/starcoder2-{size}", gguf="bartowski/starcoder2-{size}-GGUF",
         ollama="starcoder2:{size_ollama}"),
    dict(family="DeepSeek-Coder-V2", publisher="DeepSeek", category="code", license="deepseek", context=131072,
         languages=["en", "zh", "multilingual-code"],
         sizes=["16B", "236B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "code", "tools"], ollama_suffix="")],
         hf="deepseek-ai/DeepSeek-Coder-V2-{size_fam}{suffix}", gguf="bartowski/DeepSeek-Coder-V2-{size_fam}{suffix}-GGUF",
         ollama="deepseek-coder-v2:{size_ollama}", size_fam_map={"16B": "-Lite", "236B": ""}),
    dict(family="Codestral", publisher="Mistral AI", category="code", license="apache-2.0", context=32768,
         languages=["multilingual-code"],
         sizes=["22B", "25B"],
         variants=[dict(suffix="", caps=["code", "fill-in-middle", "tools"], ollama_suffix="")],
         hf="mistralai/Codestral-{size_fam}", gguf="bartowski/Codestral-{size_fam}-GGUF",
         ollama="codestral:{size_ollama}", size_fam_map={"22B": "-22B-v0.1", "25B": "-2501"}),
    dict(family="CodeGemma", publisher="Google", category="code", license="gemma", context=8192,
         languages=["en", "multilingual-code"],
         sizes=["2B", "7B"],
         variants=[dict(suffix="-it", caps=["code", "fill-in-middle"], ollama_suffix="")],
         hf="google/codegemma-{size}{suffix}", gguf="bartowski/codegemma-{size}{suffix}-GGUF",
         ollama="codegemma:{size_ollama}"),
    dict(family="OpenCoder", publisher="OpenCoder", category="code", license="apache-2.0", context=16384,
         languages=["en", "multilingual-code"],
         sizes=["1.5B", "8B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "code"], ollama_suffix="")],
         hf="infly/OpenCoder-{size}{suffix}", gguf="bartowski/OpenCoder-{size}{suffix}-GGUF",
         ollama="opencoder:{size_ollama}"),
    dict(family="Devstral", publisher="Mistral AI", category="code", license="apache-2.0", context=131072,
         languages=["multilingual-code"],
         sizes=["24B"],
         variants=[dict(suffix="-Instruct", caps=["code", "agent", "tools"], ollama_suffix="")],
         hf="mistralai/Devstral-Small-2505", gguf="bartowski/Devstral-Small-2505-GGUF",
         ollama="devstral:24b"),
    dict(family="WizardCoder", publisher="WizardLM", category="code", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["1B", "3B", "7B", "15B"],
         variants=[dict(suffix="-V1.0", caps=["chat", "code"], ollama_suffix="")],
         hf="WizardLM/WizardCoder-{size_fam}{suffix}", gguf="bartowski/WizardCoder-{size_fam}{suffix}-GGUF",
         ollama="wizardcoder:{size_ollama}", size_fam_map={"1B": "-Python-", "3B": "-Python-", "7B": "-Python-", "15B": "-Python-"}),
    # ---------------- Reasoning ----------------
    dict(family="DeepSeek-R1", publisher="DeepSeek", category="reasoning", license="mit", context=65536,
         languages=["en", "zh", "multilingual"],
         sizes=["671B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math", "code"], ollama_suffix="")],
         hf="deepseek-ai/DeepSeek-R1", gguf="bartowski/DeepSeek-R1-GGUF",
         ollama="deepseek-r1:671b"),
    dict(family="DeepSeek-R1-Distill-Qwen", publisher="DeepSeek", category="reasoning", license="mit", context=65536,
         languages=["en", "zh"],
         sizes=["1.5B", "7B", "14B", "32B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math"], ollama_suffix="")],
         hf="deepseek-ai/DeepSeek-R1-Distill-Qwen-{size}", gguf="bartowski/DeepSeek-R1-Distill-Qwen-{size}-GGUF",
         ollama="deepseek-r1:{size_ollama}"),
    dict(family="DeepSeek-R1-Distill-Llama", publisher="DeepSeek", category="reasoning", license="mit", context=65536,
         languages=["en"],
         sizes=["8B", "70B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math"], ollama_suffix="")],
         hf="deepseek-ai/DeepSeek-R1-Distill-Llama-{size}", gguf="bartowski/DeepSeek-R1-Distill-Llama-{size}-GGUF",
         ollama="deepseek-r1:{size_ollama}"),
    dict(family="Llama-Nemotron", publisher="NVIDIA", category="reasoning", license="nvidia-open-model", context=131072,
         languages=["en", "multilingual"],
         sizes=["8B", "49B", "253B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "reasoning", "tools", "reasoning-modes"], ollama_suffix="")],
         hf="nvidia/Llama-3.3-Nemotron-{size_fam}{suffix}", gguf="bartowski/Llama-3.3-Nemotron-{size_fam}{suffix}-GGUF",
         ollama="llama3.3-nemotron:{size_ollama}", size_fam_map={"8B": "-Nano", "49B": "-Super", "253B": "-Ultra"}),
    dict(family="OpenThinker", publisher="OpenThoughts", category="reasoning", license="apache-2.0", context=65536,
         languages=["en"],
         sizes=["7B", "32B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math"], ollama_suffix="")],
         hf="open-thoughts/OpenThinker-{size}", gguf="bartowski/OpenThinker-{size}-GGUF",
         ollama="openthinker:{size_ollama}"),
    dict(family="Sky-T1", publisher="NovaSky", category="reasoning", license="apache-2.0", context=65536,
         languages=["en"],
         sizes=["7B", "32B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math", "code"], ollama_suffix="")],
         hf="NovaSky-AI/Sky-T1-{size_fam}", gguf="bartowski/Sky-T1-{size_fam}-GGUF",
         ollama="sky-t1:{size_ollama}", size_fam_map={"7B": "-7B-Preview", "32B": "-32B-Preview"}),
    dict(family="NuminaMath", publisher="Numina", category="reasoning", license="apache-2.0", context=4096,
         languages=["en"],
         sizes=["7B"],
         variants=[dict(suffix="-TIR", caps=["chat", "math", "reasoning"], ollama_suffix="")],
         hf="AI-MO/NuminaMath-7B-TIR", gguf="bartowski/NuminaMath-7B-TIR-GGUF",
         ollama="numinamath:7b"),
    dict(family="Phi-4-Reasoning", publisher="Microsoft", category="reasoning", license="mit", context=32768,
         languages=["en"],
         sizes=["14B"],
         variants=[dict(suffix="", caps=["chat", "reasoning", "math"], ollama_suffix="")],
         hf="microsoft/Phi-4-reasoning", gguf="bartowski/Phi-4-reasoning-GGUF",
         ollama="phi4-reasoning:14b"),
    # ---------------- Agent & tools ----------------
    dict(family="Hermes-3", publisher="NousResearch", category="agent", license="llama3.1", context=131072,
         languages=["en", "multilingual"],
         sizes=["8B", "70B", "405B"],
         variants=[dict(suffix="-Llama-3.1", caps=["chat", "tools", "json-mode", "structured-output"], ollama_suffix="")],
         hf="NousResearch/Hermes-3-Llama-3.1-{size}", gguf="bartowski/Hermes-3-Llama-3.1-{size}-GGUF",
         ollama="hermes3:{size_ollama}"),
    dict(family="xLAM-2", publisher="Salesforce", category="agent", license="cc-by-nc-4.0", context=131072,
         languages=["en", "multilingual"],
         sizes=["1B", "3B", "8B", "32B", "70B"],
         variants=[dict(suffix="-fc", caps=["chat", "tools", "function-calling"], ollama_suffix="")],
         hf="Salesforce/xLAM-2-{size_fam}{suffix}", gguf="bartowski/xLAM-2-{size_fam}{suffix}-GGUF",
         ollama="xlam:{size_ollama}", size_fam_map={"1B": "-1b", "3B": "-3b", "8B": "-8b", "32B": "-32b", "70B": "-70b"}),
    dict(family="ToolACE", publisher="ToolACE", category="agent", license="apache-2.0", context=32768,
         languages=["en"],
         sizes=["8B"],
         variants=[dict(suffix="", caps=["chat", "tools", "function-calling"], ollama_suffix="")],
         hf="Team-ACE/ToolACE-8B", gguf="bartowski/ToolACE-8B-GGUF",
         ollama="toolace:8b"),
    dict(family="FireFunction", publisher="Fireworks", category="agent", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["9B"],
         variants=[dict(suffix="-V2", caps=["chat", "tools", "function-calling"], ollama_suffix="")],
         hf="fireworks-ai/firefunction-v2", gguf="bartowski/firefunction-v2-GGUF",
         ollama="firefunction-v2:9b"),
    # ---------------- Vision & multimodal ----------------
    dict(family="Llama-3.2-Vision", publisher="Meta", category="vision", license="llama3.2", context=131072,
         languages=["en", "multilingual"],
         sizes=["11B", "90B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "vision", "image-qna"], ollama_suffix="")],
         hf="meta-llama/Llama-3.2-{size}{suffix}-Vision", gguf="bartowski/Llama-3.2-{size}{suffix}-Vision-GGUF",
         ollama="llama3.2-vision:{size_ollama}"),
    dict(family="Qwen2.5-VL", publisher="Qwen", category="vision", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["3B", "7B", "32B", "72B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "vision", "ocr", "video"], ollama_suffix="")],
         hf="Qwen/Qwen2.5-VL-{size}{suffix}", gguf="Qwen/Qwen2.5-VL-{size}{suffix}-GGUF",
         ollama="qwen2.5vl:{size_ollama}"),
    dict(family="Qwen2-VL", publisher="Qwen", category="vision", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["2B", "7B", "72B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "vision", "video"], ollama_suffix="")],
         hf="Qwen/Qwen2-VL-{size}{suffix}", gguf="Qwen/Qwen2-VL-{size}{suffix}-GGUF",
         ollama="qwen2-vl:{size_ollama}"),
    dict(family="InternVL2", publisher="Shanghai AI Lab", category="vision", license="apache-2.0", context=8192,
         languages=["en", "zh", "multilingual"],
         sizes=["1B", "2B", "4B", "8B", "26B", "40B", "76B"],
         variants=[dict(suffix="", caps=["chat", "vision", "ocr"], ollama_suffix="")],
         hf="OpenGVLab/InternVL2-{size}", gguf="bartowski/InternVL2-{size}-GGUF",
         ollama="internvl2:{size_ollama}"),
    dict(family="Pixtral", publisher="Mistral AI", category="vision", license="apache-2.0", context=131072,
         languages=["en", "multilingual"],
         sizes=["12B", "124B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "vision"], ollama_suffix="")],
         hf="mistralai/Pixtral-{size_fam}{suffix}", gguf="bartowski/Pixtral-{size_fam}{suffix}-GGUF",
         ollama="pixtral:{size_ollama}", size_fam_map={"12B": "-12B-2409", "124B": "-Large-2411"}),
    dict(family="LLaVA-1.6", publisher="LLaVA", category="vision", license="apache-2.0", context=4096,
         languages=["en"],
         sizes=["7B", "13B", "34B"],
         variants=[dict(suffix="", caps=["chat", "vision"], ollama_suffix="")],
         hf="llava-hf/llava-v1.6-{size_fam}{suffix}-hf", gguf="bartowski/llava-v1.6-{size_fam}-GGUF",
         ollama="llava:{size_ollama}", size_fam_map={"7B": "mistral-7b", "13B": "vicuna-13b", "34B": "34b"}),
    dict(family="Molmo", publisher="AI2", category="vision", license="apache-2.0", context=4096,
         languages=["en"],
         sizes=["7B", "72B"],
         variants=[dict(suffix="-D", caps=["chat", "vision", "pointing"], ollama_suffix="")],
         hf="allenai/Molmo-7B-D-0924", gguf="bartowski/Molmo-7B-D-0924-GGUF",
         ollama="molmo:7b-d"),
    dict(family="Florence-2", publisher="Microsoft", category="vision", license="mit", context=4096,
         languages=["en"],
         sizes=["230M", "770M"],
         variants=[dict(suffix="", caps=["vision", "ocr", "captioning", "detection"], ollama_suffix="")],
         hf="microsoft/Florence-2-{size_fam}-ft", gguf="",
         ollama="florence2:{size_ollama}", size_fam_map={"230M": "base", "770M": "large"}),
    dict(family="Moondream2", publisher="vikhyatk", category="vision", license="apache-2.0", context=2048,
         languages=["en"],
         sizes=["2B"],
         variants=[dict(suffix="", caps=["chat", "vision", "detection"], ollama_suffix="")],
         hf="vikhyatk/moondream2", gguf="vikhyatk/moondream2-GGUF",
         ollama="moondream:2b"),
    dict(family="Gemma-3-Vision", publisher="Google", category="vision", license="gemma", context=131072,
         languages=["en", "multilingual"],
         sizes=["4B", "12B", "27B"],
         variants=[dict(suffix="-it", caps=["chat", "vision"], ollama_suffix="")],
         hf="google/gemma-3-{size}{suffix}", gguf="google/gemma-3-{size}{suffix}-GGUF",
         ollama="gemma3:{size_ollama}"),
    dict(family="Qwen2.5-Omni", publisher="Qwen", category="multimodal", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["3B", "7B"],
         variants=[dict(suffix="", caps=["chat", "vision", "audio", "tts"], ollama_suffix="")],
         hf="Qwen/Qwen2.5-Omni-{size}", gguf="Qwen/Qwen2.5-Omni-{size}-GGUF",
         ollama="qwen2.5-omni:{size_ollama}"),
    dict(family="Qwen2-Audio", publisher="Qwen", category="multimodal", license="apache-2.0", context=32768,
         languages=["en", "zh", "multilingual"],
         sizes=["7B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "audio", "asr"], ollama_suffix="")],
         hf="Qwen/Qwen2-Audio-7B-Instruct", gguf="Qwen/Qwen2-Audio-7B-Instruct-GGUF",
         ollama="qwen2-audio:7b"),
    dict(family="Ultravox", publisher="fixie-ai", category="multimodal", license="mit", context=8192,
         languages=["en"],
         sizes=["8B", "70B"],
         variants=[dict(suffix="", caps=["chat", "audio", "voice"], ollama_suffix="")],
         hf="fixie-ai/ultravox-v0_5-{size_fam}", gguf="bartowski/ultravox-v0_5-{size_fam}-GGUF",
         ollama="ultravox:{size_ollama}", size_fam_map={"8B": "llama-3_1-8b", "70B": "llama-3_3-70b"}),
    dict(family="Gemma-3n", publisher="Google", category="multimodal", license="gemma", context=32768,
         languages=["en", "multilingual"],
         sizes=["E2B", "E4B"],
         variants=[dict(suffix="", caps=["chat", "vision", "audio"], ollama_suffix="")],
         hf="google/gemma-3n-{size}-it", gguf="google/gemma-3n-{size}-it-GGUF",
         ollama="gemma3n:{size_ollama}"),
    dict(family="MiniCPM-o", publisher="OpenBMB", category="multimodal", license="apache-2.0", context=8192,
         languages=["en", "zh"],
         sizes=["8B"],
         variants=[dict(suffix="", caps=["chat", "vision", "audio", "tts"], ollama_suffix="")],
         hf="openbmb/MiniCPM-o-2_6", gguf="openbmb/MiniCPM-o-2_6-GGUF",
         ollama="minicpm-v:8b"),
    # ---------------- Embedding ----------------
    dict(family="BGE", publisher="BAAI", category="embedding", license="mit", context=512,
         languages=["en", "zh", "multilingual"],
         sizes=["Small", "Base", "Large"],
         variants=[dict(suffix="-en-v1.5", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="BAAI/bge-{size_fam}-en-v1.5", gguf="",
         ollama="bge-{size_ollama}:latest", size_fam_map={"Small": "small", "Base": "base", "Large": "large"}),
    dict(family="BGE-M3", publisher="BAAI", category="embedding", license="mit", context=8192,
         languages=["multilingual"],
         sizes=["568M"],
         variants=[dict(suffix="", caps=["embedding", "retrieval", "long-context"], ollama_suffix="")],
         hf="BAAI/bge-m3", gguf="",
         ollama="bge-m3:latest"),
    dict(family="BGE-ZH", publisher="BAAI", category="embedding", license="mit", context=512,
         languages=["zh"],
         sizes=["Small", "Base", "Large"],
         variants=[dict(suffix="-zh-v1.5", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="BAAI/bge-{size_fam}-zh-v1.5", gguf="",
         ollama="bge-{size_ollama}-zh:latest", size_fam_map={"Small": "small", "Base": "base", "Large": "large"}),
    dict(family="E5", publisher="Intfloat", category="embedding", license="mit", context=512,
         languages=["en", "multilingual"],
         sizes=["Small", "Base", "Large", "Mistral-7B"],
         variants=[dict(suffix="-v2", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="intfloat/e5-{size_fam}-v2", gguf="",
         ollama="e5:{size_ollama}", size_fam_map={"Small": "small", "Base": "base", "Large": "large", "Mistral-7B": "mistral-7b"}),
    dict(family="GTE", publisher="Alibaba", category="embedding", license="apache-2.0", context=8192,
         languages=["en", "zh", "multilingual"],
         sizes=["0.5B", "1.5B", "7B"],
         variants=[dict(suffix="-instruct", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="Alibaba-NLP/gte-Qwen2-{size_fam}-instruct", gguf="",
         ollama="gte-qwen2:{size_ollama}", size_fam_map={"0.5B": "0.5b", "1.5B": "1.5b", "7B": "7b"}),
    dict(family="Snowflake-Arctic-Embed", publisher="Snowflake", category="embedding", license="apache-2.0", context=512,
         languages=["en"],
         sizes=["XS", "S", "M", "L"],
         variants=[dict(suffix="", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="Snowflake/snowflake-arctic-embed-{size_fam}", gguf="",
         ollama="snowflake-arctic-embed:{size_ollama}", size_fam_map={"XS": "xs", "S": "s", "M": "m", "L": "l"}),
    dict(family="Nomic-Embed", publisher="Nomic AI", category="embedding", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["137M", "137M-v1.5"],
         variants=[dict(suffix="", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="nomic-ai/nomic-embed-text-{size_fam}", gguf="nomic-ai/nomic-embed-text-{size_fam}-GGUF",
         ollama="nomic-embed-text:latest", size_fam_map={"137M": "v1", "137M-v1.5": "v1.5"}),
    dict(family="Qwen3-Embedding", publisher="Qwen", category="embedding", license="apache-2.0", context=32768,
         languages=["multilingual"],
         sizes=["0.6B", "4B", "8B"],
         variants=[dict(suffix="", caps=["embedding", "retrieval", "long-context"], ollama_suffix="")],
         hf="Qwen/Qwen3-Embedding-{size}", gguf="Qwen/Qwen3-Embedding-{size}-GGUF",
         ollama="qwen3-embedding:{size_ollama}"),
    dict(family="Granite-Embedding", publisher="IBM", category="embedding", license="apache-2.0", context=512,
         languages=["en", "multilingual"],
         sizes=["30M", "78M", "125M", "278M"],
         variants=[dict(suffix="", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="ibm-granite/granite-embedding-{size_fam}", gguf="",
         ollama="granite-embedding:{size_ollama}", size_fam_map={"30M": "30m", "78M": "78m", "125M": "125m", "278M": "278m"}),
    dict(family="Jina-Embeddings-v3", publisher="Jina AI", category="embedding", license="cc-by-nc-4.0", context=8192,
         languages=["multilingual"],
         sizes=["572M"],
         variants=[dict(suffix="", caps=["embedding", "retrieval", "long-context", "task-adapters"], ollama_suffix="")],
         hf="jinaai/jina-embeddings-v3", gguf="",
         ollama="jina-embeddings-v3:latest"),
    dict(family="MxBai-Embed", publisher="mixedbread-ai", category="embedding", license="apache-2.0", context=512,
         languages=["en"],
         sizes=["335M"],
         variants=[dict(suffix="", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="mixedbread-ai/mxbai-embed-large-v1", gguf="mixedbread-ai/mxbai-embed-large-v1-GGUF",
         ollama="mxbai-embed-large:latest"),
    dict(family="Stella", publisher="dunzhang", category="embedding", license="apache-2.0", context=8192,
         languages=["en", "multilingual"],
         sizes=["400M", "1.5B"],
         variants=[dict(suffix="-en-v5", caps=["embedding", "retrieval"], ollama_suffix="")],
         hf="dunzhang/stella_en_{size_fam}_v5", gguf="",
         ollama="stella:{size_ollama}", size_fam_map={"400M": "400m", "1.5B": "1.5b"}),
    # ---------------- Rerank ----------------
    dict(family="BGE-Reranker", publisher="BAAI", category="rerank", license="mit", context=512,
         languages=["en", "zh", "multilingual"],
         sizes=["Base", "Large", "M3"],
         variants=[dict(suffix="", caps=["rerank", "retrieval"], ollama_suffix="")],
         hf="BAAI/bge-reranker-{size_fam}", gguf="",
         ollama="bge-reranker:{size_ollama}", size_fam_map={"Base": "base", "Large": "large", "M3": "m3"}),
    dict(family="GTE-Reranker", publisher="Alibaba", category="rerank", license="apache-2.0", context=8192,
         languages=["en", "zh", "multilingual"],
         sizes=["Base"],
         variants=[dict(suffix="", caps=["rerank", "retrieval"], ollama_suffix="")],
         hf="Alibaba-NLP/gte-multilingual-reranker-base", gguf="",
         ollama="gte-rerank:latest"),
    dict(family="Jina-Reranker-v2", publisher="Jina AI", category="rerank", license="cc-by-nc-4.0", context=8192,
         languages=["multilingual"],
         sizes=["Base"],
         variants=[dict(suffix="", caps=["rerank", "retrieval"], ollama_suffix="")],
         hf="jinaai/jina-reranker-v2-base-multilingual", gguf="",
         ollama="jina-reranker-v2:latest"),
    dict(family="Qwen3-Reranker", publisher="Qwen", category="rerank", license="apache-2.0", context=32768,
         languages=["multilingual"],
         sizes=["0.6B", "4B", "8B"],
         variants=[dict(suffix="", caps=["rerank", "retrieval", "long-context"], ollama_suffix="")],
         hf="Qwen/Qwen3-Reranker-{size}", gguf="Qwen/Qwen3-Reranker-{size}-GGUF",
         ollama="qwen3-reranker:{size_ollama}"),
    dict(family="RankGemma", publisher="Google", category="rerank", license="gemma", context=8192,
         languages=["en", "multilingual"],
         sizes=["27B"],
         variants=[dict(suffix="", caps=["rerank", "retrieval"], ollama_suffix="")],
         hf="google/rankgemma-27b-mcs", gguf="",
         ollama="rankgemma:27b"),
    # ---------------- ASR ----------------
    dict(family="Whisper", publisher="OpenAI", category="asr", license="apache-2.0", context=448,
         languages=["multilingual"],
         sizes=["Tiny", "Base", "Small", "Medium", "Large-v3", "Turbo"],
         variants=[dict(suffix="", caps=["asr", "translation", "timestamps"], ollama_suffix="")],
         hf="openai/whisper-{size_fam}", gguf="",
         ollama="whisper:{size_ollama}", size_fam_map={"Tiny": "tiny", "Base": "base", "Small": "small", "Medium": "medium", "Large-v3": "large-v3", "Turbo": "turbo"}),
    dict(family="Distil-Whisper", publisher="Hugging Face", category="asr", license="apache-2.0", context=448,
         languages=["en", "multilingual"],
         sizes=["Small", "Large-v3"],
         variants=[dict(suffix="", caps=["asr", "timestamps"], ollama_suffix="")],
         hf="distil-whisper/distil-{size_fam}", gguf="",
         ollama="distil-whisper:{size_ollama}", size_fam_map={"Small": "small.en", "Large-v3": "large-v3"}),
    dict(family="Canary", publisher="NVIDIA", category="asr", license="cc-by-4.0", context=448,
         languages=["en", "de", "es", "fr"],
         sizes=["1B"],
         variants=[dict(suffix="", caps=["asr", "translation", "timestamps"], ollama_suffix="")],
         hf="nvidia/canary-1b", gguf="",
         ollama="canary:1b"),
    dict(family="Parakeet", publisher="NVIDIA", category="asr", license="cc-by-4.0", context=448,
         languages=["en"],
         sizes=["600M"],
         variants=[dict(suffix="-ctc", caps=["asr", "timestamps"], ollama_suffix="")],
         hf="nvidia/parakeet-tdt_ctc-0.6b-ctc", gguf="",
         ollama="parakeet:600m"),
    # ---------------- TTS ----------------
    dict(family="Kokoro", publisher="hexgrad", category="tts", license="apache-2.0", context=512,
         languages=["en", "ja", "zh"],
         sizes=["82M"],
         variants=[dict(suffix="", caps=["tts", "voice-cloning-lite"], ollama_suffix="")],
         hf="hexgrad/Kokoro-82M", gguf="hexgrad/Kokoro-82M-v1.1-GGUF",
         ollama="kokoro:82m"),
    dict(family="Bark", publisher="Suno", category="tts", license="cc-by-nc-4.0", context=512,
         languages=["en", "multilingual"],
         sizes=["1.2B"],
         variants=[dict(suffix="", caps=["tts", "sound-effects"], ollama_suffix="")],
         hf="suno/bark", gguf="",
         ollama="bark:1.2b"),
    dict(family="XTTS-v2", publisher="Coqui", category="tts", license="cpml", context=512,
         languages=["en", "vi", "multilingual"],
         sizes=["467M"],
         variants=[dict(suffix="", caps=["tts", "voice-cloning"], ollama_suffix="")],
         hf="coqui/XTTS-v2", gguf="",
         ollama="xtts:467m"),
    dict(family="F5-TTS", publisher="SWivid", category="tts", license="cc-by-nc-4.0", context=512,
         languages=["en", "zh"],
         sizes=["335M"],
         variants=[dict(suffix="", caps=["tts", "voice-cloning"], ollama_suffix="")],
         hf="SWivid/F5-TTS", gguf="",
         ollama="f5-tts:335m"),
    dict(family="StyleTTS2", publisher="yl4579", category="tts", license="mit", context=512,
         languages=["en"],
         sizes=["250M"],
         variants=[dict(suffix="", caps=["tts", "voice-cloning"], ollama_suffix="")],
         hf="yl4579/StyleTTS2", gguf="",
         ollama="styletts2:250m"),
    dict(family="MMS-TTS", publisher="Facebook", category="tts", license="cc-by-nc-4.0", context=512,
         languages=["en", "vi", "multilingual"],
         sizes=["120M"],
         variants=[dict(suffix="", caps=["tts", "multilingual"], ollama_suffix="")],
         hf="facebook/mms-tts-{lang}", gguf="",
         ollama="mms-tts:{lang}", lang_variants=["eng", "vie", "fra", "deu", "spa"]),
    dict(family="Parler-TTS", publisher="huggingface", category="tts", license="apache-2.0", context=512,
         languages=["en"],
         sizes=["880M", "2.2B"],
         variants=[dict(suffix="", caps=["tts", "voice-description"], ollama_suffix="")],
         hf="parler-tts/parler-tts-{size_fam}", gguf="",
         ollama="parler-tts:{size_ollama}", size_fam_map={"880M": "mini-v1", "2.2B": "large-v1"}),
    # ---------------- Safety ----------------
    dict(family="Llama-Guard-3", publisher="Meta", category="safety", license="llama3.1", context=8192,
         languages=["en", "multilingual"],
         sizes=["1B", "8B"],
         variants=[dict(suffix="", caps=["moderation", "safety-classifier"], ollama_suffix="")],
         hf="meta-llama/Llama-Guard-3-{size}", gguf="bartowski/Llama-Guard-3-{size}-GGUF",
         ollama="llama-guard3:{size_ollama}"),
    dict(family="ShieldGemma", publisher="Google", category="safety", license="gemma", context=8192,
         languages=["en"],
         sizes=["2B", "9B", "27B"],
         variants=[dict(suffix="-it", caps=["moderation", "safety-classifier"], ollama_suffix="")],
         hf="google/shieldgemma-{size}{suffix}", gguf="bartowski/shieldgemma-{size}{suffix}-GGUF",
         ollama="shieldgemma:{size_ollama}"),
    dict(family="Granite-Guardian", publisher="IBM", category="safety", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["2B", "8B"],
         variants=[dict(suffix="", caps=["moderation", "safety-classifier", "rag-guard"], ollama_suffix="")],
         hf="ibm-granite/granite-guardian-{size_fam}", gguf="",
         ollama="granite-guardian:{size_ollama}", size_fam_map={"2B": "h1-r2", "8B": "h1-r2-8b"}),
    dict(family="WildGuard", publisher="AI2", category="safety", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["7B"],
         variants=[dict(suffix="", caps=["moderation", "safety-classifier"], ollama_suffix="")],
         hf="allenai/wildguard", gguf="bartowski/wildguard-GGUF",
         ollama="wildguard:7b"),
    dict(family="Prompt-Guard", publisher="Meta", category="safety", license="llama3.1", context=512,
         languages=["en"],
         sizes=["86M"],
         variants=[dict(suffix="", caps=["prompt-injection", "safety-classifier"], ollama_suffix="")],
         hf="meta-llama/Llama-Prompt-Guard-86M", gguf="",
         ollama="prompt-guard:86m"),
    # ---------------- Domain ----------------
    dict(family="Meditron", publisher="EPFL", category="domain", license="apache-2.0", context=4096,
         languages=["en"],
         sizes=["7B", "70B"],
         variants=[dict(suffix="", caps=["chat", "medical"], ollama_suffix="")],
         hf="epfl-llm/meditron-{size}", gguf="bartowski/meditron-{size}-GGUF",
         ollama="meditron:{size_ollama}"),
    dict(family="BioMistral", publisher="BioMistral", category="domain", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["7B"],
         variants=[dict(suffix="", caps=["chat", "medical"], ollama_suffix="")],
         hf="BioMistral/BioMistral-7B", gguf="bartowski/BioMistral-7B-GGUF",
         ollama="biomistral:7b"),
    dict(family="MedGemma", publisher="Google", category="domain", license="gemma", context=8192,
         languages=["en"],
         sizes=["4B", "27B"],
         variants=[dict(suffix="-it", caps=["chat", "medical", "vision"], ollama_suffix="")],
         hf="google/medgemma-{size}{suffix}", gguf="google/medgemma-{size}{suffix}-GGUF",
         ollama="medgemma:{size_ollama}"),
    dict(family="FinTral", publisher="FinTral", category="domain", license="apache-2.0", context=8192,
         languages=["en"],
         sizes=["7B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "finance"], ollama_suffix="")],
         hf="TheFinAI/FinTral-7B-Instruct", gguf="bartowski/FinTral-7B-Instruct-GGUF",
         ollama="fintral:7b"),
    dict(family="LexiLaw", publisher="LexiLaw", category="domain", license="apache-2.0", context=8192,
         languages=["zh"],
         sizes=["6B"],
         variants=[dict(suffix="", caps=["chat", "legal"], ollama_suffix="")],
         hf="LexiLaw/LexiLaw-6B", gguf="",
         ollama="lexilaw:6b"),
    dict(family="ChemLLM", publisher="OpenScience", category="domain", license="apache-2.0", context=4096,
         languages=["en", "zh"],
         sizes=["7B", "20B"],
         variants=[dict(suffix="", caps=["chat", "chemistry"], ollama_suffix="")],
         hf="OpenScience/ChemLLM-{size}", gguf="",
         ollama="chemllm:{size_ollama}"),
    dict(family="Galactica", publisher="Meta", category="domain", license="cc-by-sa-4.0", context=2048,
         languages=["en"],
         sizes=["6.7B", "30B", "120B"],
         variants=[dict(suffix="", caps=["completion", "science"], ollama_suffix="")],
         hf="facebook/galactica-{size}", gguf="",
         ollama="galactica:{size_ollama}"),
    # ---------------- Vietnamese NLP ----------------
    dict(family="PhoGPT", publisher="VinAI", category="vietnamese", license="apache-2.0", context=4096,
         languages=["vi", "en"],
         sizes=["4B", "7B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "vi", "json-mode"], ollama_suffix="")],
         hf="vinai/PhoGPT-{size_fam}{suffix}", gguf="vinai/PhoGPT-{size_fam}{suffix}-GGUF",
         ollama="phogpt:{size_ollama}", size_fam_map={"4B": "-4B-Context", "7B": "-7B"}),
    dict(family="ViT5", publisher="VinAI", category="vietnamese", license="apache-2.0", context=512,
         languages=["vi"],
         sizes=["Base", "Large"],
         variants=[dict(suffix="", caps=["summarization", "vi"], ollama_suffix="")],
         hf="vinai/vit5-{size_fam}", gguf="",
         ollama="vit5:{size_ollama}", size_fam_map={"Base": "base", "Large": "large"}),
    dict(family="BARTpho", publisher="VinAI", category="vietnamese", license="apache-2.0", context=512,
         languages=["vi"],
         sizes=["Syllable", "Word"],
         variants=[dict(suffix="", caps=["summarization", "vi"], ollama_suffix="")],
         hf="vinai/bartpho-{size_fam}", gguf="",
         ollama="bartpho:{size_ollama}", size_fam_map={"Syllable": "syllable", "Word": "word"}),
    dict(family="PhoBERT", publisher="VinAI", category="vietnamese", license="apache-2.0", context=256,
         languages=["vi"],
         sizes=["Base", "Large"],
         variants=[dict(suffix="", caps=["embedding", "classification", "vi"], ollama_suffix="")],
         hf="vinai/phobert-{size_fam}", gguf="",
         ollama="phobert:{size_ollama}", size_fam_map={"Base": "base", "Large": "large"}),
    dict(family="ViLLaMA", publisher="Vietnamese community", category="vietnamese", license="apache-2.0", context=4096,
         languages=["vi", "en"],
         sizes=["7B"],
         variants=[dict(suffix="-chat", caps=["chat", "vi"], ollama_suffix="")],
         hf="Viet-Mistral/ViMistral-7B-Instruct", gguf="Viet-Mistral/ViMistral-7B-Instruct-GGUF",
         ollama="vimistral:7b"),
    # ---------------- Additional families (breadth) ----------------
    dict(family="Zephyr", publisher="Hugging Face", category="llm", license="apache-2.0", context=8192,
         languages=["en", "multilingual"],
         sizes=["3B", "7B"],
         variants=[dict(suffix="-beta", caps=["chat"], ollama_suffix="")],
         hf="HuggingFaceH4/zephyr-{size_fam}{suffix}", gguf="bartowski/zephyr-{size_fam}{suffix}-GGUF",
         ollama="zephyr:{size_ollama}", size_fam_map={"3B": "3b", "7B": "7b"}),
    dict(family="Vicuna", publisher="LMSYS", category="llm", license="llama2", context=4096,
         languages=["en"],
         sizes=["7B", "13B"],
         variants=[dict(suffix="-v1.5", caps=["chat"], ollama_suffix="")],
         hf="lmsys/vicuna-{size}{suffix}", gguf="bartowski/vicuna-{size}{suffix}-GGUF",
         ollama="vicuna:{size_ollama}"),
    dict(family="Aya-Expanse", publisher="CohereForAI", category="llm", license="cc-by-nc-4.0", context=8192,
         languages=["multilingual"],
         sizes=["8B", "32B"],
         variants=[dict(suffix="", caps=["chat", "multilingual"], ollama_suffix="")],
         hf="CohereForAI/aya-expanse-{size}", gguf="bartowski/aya-expanse-{size}-GGUF",
         ollama="aya-expanse:{size_ollama}"),
    dict(family="Llama-2", publisher="Meta", category="llm", license="llama2", context=4096,
         languages=["en"],
         sizes=["7B", "13B", "70B"],
         variants=[dict(suffix="-chat", caps=["chat"], ollama_suffix="")],
         hf="meta-llama/Llama-2-{size}{suffix}-hf", gguf="bartowski/Llama-2-{size}{suffix}-GGUF",
         ollama="llama2:{size_ollama}"),
    dict(family="GLM-Z1", publisher="Zhipu AI", category="reasoning", license="apache-2.0", context=131072,
         languages=["en", "zh"],
         sizes=["9B", "32B"],
         variants=[dict(suffix="-0414", caps=["chat", "reasoning", "math"], ollama_suffix="")],
         hf="THUDM/GLM-Z1-{size}{suffix}", gguf="bartowski/GLM-Z1-{size}{suffix}-GGUF",
         ollama="glm-z1:{size_ollama}"),
    dict(family="Granite-Code", publisher="IBM", category="code", license="apache-2.0", context=8192,
         languages=["en", "multilingual-code"],
         sizes=["3B", "8B", "20B", "34B"],
         variants=[dict(suffix="-instruct-8k", caps=["chat", "code", "fill-in-middle"], ollama_suffix="")],
         hf="ibm-granite/granite-{size}-code-{suffix}", gguf="bartowski/granite-{size}-code-{suffix}-GGUF",
         ollama="granite-code:{size_ollama}"),
    dict(family="LLaVA-NeXT", publisher="LLaVA", category="vision", license="apache-2.0", context=4096,
         languages=["en"],
         sizes=["7B", "13B", "34B", "72B"],
         variants=[dict(suffix="", caps=["chat", "vision"], ollama_suffix="")],
         hf="llava-hf/llava-next-{size_fam}", gguf="bartowski/llava-next-{size_fam}-GGUF",
         ollama="llava-next:{size_ollama}", size_fam_map={"7B": "mistral-7b-hf", "13B": "vicuna-13b-hf", "34B": "34b-hf", "72B": "72b-hf"}),
    dict(family="DeepSeek-VL2", publisher="DeepSeek", category="vision", license="deepseek", context=4096,
         languages=["en", "zh"],
         sizes=["Tiny", "Small"],
         variants=[dict(suffix="", caps=["chat", "vision", "ocr"], ollama_suffix="")],
         hf="deepseek-ai/deepseek-vl2-{size_fam}", gguf="bartowski/deepseek-vl2-{size_fam}-GGUF",
         ollama="deepseek-vl2:{size_ollama}", size_fam_map={"Tiny": "tiny", "Small": "small"}),
    dict(family="EXAONE-3.5", publisher="LG AI Research", category="llm", license="exaone", context=32768,
         languages=["en", "ko", "multilingual"],
         sizes=["7.8B", "32B"],
         variants=[dict(suffix="-Instruct", caps=["chat", "tools"], ollama_suffix="")],
         hf="LGAI-EXAONE/EXAONE-3.5-{size}{suffix}", gguf="bartowski/EXAONE-3.5-{size}{suffix}-GGUF",
         ollama="exaone3.5:{size_ollama}"),
    dict(family="LFM2", publisher="Liquid AI", category="llm", license="apache-2.0", context=32768,
         languages=["en", "multilingual"],
         sizes=["1.2B", "2.6B"],
         variants=[dict(suffix="", caps=["chat", "tools"], ollama_suffix="")],
         hf="LiquidAI/LFM2-{size}", gguf="LiquidAI/LFM2-{size}-GGUF",
         ollama="lfm2:{size_ollama}"),
    dict(family="Orpheus-TTS", publisher="CanopyAI", category="tts", license="apache-2.0", context=512,
         languages=["en"],
         sizes=["3B"],
         variants=[dict(suffix="", caps=["tts", "voice-cloning", "emotive"], ollama_suffix="")],
         hf="canopyai/Orpheus-TTS-0.1-Fast", gguf="bartowski/Orpheus-TTS-0.1-Fast-GGUF",
         ollama="orpheus:3b"),
    dict(family="Fish-Speech", publisher="Fish Audio", category="tts", license="cc-by-nc-sa-4.0", context=512,
         languages=["en", "zh", "multilingual"],
         sizes=["1.5B"],
         variants=[dict(suffix="", caps=["tts", "voice-cloning"], ollama_suffix="")],
         hf="fishaudio/fish-speech-1.5", gguf="",
         ollama="fish-speech:1.5b"),
]

# Explicit one-off entries that do not fit the size x variant expansion.
EXPLICIT: list[dict] = [
    dict(slug="llama-3.3-70b-instruct", name="Llama 3.3 70B Instruct", family="Llama-3.3",
         publisher="Meta", category="llm", task="text-generation", params_b=70.6, context=131072,
         license="llama3.3", languages=["en", "multilingual"], hf_repo="meta-llama/Llama-3.3-70B-Instruct",
         gguf_repo="bartowski/Llama-3.3-70B-Instruct-GGUF", ollama_tag="llama3.3:70b",
         caps=["chat", "tools", "json-mode"]),
    dict(slug="openhermes-2.5-mistral-7b", name="OpenHermes 2.5 Mistral 7B", family="OpenHermes",
         publisher="Teknium", category="llm", task="text-generation", params_b=7.2, context=8192,
         license="apache-2.0", languages=["en", "multilingual"], hf_repo="teknium/OpenHermes-2.5-Mistral-7B",
         gguf_repo="bartowski/OpenHermes-2.5-Mistral-7B-GGUF", ollama_tag="openhermes2.5:7b",
         caps=["chat", "tools"]),
    dict(slug="neural-chat-7b-v3.3", name="Neural Chat 7B v3.3", family="NeuralChat",
         publisher="Intel", category="llm", task="text-generation", params_b=7.0, context=8192,
         license="apache-2.0", languages=["en"], hf_repo="Intel/neural-chat-7b-v3-3",
         gguf_repo="bartowski/neural-chat-7b-v3-3-GGUF", ollama_tag="neural-chat:7b",
         caps=["chat"]),
    dict(slug="minicpm3-4b", name="MiniCPM3 4B", family="MiniCPM3",
         publisher="OpenBMB", category="llm", task="text-generation", params_b=4.0, context=32768,
         license="apache-2.0", languages=["en", "zh"], hf_repo="openbmb/MiniCPM3-4B",
         gguf_repo="openbmb/MiniCPM3-4B-GGUF", ollama_tag="minicpm3:4b",
         caps=["chat", "tools", "reasoning"]),
    dict(slug="phi-4-multimodal", name="Phi-4 Multimodal", family="Phi-4",
         publisher="Microsoft", category="multimodal", task="multimodal", params_b=5.6, context=131072,
         license="mit", languages=["en", "multilingual"], hf_repo="microsoft/Phi-4-multimodal-instruct",
         gguf_repo="bartowski/Phi-4-multimodal-instruct-GGUF", ollama_tag="phi4-multimodal:5.6b",
         caps=["chat", "vision", "audio", "asr"]),
    dict(slug="command-a", name="Command A", family="Command-A",
         publisher="Cohere", category="llm", task="text-generation", params_b=111.0, context=256000,
         license="cc-by-nc-4.0", languages=["en", "multilingual"], hf_repo="CohereForAI/command-a-03-2025",
         gguf_repo="bartowski/command-a-03-2025-GGUF", ollama_tag="command-a:111b",
         caps=["chat", "tools", "rag", "multilingual"]),
    dict(slug="aegis-llama-3.1-8b", name="Aegis Llama 3.1 8B", family="Aegis",
         publisher="NVIDIA", category="safety", task="text-classification", params_b=8.0, context=8192,
         license="llama3.1", languages=["en"], hf_repo="nvidia/Aegis-Llama-3.1-8B",
         gguf_repo="bartowski/Aegis-Llama-3.1-8B-GGUF", ollama_tag="aegis:8b",
         caps=["moderation", "safety-classifier"]),
    dict(slug="llama-guard-2-7b", name="Llama Guard 2 7B", family="Llama-Guard",
         publisher="Meta", category="safety", task="text-classification", params_b=7.0, context=8192,
         license="llama3", languages=["en"], hf_repo="meta-llama/Meta-Llama-Guard-2-8B",
         gguf_repo="bartowski/Meta-Llama-Guard-2-8B-GGUF", ollama_tag="llama-guard2:8b",
         caps=["moderation", "safety-classifier"]),
    dict(slug="s1-32b", name="s1 32B Reasoning", family="s1",
         publisher="Stanford", category="reasoning", task="text-generation", params_b=32.0, context=32768,
         license="apache-2.0", languages=["en"], hf_repo="simplescaling/s1-32B",
         gguf_repo="bartowski/s1-32B-GGUF", ollama_tag="s1:32b",
         caps=["chat", "reasoning", "math"]),
    dict(slug="bespoke-stratos-32b", name="Bespoke Stratos 32B", family="Bespoke-Stratos",
         publisher="Bespoke Labs", category="reasoning", task="text-generation", params_b=32.0, context=32768,
         license="apache-2.0", languages=["en"], hf_repo="bespokelabs/Bespoke-Stratos-32B",
         gguf_repo="bartowski/Bespoke-Stratos-32B-GGUF", ollama_tag="stratos:32b",
         caps=["chat", "reasoning", "math"]),
    dict(slug="all-minilm-l6-v2", name="all-MiniLM-L6-v2", family="all-MiniLM",
         publisher="Sentence Transformers", category="embedding", task="feature-extraction",
         params_b=0.023, context=256, license="apache-2.0", languages=["en", "multilingual"],
         hf_repo="sentence-transformers/all-MiniLM-L6-v2", gguf_repo="",
         ollama_tag="all-minilm:latest", caps=["embedding", "retrieval"]),
    dict(slug="all-mpnet-base-v2", name="all-mpnet-base-v2", family="all-mpnet",
         publisher="Sentence Transformers", category="embedding", task="feature-extraction",
         params_b=0.109, context=384, license="apache-2.0", languages=["en", "multilingual"],
         hf_repo="sentence-transformers/all-mpnet-base-v2", gguf_repo="",
         ollama_tag="all-mpnet:latest", caps=["embedding", "retrieval"]),
    dict(slug="video-llama2-7b", name="VideoLLaMA2 7B", family="VideoLLaMA2",
         publisher="DAMO-NLP-SG", category="multimodal", task="video-text-to-text", params_b=7.0, context=4096,
         license="apache-2.0", languages=["en", "zh"], hf_repo="DAMO-NLP-SG/VideoLLaMA2-7B",
         gguf_repo="", ollama_tag="video-llama2:7b", caps=["chat", "vision", "video"]),
    dict(slug="aria-25b-moe", name="Aria 25B MoE", family="Aria",
         publisher="Rhymes AI", category="vision", task="image-text-to-text", params_b=25.3, context=65536,
         license="apache-2.0", languages=["en", "zh", "multilingual"], hf_repo="rhymes-ai/Aria",
         gguf_repo="bartowski/Aria-GGUF", ollama_tag="aria:25b",
         caps=["chat", "vision", "video", "long-context"]),
    dict(slug="qwen3-next-80b-a3b", name="Qwen3 Next 80B A3B", family="Qwen3-Next",
         publisher="Qwen", category="llm", task="text-generation", params_b=80.0, context=262144,
         license="apache-2.0", languages=["en", "zh", "multilingual"], hf_repo="Qwen/Qwen3-Next-80B-A3B-Instruct",
         gguf_repo="Qwen/Qwen3-Next-80B-A3B-Instruct-GGUF", ollama_tag="qwen3-next:80b",
         caps=["chat", "tools", "reasoning", "long-context"]),
    dict(slug="vinallama-7b-chat", name="VinaLLaMA 7B Chat", family="VinaLLaMA",
         publisher="VinAI", category="vietnamese", task="text-generation", params_b=7.0, context=4096,
         license="llama2", languages=["vi", "en"], hf_repo="vinai/VinaLLaMA-7b-chat",
         gguf_repo="bartowski/VinaLLaMA-7b-chat-GGUF", ollama_tag="vinallama:7b",
         caps=["chat", "vi"]),
    dict(slug="whisper-small-vietnamese", name="Whisper Small (Vietnamese fine-tuned)",
         family="Whisper", publisher="Community", category="asr", task="automatic-speech-recognition",
         params_b=244.0, context=448, license="apache-2.0", languages=["vi", "en"],
         hf_repo="openai/whisper-small", gguf_repo="", ollama_tag="whisper:small-vi",
         caps=["asr", "vi", "timestamps"]),
    dict(slug="qwen2.5-math-7b-ppo", name="Qwen2.5 Math 7B PPO", family="Qwen2.5-Math",
         publisher="Qwen", category="reasoning", task="text-generation", params_b=7.6, context=4096,
         license="apache-2.0", languages=["en", "zh"], hf_repo="Qwen/Qwen2.5-Math-7B-PPO",
         gguf_repo="Qwen/Qwen2.5-Math-7B-PPO-GGUF", ollama_tag="qwen2.5-math:7b-ppo",
         caps=["chat", "math", "reasoning"]),
    dict(slug="deepseek-prover-v2-7b", name="DeepSeek Prover V2 7B", family="DeepSeek-Prover",
         publisher="DeepSeek", category="reasoning", task="text-generation", params_b=7.0, context=4096,
         license="mit", languages=["en"], hf_repo="deepseek-ai/DeepSeek-Prover-V2-7B",
         gguf_repo="bartowski/DeepSeek-Prover-V2-7B-GGUF", ollama_tag="deepseek-prover:7b",
         caps=["chat", "math", "reasoning"]),
    dict(slug="granite-guardian-h1-8b", name="Granite Guardian H1 8B", family="Granite-Guardian",
         publisher="IBM", category="safety", task="text-classification", params_b=8.0, context=8192,
         license="apache-2.0", languages=["en"], hf_repo="ibm-granite/granite-guardian-h1-r2-8b",
         gguf_repo="", ollama_tag="granite-guardian:8b-h1",
         caps=["moderation", "safety-classifier", "rag-guard"]),
    dict(slug="deepseek-v3-0324", name="DeepSeek V3 0324", family="DeepSeek-V3",
         publisher="DeepSeek", category="llm", task="text-generation", params_b=671.0, context=131072,
         license="deepseek", languages=["en", "zh", "multilingual"], hf_repo="deepseek-ai/DeepSeek-V3-0324",
         gguf_repo="unsloth/DeepSeek-V3-0324-GGUF", ollama_tag="deepseek-v3:671b",
         caps=["chat", "tools", "reasoning", "code"]),
    dict(slug="deepseek-r1-0528", name="DeepSeek R1 0528", family="DeepSeek-R1",
         publisher="DeepSeek", category="reasoning", task="text-generation", params_b=671.0, context=65536,
         license="mit", languages=["en", "zh", "multilingual"], hf_repo="deepseek-ai/DeepSeek-R1-0528",
         gguf_repo="unsloth/DeepSeek-R1-0528-GGUF", ollama_tag="deepseek-r1:0528",
         caps=["chat", "reasoning", "math", "code"]),
    dict(slug="gpt-oss-20b", name="GPT-OSS 20B", family="GPT-OSS",
         publisher="OpenAI", category="llm", task="text-generation", params_b=21.0, context=131072,
         license="apache-2.0", languages=["en", "multilingual"], hf_repo="openai/gpt-oss-20b",
         gguf_repo="bartowski/openai_gpt-oss-20b-GGUF", ollama_tag="gpt-oss:20b",
         caps=["chat", "tools", "reasoning", "hybrid-thinking"]),
    dict(slug="gpt-oss-120b", name="GPT-OSS 120B", family="GPT-OSS",
         publisher="OpenAI", category="llm", task="text-generation", params_b=117.0, context=131072,
         license="apache-2.0", languages=["en", "multilingual"], hf_repo="openai/gpt-oss-120b",
         gguf_repo="bartowski/openai_gpt-oss-120b-GGUF", ollama_tag="gpt-oss:120b",
         caps=["chat", "tools", "reasoning", "hybrid-thinking"]),
    dict(slug="glm-4.5-air", name="GLM 4.5 Air", family="GLM-4.5",
         publisher="Zhipu AI", category="agent", task="text-generation", params_b=106.0, context=131072,
         license="mit", languages=["en", "zh", "multilingual"], hf_repo="zai-org/GLM-4.5-Air",
         gguf_repo="bartowski/GLM-4.5-Air-GGUF", ollama_tag="glm4.5-air:106b",
         caps=["chat", "tools", "reasoning", "agent"]),
    dict(slug="qwen3-coder-30b-a3b-instruct", name="Qwen3 Coder 30B A3B Instruct", family="Qwen3-Coder",
         publisher="Qwen", category="code", task="code-generation", params_b=30.5, context=262144,
         license="apache-2.0", languages=["en", "multilingual-code"], hf_repo="Qwen/Qwen3-Coder-30B-A3B-Instruct",
         gguf_repo="Qwen/Qwen3-Coder-30B-A3B-Instruct-GGUF", ollama_tag="qwen3-coder:30b",
         caps=["chat", "code", "tools", "agent", "fill-in-middle"]),
    dict(slug="qwen3-coder-480b-a35b-instruct", name="Qwen3 Coder 480B A35B Instruct", family="Qwen3-Coder",
         publisher="Qwen", category="code", task="code-generation", params_b=480.0, context=262144,
         license="apache-2.0", languages=["en", "multilingual-code"], hf_repo="Qwen/Qwen3-Coder-480B-A35B-Instruct",
         gguf_repo="", ollama_tag="qwen3-coder:480b",
         caps=["chat", "code", "tools", "agent", "fill-in-middle"]),
    dict(slug="kimi-k2-instruct", name="Kimi K2 Instruct", family="Kimi-K2",
         publisher="Moonshot AI", category="agent", task="text-generation", params_b=1000.0, context=131072,
         license="modified-mit", languages=["en", "zh", "multilingual"], hf_repo="moonshotai/Kimi-K2-Instruct",
         gguf_repo="bartowski/Kimi-K2-Instruct-GGUF", ollama_tag="kimi-k2:1t",
         caps=["chat", "tools", "agent", "reasoning"]),
    dict(slug="minimax-m2", name="MiniMax M2", family="MiniMax-M2",
         publisher="MiniMax", category="agent", task="text-generation", params_b=230.0, context=204800,
         license="mit", languages=["en", "zh", "multilingual"], hf_repo="MiniMaxAI/MiniMax-M2",
         gguf_repo="unsloth/MiniMax-M2-GGUF", ollama_tag="minimax-m2:230b",
         caps=["chat", "tools", "agent", "reasoning"]),
    dict(slug="glm-4.7-flash", name="GLM 4.7 Flash", family="GLM-4.7",
         publisher="Zhipu AI", category="llm", task="text-generation", params_b=32.0, context=131072,
         license="mit", languages=["en", "zh"], hf_repo="zai-org/GLM-4.7-Flash",
         gguf_repo="bartowski/GLM-4.7-Flash-GGUF", ollama_tag="glm4.7-flash:32b",
         caps=["chat", "tools", "reasoning"]),
    dict(slug="deepseek-v4-flash", name="DeepSeek V4 Flash", family="DeepSeek-V4",
         publisher="DeepSeek", category="llm", task="text-generation", params_b=84.0, context=131072,
         license="mit", languages=["en", "zh", "multilingual"], hf_repo="deepseek-ai/DeepSeek-V4-Flash",
         gguf_repo="bartowski/DeepSeek-V4-Flash-GGUF", ollama_tag="deepseek-v4-flash:84b",
         caps=["chat", "tools", "reasoning", "code"]),
    dict(slug="minicpm-v-2_6", name="MiniCPM-V 2.6", family="MiniCPM-V",
         publisher="OpenBMB", category="vision", task="image-text-to-text", params_b=8.0, context=8192,
         license="apache-2.0", languages=["en", "zh"], hf_repo="openbmb/MiniCPM-V-2_6",
         gguf_repo="openbmb/MiniCPM-V-2_6-GGUF", ollama_tag="minicpm-v:2.6",
         caps=["chat", "vision", "video", "ocr"]),
    dict(slug="whisper-large-v3-turbo-vietnamese", name="Whisper Large v3 Turbo (Vietnamese tuned)",
         family="Whisper", publisher="Community", category="asr", task="automatic-speech-recognition",
         params_b=809.0, context=448, license="apache-2.0", languages=["vi", "en", "multilingual"],
         hf_repo="openai/whisper-large-v3-turbo", gguf_repo="",
         ollama_tag="whisper:large-v3-turbo-vi",
         caps=["asr", "vi", "translation", "timestamps"]),
    dict(slug="vintern-1b-vietnamese-vision", name="Vintern 1B Vietnamese Vision",
         family="Vintern", publisher="VietAI", category="vision", task="image-text-to-text",
         params_b=1.9, context=4096, license="apache-2.0", languages=["vi", "en"],
         hf_repo="5CD-AI/Vintern-1B-v2", gguf_repo="", ollama_tag="vintern:1b",
         caps=["chat", "vision", "ocr", "vi"]),
]


def _expand_family(family: dict) -> list[dict]:
    entries: list[dict] = []
    category = family["category"]
    cat_meta = CATEGORIES[category]
    size_fam_map = family.get("size_fam_map", {})
    lang_variants = family.get("lang_variants")

    for size in family["sizes"]:
        for variant in family["variants"]:
            if lang_variants:
                for lang in lang_variants:
                    hf = family["hf"].format(size=size, size_ollama=_ollama_size(size), suffix=variant["suffix"], lang=lang)
                    name = f"{family['family']} ({lang})"
                    slug = _slugify(f"{family['family']}-{lang}-{variant['suffix']}")
                    entries.append(_make_entry(family, cat_meta, slug, name, size, hf, variant, lang=lang))
            else:
                size_fam = size_fam_map.get(size, size)
                size_ollama = _ollama_size(size)
                hf = family["hf"].format(size=size, size_fam=size_fam, suffix=variant["suffix"], size_ollama=size_ollama)
                gguf = family.get("gguf", "")
                gguf = gguf.format(size=size, size_fam=size_fam, suffix=variant["suffix"], size_ollama=size_ollama) if gguf else ""
                ollama = family["ollama"].format(size=size, size_fam=size_fam, suffix=variant["suffix"], size_ollama=size_ollama, ollama_suffix=variant.get("ollama_suffix", ""))
                variant_label = variant["suffix"].replace("-", " ").replace("_", " ").strip()
                name = f"{family['family'].replace('-', ' ')} {size} {variant_label}".replace("  ", " ").strip()
                slug = _slugify(f"{family['family']}-{size}-{variant['suffix']}")
                entry = _make_entry(family, cat_meta, slug, name, size, hf, variant)
                entry["hf_repo_gguf"] = gguf
                entry["ollama_tag"] = ollama
                entries.append(entry)
    return entries


def _ollama_size(size: str) -> str:
    return size.lower().replace("-", "-")


def _make_entry(family: dict, cat_meta: dict, slug: str, name: str, size: str, hf: str,
                variant: dict, lang: str | None = None) -> dict:
    params_b = _params_float(size) or family.get("params_b")
    caps = list(dict.fromkeys(variant["caps"] + (["vi"] if lang == "vie" else [])))
    languages = list(family.get("languages", ["en"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "slug": slug,
        "name": name,
        "family": family["family"],
        "publisher": family.get("publisher", "community"),
        "category": family["category"],
        "task": cat_meta["task"],
        "params_b": params_b,
        "context_window": family.get("context", 4096),
        "license": family.get("license", "apache-2.0"),
        "languages": languages,
        "formats": _formats_for(family, variant),
        "quants": _quants_for(params_b),
        "hf_repo": hf,
        "hf_repo_gguf": "",
        "ollama_tag": "",
        "capabilities": caps,
        "standards": _standards_for(caps),
        "api_compat": _api_compat_for(caps),
        "min_gpu_ram_gb": _min_gpu_ram(params_b),
        "recommended_recipes": RECIPE_HINTS.get(family["category"], ["ollama-runtime"]),
        "description": f"{name} — {cat_meta['desc_en']} Family: {family['family']}, {size} parameters.",
        "description_vi": f"{name} — {cat_meta['desc_vi']} Họ: {family['family']}, {size} tham số.",
        "upstream": f"https://huggingface.co/{hf}",
    }


def _formats_for(family: dict, variant: dict) -> list[str]:
    formats = ["safetensors"]
    if family.get("gguf"):
        formats.append("gguf")
    return formats


def _quants_for(params_b: float | None) -> list[str]:
    if params_b is None:
        return ["Q4_K_M", "Q8_0"]
    if params_b <= 3:
        return ["Q4_0", "Q5_K_M", "Q8_0", "fp16"]
    if params_b <= 15:
        return ["Q3_K_M", "Q4_K_M", "Q5_K_M", "Q8_0", "fp16"]
    return ["Q2_K", "Q3_K_M", "Q4_K_M", "Q5_K_M", "fp16"]


def _standards_for(caps: list[str]) -> list[str]:
    standards = ["huggingface", "gguf", "safetensors", "mcp", "openai-api"]
    if "tools" in caps or "function-calling" in caps:
        standards.append("openai-function-calling")
    if "json-mode" in caps or "structured-output" in caps:
        standards.append("openai-structured-output")
    if "chat" in caps:
        standards.append("chatml")
    if "embedding" in caps:
        standards += ["openai-embeddings", "mteb"]
    if "rerank" in caps:
        standards += ["openai-rerank", "tei-rerank"]
    if "asr" in caps:
        standards.append("openai-audio-transcriptions")
    if "tts" in caps:
        standards.append("openai-audio-speech")
    if "vision" in caps:
        standards.append("openai-vision")
    return list(dict.fromkeys(standards))


def _api_compat_for(caps: list[str]) -> list[str]:
    compat = ["ollama"]
    if any(c in caps for c in ("chat", "completion", "code")):
        compat += ["openai", "litellm"]
    if "embedding" in caps:
        compat += ["openai-embeddings", "tei", "infinity"]
    if "rerank" in caps:
        compat += ["tei", "infinity"]
    return list(dict.fromkeys(compat))


def _explicit_entry(spec: dict) -> dict:
    cat_meta = CATEGORIES[spec["category"]]
    caps = list(spec["caps"])
    return {
        "schema_version": SCHEMA_VERSION,
        "slug": spec["slug"],
        "name": spec["name"],
        "family": spec["family"],
        "publisher": spec["publisher"],
        "category": spec["category"],
        "task": spec.get("task", cat_meta["task"]),
        "params_b": spec.get("params_b"),
        "context_window": spec.get("context", 4096),
        "license": spec.get("license", "apache-2.0"),
        "languages": spec.get("languages", ["en"]),
        "formats": ["safetensors", "gguf"] if spec.get("gguf_repo") else ["safetensors"],
        "quants": _quants_for(spec.get("params_b")),
        "hf_repo": spec["hf_repo"],
        "hf_repo_gguf": spec.get("gguf_repo", ""),
        "ollama_tag": spec.get("ollama_tag", ""),
        "capabilities": caps,
        "standards": _standards_for(caps),
        "api_compat": _api_compat_for(caps),
        "min_gpu_ram_gb": _min_gpu_ram(spec.get("params_b")),
        "recommended_recipes": RECIPE_HINTS.get(spec["category"], ["ollama-runtime"]),
        "description": f"{spec['name']} — {cat_meta['desc_en']} From {spec['publisher']}.",
        "description_vi": f"{spec['name']} — {cat_meta['desc_vi']} Từ {spec['publisher']}.",
        "upstream": f"https://huggingface.co/{spec['hf_repo']}",
    }


def build_entries() -> list[dict]:
    entries: list[dict] = []
    for family in FAMILIES:
        entries.extend(_expand_family(family))
    entries.extend(_explicit_entry(spec) for spec in EXPLICIT)

    # Deduplicate slugs (keep first).
    seen: dict[str, dict] = {}
    for entry in entries:
        seen.setdefault(entry["slug"], entry)
    return sorted(seen.values(), key=lambda e: (e["category"], e["slug"]))


def write_registry(entries: list[dict], out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        model_dir = out_dir / entry["category"]
        model_dir.mkdir(parents=True, exist_ok=True)
        (model_dir / f"{entry['slug']}.yaml").write_text(
            yaml.safe_dump(entry, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

    per_category: dict[str, int] = {}
    for entry in entries:
        per_category[entry["category"]] = per_category.get(entry["category"], 0) + 1

    all_caps: dict[str, int] = {}
    all_standards: dict[str, int] = {}
    for entry in entries:
        for cap in entry["capabilities"]:
            all_caps[cap] = all_caps.get(cap, 0) + 1
        for std in entry["standards"]:
            all_standards[std] = all_standards.get(std, 0) + 1

    index = {
        "schema_version": SCHEMA_VERSION,
        "generator_version": GENERATOR_VERSION,
        "generated_at": _now(),
        "name": "HiTechCloud NVIDIA AI Hub Models",
        "description": "Curated custom model registry for NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC.",
        "standards_supported": sorted(all_standards),
        "total_models": len(entries),
        "categories": [
            {
                "slug": slug,
                "label": CATEGORIES[slug]["label"],
                "count": per_category[slug],
                "description": CATEGORIES[slug]["desc_en"],
                "description_vi": CATEGORIES[slug]["desc_vi"],
            }
            for slug in sorted(per_category)
        ],
        "capability_counts": dict(sorted(all_caps.items())),
        "standard_counts": dict(sorted(all_standards.items())),
        "models": [
            {
                "slug": e["slug"],
                "name": e["name"],
                "family": e["family"],
                "publisher": e["publisher"],
                "category": e["category"],
                "task": e["task"],
                "params_b": e["params_b"],
                "context_window": e["context_window"],
                "license": e["license"],
                "capabilities": e["capabilities"],
                "standards": e["standards"],
                "min_gpu_ram_gb": e["min_gpu_ram_gb"],
                "hf_repo": e["hf_repo"],
                "ollama_tag": e["ollama_tag"],
                "path": f"{e['category']}/{e['slug']}.yaml",
            }
            for e in entries
        ],
    }
    (out_dir / "index.yaml").write_text(
        yaml.safe_dump(index, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return index


def write_readme(out_dir: Path, index: dict) -> None:
    rows = "\n".join(
        f"| {c['label']} | {c['count']} | {c['description']} |"
        for c in index["categories"]
    )
    readme_en = f"""# HiTechCloud NVIDIA AI Hub Models

Curated custom model registry ({index['total_models']} models) powering the
**NVIDIA AI Hub** model catalog (`/api/models/registry`) and MCP server.

- Generated by `scripts/generate_model_registry.py` (deterministic).
- One YAML manifest per model: `<category>/<slug>.yaml`.
- `index.yaml` — machine-readable catalog index (categories, capabilities, standards).
- Standards: {', '.join(index['standards_supported'])}.
- AI interfaces: **MCP** (Model Context Protocol), OpenAI-compatible
  function calling / structured outputs / embeddings / rerank / audio APIs,
  Ollama tags, Hugging Face repositories, GGUF + safetensors formats.

## Categories

| Category | Models | Description |
| --- | --- | --- |
{rows}

## Manifest schema

```yaml
slug: qwen2.5-7b-instruct
name: Qwen2.5 7B Instruct
family: Qwen2.5
publisher: Qwen
category: llm
task: text-generation
params_b: 7.6
context_window: 32768
license: apache-2.0
languages: [en, zh, multilingual]
formats: [safetensors, gguf]
quants: [Q3_K_M, Q4_K_M, Q5_K_M, Q8_0, fp16]
hf_repo: Qwen/Qwen2.5-7B-Instruct
hf_repo_gguf: Qwen/Qwen2.5-7B-Instruct-GGUF
ollama_tag: qwen2.5:7b
capabilities: [chat, tools, json-mode]
standards: [huggingface, gguf, mcp, openai-api, openai-function-calling, chatml]
api_compat: [ollama, openai, litellm]
min_gpu_ram_gb: 11
recommended_recipes: [ollama-runtime, open-webui, anythingllm]
```

## Integration with NVIDIA AI Hub

- `GET /api/models/registry` — browse/search/filter the catalog.
- `GET /api/models/registry/{{slug}}` — full manifest for one model.
- `GET /api/models/registry/categories` — category summary.
- `POST /api/mcp` — MCP JSON-RPC endpoint (tools: `search_models`,
  `model_detail`, `list_recipes`, `hub_health`, ...).
- `python -m daemon.mcp_server` — MCP stdio server for Claude Desktop,
  VS Code, Cursor and other MCP clients.

Maintained by **Pho Tue SoftWare Solutions JSC**.
"""
    (out_dir / "README.md").write_text(readme_en, encoding="utf-8")

    readme_vi = f"""# HiTechCloud NVIDIA AI Hub Models

Registry mô hình tùy chỉnh ({index['total_models']} mô hình) phục vụ catalog
**NVIDIA AI Hub** (`/api/models/registry`) và MCP server.

- Sinh bởi `scripts/generate_model_registry.py` (có tính tất định).
- Mỗi mô hình một file YAML: `<category>/<slug>.yaml`.
- `index.yaml` — chỉ mục catalog máy-đọc-được.
- Chuẩn hỗ trợ: {', '.join(index['standards_supported'])}.
- Giao diện AI: **MCP** (Model Context Protocol), OpenAI-compatible
  function calling / structured outputs / embeddings / rerank / audio,
  Ollama tags, Hugging Face repositories, GGUF + safetensors.

## Danh mục

| Danh mục | Số mô hình | Mô tả |
| --- | --- | --- |
{rows}

## Tích hợp với NVIDIA AI Hub

- `GET /api/models/registry` — duyệt/tìm kiếm/lọc catalog.
- `GET /api/models/registry/{{slug}}` — manifest đầy đủ của một mô hình.
- `POST /api/mcp` — endpoint MCP JSON-RPC.
- `python -m daemon.mcp_server` — MCP stdio server cho Claude Desktop,
  VS Code, Cursor và các MCP client khác.

Duy trì bởi **Pho Tue SoftWare Solutions JSC**.
"""
    (out_dir / "README.vi.md").write_text(readme_vi, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="registry/models", help="output directory")
    args = parser.parse_args()

    out_dir = Path(args.out)
    entries = build_entries()
    index = write_registry(entries, out_dir)
    write_readme(out_dir, index)

    print(f"Generated {index['total_models']} model manifests in {out_dir}")
    for category in index["categories"]:
        print(f"  {category['slug']:<12} {category['count']}")


if __name__ == "__main__":
    main()
