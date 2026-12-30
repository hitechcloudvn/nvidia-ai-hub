<p align="center"><img src="docs/presentation/images/banner-en.png" alt="NVIDIA AI Hub by Pho Tue SoftWare: A web catalogue that installs and runs AI applications on your own NVIDIA GPU machines"></p>

# NVIDIA AI Hub by Pho Tue SoftWare

**English** · [Tiếng Việt](README.vi.md)

NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC is a web page for one GPU machine: a workstation, a server or a DGX system. You browse a catalogue of AI applications, install one with a click, then start, stop and watch it from the same page. Each application is a recipe that runs in Docker. The product is independent of NVIDIA Corporation, whose names are used only to describe compatibility.

**Showcase**: [features, flow, components](docs/presentation/SHOWCASE.md) · **Overview deck**: [PowerPoint](docs/presentation/nvidia-ai-hub-en.pptx), [PDF](docs/presentation/nvidia-ai-hub-en.pdf)

<p align="center"><img src="docs/presentation/images/features-en.png" alt="What you can do: Catalogue; Install with a click; Monitoring; Fit check; MCP server; 18 languages"></p>

<p align="center">
<img src="docs/presentation/images/shot-home.png" width="32%" alt="App catalogue on a machine without a GPU">
<img src="docs/presentation/images/shot-home-vi.png" width="32%" alt="The same catalogue in Vietnamese">
<img src="docs/presentation/images/shot-detail.png" width="32%" alt="Requirements and details of one app">
</p>

## How it works

<p align="center"><img src="docs/presentation/images/flow-en.png" alt="Browse → Compare → Install → Open → Watch or stop"></p>

## Applications

The catalogue has 196 recipes in `registry/recipes`. A few examples:

| App | What it does | GPU |
|-----|-------------|-----|
| Open WebUI + Ollama | Chat with local LLMs | Yes |
| vLLM (Qwen 3.5) | LLM inference server (8 model sizes) | Yes |
| ComfyUI | Image & video generation workflows | Yes |
| FaceFusion | Face swap & enhancement | Yes |
| Hunyuan3D 2.1 | Image to 3D model generation | Yes |
| TRELLIS 2 | Text/image to 3D generation | Yes |
| LocalAI | OpenAI-compatible API server | Yes |
| AnythingLLM | RAG & AI agents | No |
| Flowise | Drag-and-drop LLM workflows | No |
| Langflow | Visual LLM app builder | No |

Each recipe states its GPU, memory and disk needs, its supported architecture and its status. The hub compares them with your machine and warns you when an application does not fit. Many recipes are still marked experimental.

## Install

You need Ubuntu or Debian with `apt-get`, an NVIDIA GPU with its driver, the NVIDIA Container Toolkit, Internet access and `sudo` rights. The installer adds Git, Python 3, Docker Engine and Node.js 22 when they are missing.

```bash
curl -fsSL https://raw.githubusercontent.com/hitechcloudvn/nvidia-ai-hub/main/install.sh | bash -s -- --host 127.0.0.1 --port 9000
```

Open <http://localhost:9000>. Run the same command again to update. Add `--no-start` to install without starting.

> The hub starts and stops containers on the machine, so treat access to it as administrator access. Keep it on `127.0.0.1`, or place it behind a reverse proxy with sign-in and TLS, before anyone else can reach it. Applications open ports of their own; check each one before you expose it. See [production deployment](docs/deployment-production.md).

Windows and macOS are documented as development environments: [local development](docs/local-development.md). Platform limits: [installation](docs/installation.md).

## Everyday commands

| Task | Command |
|---|---|
| Check GPU, Docker and web files | `./check.sh` |
| Start from an existing clone | `./run.sh` |
| Start on another address or port | `./run.sh --host 127.0.0.1 --port 9010` |
| Remove but keep the data | `./uninstall.sh --keep-data` |
| Remove everything. The script asks before it deletes applications and their volumes | `./uninstall.sh` |

Settings are stored in `.env`, created from `.env.example`:

| Variable | Purpose |
|---|---|
| `NVIDIA_AI_HUB_HOST`, `NVIDIA_AI_HUB_PORT` | Address and port |
| `NVIDIA_AI_HUB_DATA_DIR`, `NVIDIA_AI_HUB_DB_PATH` | Data folder and database |
| `NVIDIA_AI_HUB_REGISTRY_PATH` | Folder with the recipes |
| `NVIDIA_AI_HUB_NODE_MAJOR` | Node.js version the installer uses |

If the page opens without styles, the web files were not built: run the installer again. More cases: [troubleshooting](docs/REFERENCE.md#troubleshooting).

## MCP server

AI clients can read the catalogue and the state of the hub through MCP, at `POST /api/mcp` or by running:

```bash
python -m daemon.mcp_server
```

## Documentation

- [Installation](docs/installation.md), [production deployment](docs/deployment-production.md), [local development](docs/local-development.md)
- [Contributing and new recipes](CONTRIBUTING.md), [pull request process](docs/pull-request-process.md), [community](docs/community.md)
- [GitHub Actions](docs/github-actions.md), [maintenance](docs/maintenance.md), [licensing](docs/licensing.md)
- [Product plan](planning/sparkdeck-project-blueprint.md), [delivery plan](planning/development-execution-plan.md), [catalogue plan](planning/registry-expansion-roadmap.md)
- [Full reference](docs/REFERENCE.md): the earlier README, including desktop packaging with Electron

Mirror on GitLab: <https://gitlab.com/hitechcloudvn/nvidia-ai-hub>

## Legal Notice and Trademark Attribution

`NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC` is a software solution developed and distributed by **Pho Tue SoftWare And Technology Solutions Joint Stock Company** (including the **HiTechCloud** brand).

Company information:

- Legal entity: **CÔNG TY CỔ PHẦN GIẢI PHÁP CÔNG NGHỆ VÀ PHẦN MỀM PHỔ TUỆ**
- English name: **Pho Tue SoftWare And Technology Solutions Joint Stock Company**
- Tax code: `0318222903`
- D-U-N-S Number: `557339920`
- Address: `128 Binh My Street, Binh My Commune, Ho Chi Minh City`

`NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC`, related repository branding, and associated product presentation in this repository are proprietary identifiers used for this solution.

`NVIDIA`, the `NVIDIA` logo, `DGX`, `CUDA`, and other NVIDIA product or program names are trademarks and/or registered trademarks of **NVIDIA Corporation** and its affiliates in the United States and other countries.

Any reference to NVIDIA hardware, software, platforms, runtimes, or ecosystem technologies in this repository is provided solely to describe compatibility, deployment requirements, or integration context.

No statement in this repository should be interpreted as:

- granting any license to use NVIDIA trademarks except for lawful nominative reference;
- implying sponsorship, endorsement, certification, partnership, or approval by NVIDIA Corporation, unless such relationship is expressly stated in writing; or
- transferring any ownership in the names, logos, trade dress, or brand assets of Pho Tue SoftWare And Technology Solutions Joint Stock Company, NVIDIA Corporation, or any other third party.

The short product name `NVIDIA AI Hub` and the detailed product name `NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC` both refer to the same software solution described in this repository.

All other trade names, trademarks, service marks, logos, and brand features mentioned in this repository remain the property of their respective owners.

For controlling legal terms, review [`LICENSE`](./LICENSE), [`NOTICE`](./NOTICE), [`COMMERCIAL-LICENSE.md`](./COMMERCIAL-LICENSE.md), [`docs/licensing.md`](./docs/licensing.md), [`docs/legal-notice.md`](./docs/legal-notice.md), and the Vietnamese-language version [`docs/legal-notice.vi.md`](./docs/legal-notice.vi.md).

## License

This repository is licensed for **strictly non-commercial use** under the terms of [`LICENSE`](./LICENSE).

Copyright (c) 2026 HiTechCloud by Pho Tue SoftWare Solutions JSC.

Commercial use, client delivery, paid services, SaaS distribution, marketplace redistribution, and other revenue-generating usage require separate written permission from the copyright holder. See [`COMMERCIAL-LICENSE.md`](./COMMERCIAL-LICENSE.md) and [`docs/licensing.md`](./docs/licensing.md).

## Project documents

[License](LICENSE) · [Commercial licence](COMMERCIAL-LICENSE.md) · [Notices](NOTICE) · [Security policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md)
