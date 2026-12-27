# HiTechCloud NVIDIA AI Hub Models

Registry mô hình tùy chỉnh (579 mô hình) phục vụ catalog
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
| Agent & Tools | 22 | Tool-calling / function-calling model tuned for agents and automation. |
| Speech Recognition | 23 | Speech-to-text model for transcription and voice pipelines. |
| Audio & Sound | 24 | Audio model for music generation, sound synthesis, speech and audio understanding. |
| Code LLM | 46 | Code-focused model for generation, completion, refactoring and debugging. |
| Domain Expert | 22 | Domain-specialized model (medical, finance, legal, science). |
| Embedding | 58 | Text embedding model for semantic search, RAG and clustering. |
| Graph ML | 19 | Graph neural network and knowledge-graph model for structured data. |
| General LLM | 112 | General-purpose large language model for chat, summarization and reasoning. |
| Multimodal | 18 | Multimodal model handling text, image, audio or video together. |
| Reasoning LLM | 43 | Reasoning-tuned model with long chain-of-thought for math, science and planning. |
| Reranker | 18 | Reranking model to improve retrieval precision in RAG pipelines. |
| Safety & Moderation | 15 | Guardrail model for prompt safety, content moderation and policy checks. |
| 3D Generation | 18 | 3D asset generation model (mesh, point cloud, NeRF, Gaussian splatting). |
| Text-to-Speech | 28 | Speech synthesis model for natural voice generation. |
| Video | 26 | Video generation or video understanding model. |
| Vietnamese NLP | 23 | Vietnamese language model tuned for local NLP workloads. |
| Vision & VLM | 64 | Vision-language model for image understanding, OCR and visual Q&A. |

## Tích hợp với NVIDIA AI Hub

- `GET /api/models/registry` — duyệt/tìm kiếm/lọc catalog.
- `GET /api/models/registry/{slug}` — manifest đầy đủ của một mô hình.
- `POST /api/mcp` — endpoint MCP JSON-RPC.
- `python -m daemon.mcp_server` — MCP stdio server cho Claude Desktop,
  VS Code, Cursor và các MCP client khác.

## [Releases](https://github.com/hitechcloudvn/hitechcloud-nvidia-ai-hub-models/releases)

Các bản bundle registry đầy đủ (`.tar.gz` / `.zip`) được phát hành theo từng tag —
tải về, ghim phiên bản hoặc mirror trong tự động hóa:

```bash
curl -LO https://github.com/hitechcloudvn/hitechcloud-nvidia-ai-hub-models/releases/latest/download/hitechcloud-nvidia-ai-hub-models.tar.gz
```

## Docker package

Image container dựng sẵn phục vụ registry này được publish lên GitHub Container
Registry ở mỗi lần push vào `main` và mỗi tag:

```bash
docker pull ghcr.io/hitechcloudvn/hitechcloud-nvidia-ai-hub-models:latest
docker run --rm -p 8080:80 ghcr.io/hitechcloudvn/hitechcloud-nvidia-ai-hub-models:latest
curl http://127.0.0.1:8080/index.yaml
```

CI/CD: `.github/workflows/docker-publish.yml` (build + push image) và
`.github/workflows/release.yml` (bundle release theo tag).

Duy trì bởi **Pho Tue SoftWare Solutions JSC**.
