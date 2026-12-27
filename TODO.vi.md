> [English](TODO.md) | **Tiếng Việt**

# Danh sách TODO của NVIDIA AI Hub

## Tác vụ đang chờ

- [ ] **Thêm nút "reset" cho docker compose** - Cho phép người dùng khôi phục cấu hình docker compose về giá trị mặc định
- [ ] **Thiết kế lại trang Chi tiết** - Cho phép terminal dùng toàn bộ chiều rộng khả dụng
- [ ] **Thiết kế lại trang Chi tiết** - Đảm bảo phần docker compose không bị ẩn
- [ ] **Thiết kế lại trang Chi tiết** - Bỏ hiển thị yêu cầu trùng lặp
- [ ] **Trang nhật ký hoạt động** - Trang riêng cho feed hoạt động bền vững (API `GET /api/activity` đã sẵn sàng)
- [ ] **Bật/tắt autostart trong UI** - Hiển thị cài đặt autostart của recipe (API `GET/PUT /api/recipes/{slug}/settings`) trong trang Đang chạy và Chi tiết recipe
- [ ] **Bảng health trong trang Hệ thống** - Hiển thị kiểm tra `GET /api/system/health` (docker, database, storage) trong trang Hệ thống
- [ ] **Dịch chuỗi Model Registry / MCP mới** - 16 ngôn ngữ khác hiện dùng tiếng Anh dự phòng cho các khoá `modelRegistry.*` và `mcp.*`
- [ ] **Mở rộng registry mô hình lên 500+** - Thêm các họ mô hình mới (audio, video, 3D, graph) qua `scripts/generate_model_registry.py`
- [ ] **Push `hitechcloudvn/hitechcloud-nvidia-ai-hub-models` lên GitHub** - Bundle (315 manifest + index + README song ngữ) đã commit sẵn tại `/workspaces/hitechcloud-nvidia-ai-hub-models` với remote đã cấu hình; bị chặn vì token GitHub hiện tại không tạo được repo. Hãy tạo repo public rỗng trên github.com (hoặc dùng token có quyền tạo repo), sau đó chạy `git push -u origin main` trong thư mục đó.

## Hoàn thành trong v4.3.0

- [x] **Registry Mô Hình Tùy Chỉnh (315 mô hình)** - Manifest mô hình tuyển chọn trong `registry/models/` trải đều 13 danh mục (LLM, code, suy luận, agent, thị giác, đa phương thức, embedding, rerank, ASR, TTS, an toàn, chuyên ngành, tiếng Việt) kèm mô tả song ngữ
- [x] **API Registry Mô Hình** - `GET /api/models/registry` với bộ lọc query/danh mục/khả năng/chuẩn/giấy phép và sắp xếp, `/categories`, `/stats`, chi tiết `/{slug}`
- [x] **UI Registry Mô Hình** - Trang "Registry mô hình" mới với tìm kiếm, chip danh mục, bộ lọc khả năng/chuẩn, modal chi tiết và header thống kê
- [x] **Server MCP (Model Context Protocol)** - Server JSON-RPC 2.0 qua stdio (`python -m daemon.mcp_server`) và HTTP (`POST /api/mcp`) với 8 công cụ (hub_health, search_models, model_detail, model_categories, list_recipes, recipe_detail, installed_apps, activity_feed), resources và prompts
- [x] **Bảng tích hợp MCP** - Cấu hình mẫu cho client (VS Code mcp.json, Claude Desktop) và danh sách công cụ trong trang Registry mô hình
- [x] **Metadata chuẩn AI** - Mỗi manifest mô hình mang metadata chuẩn (MCP, OpenAI function calling / structured outputs / embeddings / rerank / audio / vision, Ollama tags, GGUF, safetensors, TEI rerank)
- [x] **Nhật ký hoạt động bền vững** - Bảng `activity_events`, `GET /api/activity`, `GET /api/activity/summary`, lịch sử theo từng recipe
- [x] **Cài đặt autostart recipe** - Bảng `recipe_settings` với cờ autostart và tác vụ khởi động nền
- [x] **Lỗi API có cấu trúc** - Phong bì lỗi với mã lỗi cho mọi thất bại API
- [x] **Endpoint health hệ thống** - `GET /api/system/health` tổng hợp kiểm tra (docker, database, số lượng registry, storage, frontend dist)
