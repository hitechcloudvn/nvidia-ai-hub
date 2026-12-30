<p align="center"><img src="docs/presentation/images/banner-vi.png" alt="NVIDIA AI Hub by Pho Tue SoftWare: Trang danh mục giúp cài và chạy ứng dụng AI trên chính máy có GPU NVIDIA của bạn"></p>

# NVIDIA AI Hub by Pho Tue SoftWare

[English](README.md) · **Tiếng Việt**

NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC là trang web quản lý một máy có GPU: máy trạm, máy chủ hoặc hệ thống DGX. Bạn duyệt danh mục ứng dụng AI, bấm để cài, rồi khởi động, dừng và theo dõi ngay trên trang đó. Mỗi ứng dụng là một công thức chạy trong Docker. Sản phẩm độc lập với NVIDIA Corporation; tên của NVIDIA chỉ được dùng để mô tả khả năng tương thích.

**Showcase**: [tính năng, luồng xử lý, thành phần](docs/presentation/SHOWCASE.vi.md) · **Bài giới thiệu**: [PowerPoint](docs/presentation/nvidia-ai-hub-vi.pptx), [PDF](docs/presentation/nvidia-ai-hub-vi.pdf)

<p align="center"><img src="docs/presentation/images/features-vi.png" alt="Bạn làm được gì: Danh mục; Bấm để cài; Theo dõi; Kiểm tra phù hợp; Máy chủ MCP; 18 ngôn ngữ"></p>

<p align="center">
<img src="docs/presentation/images/shot-home.png" width="32%" alt="Danh mục ứng dụng trên máy không có GPU">
<img src="docs/presentation/images/shot-home-vi.png" width="32%" alt="Danh mục đó bằng tiếng Việt">
<img src="docs/presentation/images/shot-detail.png" width="32%" alt="Yêu cầu và chi tiết của một ứng dụng">
</p>

## Cách hoạt động

<p align="center"><img src="docs/presentation/images/flow-vi.png" alt="Duyệt → So sánh → Cài → Mở → Theo dõi hoặc dừng"></p>

## Ứng dụng

Danh mục có 196 công thức trong `registry/recipes`. Một vài ví dụ:

| Ứng dụng | Chức năng | GPU |
|-----|-------------|-----|
| Open WebUI + Ollama | Chat với LLM cục bộ | Có |
| vLLM (Qwen 3.5) | Máy chủ suy luận LLM (8 kích thước mô hình) | Có |
| ComfyUI | Quy trình tạo ảnh và video | Có |
| FaceFusion | Hoán đổi và tăng cường khuôn mặt | Có |
| Hunyuan3D 2.1 | Tạo mô hình 3D từ ảnh | Có |
| TRELLIS 2 | Tạo 3D từ văn bản/ảnh | Có |
| LocalAI | Máy chủ API tương thích OpenAI | Có |
| AnythingLLM | RAG và AI agent | Không |
| Flowise | Quy trình LLM kéo-thả | Không |
| Langflow | Trình dựng ứng dụng LLM trực quan | Không |

Mỗi công thức ghi rõ GPU, bộ nhớ, ổ đĩa cần có, kiến trúc hỗ trợ và tình trạng. Hub so các yêu cầu này với máy của bạn và cảnh báo khi ứng dụng không phù hợp. Nhiều công thức còn ở mức thử nghiệm.

## Cài đặt

Cần Ubuntu hoặc Debian có `apt-get`, GPU NVIDIA kèm driver, NVIDIA Container Toolkit, kết nối Internet và quyền `sudo`. Bộ cài tự thêm Git, Python 3, Docker Engine và Node.js 22 nếu máy chưa có.

```bash
curl -fsSL https://raw.githubusercontent.com/hitechcloudvn/nvidia-ai-hub/main/install.sh | bash -s -- --host 127.0.0.1 --port 9000
```

Mở <http://localhost:9000>. Chạy lại đúng lệnh đó để cập nhật. Thêm `--no-start` để cài mà chưa khởi động.

> Hub khởi động và dừng container trên máy, nên hãy coi quyền truy cập hub như quyền quản trị. Giữ ở `127.0.0.1`, hoặc đặt sau reverse proxy có đăng nhập và TLS, trước khi cho người khác truy cập. Mỗi ứng dụng tự mở cổng riêng; kiểm tra từng ứng dụng trước khi mở ra ngoài. Xem [triển khai production](docs/deployment-production.vi.md).

Windows và macOS được hướng dẫn như môi trường phát triển: [phát triển trên máy](docs/local-development.vi.md). Giới hạn theo nền tảng: [cài đặt](docs/installation.vi.md).

## Lệnh thường dùng

| Việc | Lệnh |
|---|---|
| Kiểm tra GPU, Docker và tệp giao diện | `./check.sh` |
| Chạy từ bản đã tải về | `./run.sh` |
| Chạy ở địa chỉ hoặc cổng khác | `./run.sh --host 127.0.0.1 --port 9010` |
| Gỡ nhưng giữ dữ liệu | `./uninstall.sh --keep-data` |
| Gỡ toàn bộ. Tập lệnh hỏi trước khi xoá ứng dụng và volume của chúng | `./uninstall.sh` |

Thiết lập nằm trong `.env`, tạo từ `.env.example`:

| Biến | Dùng để |
|---|---|
| `NVIDIA_AI_HUB_HOST`, `NVIDIA_AI_HUB_PORT` | Địa chỉ và cổng |
| `NVIDIA_AI_HUB_DATA_DIR`, `NVIDIA_AI_HUB_DB_PATH` | Thư mục dữ liệu và cơ sở dữ liệu |
| `NVIDIA_AI_HUB_REGISTRY_PATH` | Thư mục chứa công thức |
| `NVIDIA_AI_HUB_NODE_MAJOR` | Phiên bản Node.js bộ cài sử dụng |

Trang mở ra mà không có kiểu dáng nghĩa là tệp giao diện chưa được dựng: chạy lại bộ cài. Các trường hợp khác: [xử lý sự cố](docs/REFERENCE.vi.md#xử-lý-sự-cố).

## Máy chủ MCP

Phần mềm AI đọc được danh mục và trạng thái của hub qua MCP, tại `POST /api/mcp` hoặc bằng lệnh:

```bash
python -m daemon.mcp_server
```

## Tài liệu

- [Cài đặt](docs/installation.vi.md), [triển khai production](docs/deployment-production.vi.md), [phát triển trên máy](docs/local-development.vi.md)
- [Đóng góp và thêm công thức](CONTRIBUTING.vi.md), [quy trình pull request](docs/pull-request-process.vi.md), [cộng đồng](docs/community.vi.md)
- [GitHub Actions](docs/github-actions.vi.md), [bảo trì](docs/maintenance.vi.md), [giấy phép](docs/licensing.vi.md)
- Kế hoạch (tiếng Anh): [sản phẩm](planning/sparkdeck-project-blueprint.md), [thực hiện](planning/development-execution-plan.md), [mở rộng danh mục](planning/registry-expansion-roadmap.md)
- [Tài liệu đầy đủ](docs/REFERENCE.vi.md): README trước đây, gồm cả đóng gói ứng dụng máy tính bằng Electron

Bản sao trên GitLab: <https://gitlab.com/hitechcloudvn/nvidia-ai-hub>

## Thông báo pháp lý và Ghi nhận thương hiệu

`NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC` là một giải pháp phần mềm được phát triển và phân phối bởi **Pho Tue SoftWare And Technology Solutions Joint Stock Company** (gồm thương hiệu **HiTechCloud**).

Thông tin công ty:

- Tên pháp nhân: **CÔNG TY CỔ PHẦN GIẢI PHÁP CÔNG NGHỆ VÀ PHẦN MỀM PHỔ TUỆ**
- Tên tiếng Anh: **Pho Tue SoftWare And Technology Solutions Joint Stock Company**
- Mã số thuế: `0318222903`
- Số D-U-N-S: `557339920`
- Địa chỉ: `128 Binh My Street, Binh My Commune, Ho Chi Minh City`

`NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC`, các yếu tố thương hiệu liên quan trong kho lưu trữ và cách trình bày sản phẩm liên quan trong kho lưu trữ này là các định danh độc quyền được dùng cho giải pháp này.

`NVIDIA`, logo `NVIDIA`, `DGX`, `CUDA` và các tên sản phẩm hoặc chương trình khác của NVIDIA là các thương hiệu và/hoặc thương hiệu đã đăng ký của **NVIDIA Corporation** và các công ty liên kết tại Hoa Kỳ và các quốc gia khác.

Mọi đề cập đến phần cứng, phần mềm, nền tảng, runtime hoặc công nghệ hệ sinh thái NVIDIA trong kho lưu trữ này chỉ được cung cấp nhằm mô tả khả năng tương thích, yêu cầu triển khai hoặc ngữ cảnh tích hợp.

Không phát ngôn nào trong kho lưu trữ này được hiểu là:

- cấp bất kỳ giấy phép nào để sử dụng thương hiệu NVIDIA ngoại trừ việc chỉ danh hợp pháp (lawful nominative reference);
- ngụ ý tài trợ, chứng thực, chứng nhận, hợp tác hoặc chấp thuận bởi NVIDIA Corporation, trừ khi mối quan hệ đó được nêu rõ bằng văn bản; hoặc
- chuyển giao bất kỳ quyền sở hữu nào đối với tên, logo, hình dáng thương mại (trade dress) hoặc tài sản thương hiệu của Pho Tue SoftWare And Technology Solutions Joint Stock Company, NVIDIA Corporation hoặc bất kỳ bên thứ ba nào khác.

Tên sản phẩm ngắn `NVIDIA AI Hub` và tên sản phẩm đầy đủ `NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC` đều chỉ cùng một giải pháp phần mềm được mô tả trong kho lưu trữ này.

Mọi tên thương mại, thương hiệu, nhãn hiệu dịch vụ, logo và đặc trưng thương hiệu khác được đề cập trong kho lưu trữ này vẫn thuộc quyền sở hữu của các chủ sở hữu tương ứng.

Đối với điều khoản pháp lý chi phối, hãy xem [`LICENSE`](./LICENSE), [`NOTICE`](./NOTICE), [`COMMERCIAL-LICENSE.md`](./COMMERCIAL-LICENSE.vi.md), [`docs/licensing.md`](./docs/licensing.vi.md), [`docs/legal-notice.md`](./docs/legal-notice.md) và bản tiếng Việt [`docs/legal-notice.vi.md`](./docs/legal-notice.vi.md).

## Giấy phép

Kho lưu trữ này được cấp phép cho **việc sử dụng phi thương mại nghiêm ngặt** theo các điều khoản của [`LICENSE`](./LICENSE).

Copyright (c) 2026 HiTechCloud by Pho Tue SoftWare Solutions JSC.

Việc sử dụng thương mại, bàn giao cho khách hàng, dịch vụ có thu phí, phân phối SaaS, tái phân phối qua marketplace và các hình thức sử dụng tạo doanh thu khác đều cần sự cho phép bằng văn bản riêng từ chủ sở hữu bản quyền. Xem [`COMMERCIAL-LICENSE.md`](./COMMERCIAL-LICENSE.vi.md) và [`docs/licensing.md`](./docs/licensing.vi.md).

## Tài liệu dự án

[Giấy phép](LICENSE) · [Giấy phép thương mại](COMMERCIAL-LICENSE.vi.md) · [Thông báo pháp lý](NOTICE) · [Chính sách bảo mật](SECURITY.vi.md) · [Đóng góp](CONTRIBUTING.vi.md) · [Quy tắc ứng xử](CODE_OF_CONDUCT.vi.md) · [Hỗ trợ](SUPPORT.vi.md)
