# HiTechCloud NVIDIA AI Hub Models

Registry mô hình tùy chỉnh (315 mô hình) phục vụ catalog
**NVIDIA AI Hub** (`/api/models/registry`) và MCP server.

- Sinh bởi `scripts/generate_model_registry.py` (có tính tất định).
- Mỗi mô hình một file YAML: `<category>/<slug>.yaml`.
- `index.yaml` — chỉ mục catalog máy-đọc-được.
- Chuẩn hỗ trợ: chatml, gguf, huggingface, mcp, mteb, openai-api, openai-audio-speech, openai-audio-transcriptions, openai-embeddings, openai-function-calling, openai-rerank, openai-structured-output, openai-vision, safetensors, tei-rerank.
- Giao diện AI: **MCP** (Model Context Protocol), OpenAI-compatible
  function calling / structured outputs / embeddings / rerank / audio,
  Ollama tags, Hugging Face repositories, GGUF + safetensors.

## Danh mục

| Danh mục | Số mô hình | Mô tả |
| --- | --- | --- |
| Agent & Tools | 13 | Tool-calling / function-calling model tuned for agents and automation. |
| Speech Recognition | 12 | Speech-to-text model for transcription and voice pipelines. |
| Code LLM | 28 | Code-focused model for generation, completion, refactoring and debugging. |
| Domain Expert | 12 | Domain-specialized model (medical, finance, legal, science). |
| Embedding | 33 | Text embedding model for semantic search, RAG and clustering. |
| General LLM | 92 | General-purpose large language model for chat, summarization and reasoning. |
| Multimodal | 10 | Multimodal model handling text, image, audio or video together. |
| Reasoning LLM | 32 | Reasoning-tuned model with long chain-of-thought for math, science and planning. |
| Reranker | 9 | Reranking model to improve retrieval precision in RAG pipelines. |
| Safety & Moderation | 12 | Guardrail model for prompt safety, content moderation and policy checks. |
| Text-to-Speech | 14 | Speech synthesis model for natural voice generation. |
| Vietnamese NLP | 10 | Vietnamese language model tuned for local NLP workloads. |
| Vision & VLM | 38 | Vision-language model for image understanding, OCR and visual Q&A. |

## Tích hợp với NVIDIA AI Hub

- `GET /api/models/registry` — duyệt/tìm kiếm/lọc catalog.
- `GET /api/models/registry/{slug}` — manifest đầy đủ của một mô hình.
- `POST /api/mcp` — endpoint MCP JSON-RPC.
- `python -m daemon.mcp_server` — MCP stdio server cho Claude Desktop,
  VS Code, Cursor và các MCP client khác.

Duy trì bởi **Pho Tue SoftWare Solutions JSC**.
