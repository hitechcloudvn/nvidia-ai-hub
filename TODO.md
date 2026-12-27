> **English** | [Tiếng Việt](TODO.vi.md)

# NVIDIA AI Hub TODO List

## Pending Tasks

- [ ] **Add "reset" button for docker compose** - Allow users to restore docker compose configuration to default values
- [ ] **Redesign Details page** - Make terminal use all available width
- [ ] **Redesign Details page** - Ensure docker compose section is not hidden
- [ ] **Redesign Details page** - Remove duplicate requirements display
- [ ] **Activity log UI page** - Dedicated page for the persistent activity feed (API `GET /api/activity` is ready)
- [ ] **Autostart toggle in UI** - Expose recipe autostart setting (API `GET/PUT /api/recipes/{slug}/settings`) in Running and Recipe Detail pages
- [ ] **Health panel in System page** - Surface `GET /api/system/health` checks (docker, database, storage) in the System page
- [ ] **Translate new Model Registry / MCP strings** - The 16 non-English locales currently fall back to English for the new `modelRegistry.*` and `mcp.*` keys
- [ ] **Expand model registry to 500+ models** - Add more families (audio, video, 3D, graph) via `scripts/generate_model_registry.py`
- [ ] **Push `hitechcloudvn/hitechcloud-nvidia-ai-hub-models` to GitHub** - Bundle (315 manifests + index + bilingual README) is committed at `/workspaces/hitechcloud-nvidia-ai-hub-models` with the remote configured; blocked because the current GitHub token cannot create repositories. Create the empty public repo on github.com (or use a token with repo-creation permission), then run `git push -u origin main` in that folder.

## Completed in v4.3.0

- [x] **Custom Model Registry (315 models)** - Curated model manifests in `registry/models/` across 13 categories (LLM, code, reasoning, agent, vision, multimodal, embedding, rerank, ASR, TTS, safety, domain, Vietnamese) with bilingual descriptions
- [x] **Model Registry API** - `GET /api/models/registry` with query/category/capability/standard/license filters and sorting, `/categories`, `/stats`, `/{slug}` detail
- [x] **Model Registry UI** - New "Model Registry" page with search, category chips, capability/standard filters, detail modal and stats header
- [x] **MCP server (Model Context Protocol)** - JSON-RPC 2.0 server over stdio (`python -m daemon.mcp_server`) and HTTP (`POST /api/mcp`) with 8 tools (hub_health, search_models, model_detail, model_categories, list_recipes, recipe_detail, installed_apps, activity_feed), resources and prompts
- [x] **MCP integration panel** - Client configuration snippets (VS Code mcp.json, Claude Desktop) and tool list in the Model Registry page
- [x] **AI standards metadata** - Every model manifest carries standards (MCP, OpenAI function calling / structured outputs / embeddings / rerank / audio / vision, Ollama tags, GGUF, safetensors, TEI rerank)
- [x] **Persistent activity log** - `activity_events` table, `GET /api/activity`, `GET /api/activity/summary`, per-recipe history
- [x] **Recipe autostart settings** - `recipe_settings` table with autostart flag and background startup task
- [x] **Structured API errors** - Error envelope with codes for all API failures
- [x] **System health endpoint** - `GET /api/system/health` aggregated checks (docker, database, registry counts, storage, frontend dist)