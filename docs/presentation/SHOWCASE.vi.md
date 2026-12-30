<p align="center"><img src="images/banner-vi.png" alt="NVIDIA AI Hub by Pho Tue SoftWare"></p>

# Showcase: NVIDIA AI Hub by Pho Tue SoftWare

[English](SHOWCASE.md) · **Tiếng Việt** · [Về README](../../README.vi.md)

Trang danh mục giúp cài và chạy ứng dụng AI trên chính máy có GPU NVIDIA của bạn.

Tải về: [PowerPoint](nvidia-ai-hub-vi.pptx) · [PDF](nvidia-ai-hub-vi.pdf)

## Vì sao cần danh mục ứng dụng AI

| Trước đây | Với dự án này |
| --- | --- |
| Mỗi dự án AI một cách cài khác nhau | Một trang cài được tất cả bằng công thức Docker |
| Cài xong mới biết GPU không đủ | Yêu cầu được so với máy của bạn trước khi cài |
| Mô hình và container chiếm đầy ổ đĩa mà không hay | Trang hiện GPU, bộ nhớ, ổ đĩa và nhiệt độ |

## Bạn làm được gì

<img src="images/features-vi.png" alt="Danh mục; Bấm để cài; Theo dõi; Kiểm tra phù hợp; Máy chủ MCP; 18 ngôn ngữ">

## Hình ảnh thực tế

**Danh mục ứng dụng trên máy không có GPU**

<img src="../../docs/presentation/images/shot-home.png" alt="Danh mục ứng dụng trên máy không có GPU">

**Danh mục đó bằng tiếng Việt**

<img src="../../docs/presentation/images/shot-home-vi.png" alt="Danh mục đó bằng tiếng Việt">

**Yêu cầu và chi tiết của một ứng dụng**

<img src="../../docs/presentation/images/shot-detail.png" alt="Yêu cầu và chi tiết của một ứng dụng">

## Từ danh mục tới ứng dụng đang chạy

<img src="images/flow-vi.png" alt="Duyệt → So sánh → Cài → Mở → Theo dõi hoặc dừng">

## Bố cục mã nguồn

| Thành phần | Nhiệm vụ |
| --- | --- |
| daemon | Máy chủ FastAPI: công thức, container, theo dõi, MCP |
| frontend | Giao diện React và Vite, có thể đóng gói máy tính bằng Electron |
| registry/recipes | Mỗi ứng dụng một thư mục gồm tệp Compose và yêu cầu |
| deploy | Tệp mẫu cho systemd, Nginx, Caddy và PM2 |
| install.sh, run.sh, check.sh | Cài, chạy và chẩn đoán |
| docs, planning | Hướng dẫn tiếng Anh, tiếng Việt, kế hoạch và lộ trình |

## Cài và kiểm tra

1. Chuẩn bị Ubuntu hoặc Debian có driver GPU và NVIDIA Container Toolkit
2. Chạy bộ cài. Bộ cài thêm Docker, Python và Node.js nếu máy chưa có
3. Mở cổng 9000 ngay trên máy đó và chọn một ứng dụng nhỏ trước
4. Đặt reverse proxy có đăng nhập và TLS phía trước rồi mới cho máy khác truy cập

```bash
# Ubuntu or Debian with an NVIDIA GPU
curl -fsSL https://raw.githubusercontent.com/hitechcloudvn/\
nvidia-ai-hub/main/install.sh | bash -s -- \
  --host 127.0.0.1 --port 9000

# from an existing clone
./check.sh      # GPU, Docker, ports, web files
./run.sh        # http://localhost:9000

# keep the data when removing it
./uninstall.sh --keep-data
```

## Trước khi cài

- **Dùng trong mạng tin cậy.** Hãy để ở 127.0.0.1 hoặc sau proxy có đăng nhập. Phần mềm điều khiển Docker của máy.
- **Độ ổn định mỗi ứng dụng một khác.** Mỗi công thức ghi rõ tình trạng. Một số còn thử nghiệm và tự mở cổng riêng.
- **Chủ yếu dành cho Linux.** Windows và macOS được hướng dẫn để phát triển, không phải để chạy ứng dụng GPU.
- **Giấy phép phi thương mại.** Dùng cho kinh doanh phải có văn bản cho phép. Mỗi ứng dụng giữ giấy phép riêng.

## Xem trước bài giới thiệu

[<img src="images/deck-vi.png" alt="Xem trước bài giới thiệu">](nvidia-ai-hub-vi.pdf)
