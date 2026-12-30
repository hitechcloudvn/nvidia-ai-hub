<p align="center"><img src="images/banner-en.png" alt="NVIDIA AI Hub by Pho Tue SoftWare"></p>

# NVIDIA AI Hub by Pho Tue SoftWare: showcase

**English** · [Tiếng Việt](SHOWCASE.vi.md) · [Back to README](../../README.md)

A web catalogue that installs and runs AI applications on your own NVIDIA GPU machines.

Download: [PowerPoint](nvidia-ai-hub-en.pptx) · [PDF](nvidia-ai-hub-en.pdf)

## Why a catalogue for AI applications

| Before | With this project |
| --- | --- |
| Each AI project has its own install steps | One page installs them all through Docker recipes |
| You learn too late that the GPU is too small | Requirements are compared with your machine before the install |
| Models and containers fill the disk unseen | The page shows GPU, memory, disk and temperature |

## What you can do

<img src="images/features-en.png" alt="Catalogue; Install with a click; Monitoring; Fit check; MCP server; 18 languages">

## Screenshots

**App catalogue on a machine without a GPU**

<img src="../../docs/presentation/images/shot-home.png" alt="App catalogue on a machine without a GPU">

**The same catalogue in Vietnamese**

<img src="../../docs/presentation/images/shot-home-vi.png" alt="The same catalogue in Vietnamese">

**Requirements and details of one app**

<img src="../../docs/presentation/images/shot-detail.png" alt="Requirements and details of one app">

## From the catalogue to a running app

<img src="images/flow-en.png" alt="Browse → Compare → Install → Open → Watch or stop">

## How the code is organised

| Part | What it does |
| --- | --- |
| daemon | FastAPI server: recipes, containers, monitoring, MCP |
| frontend | React and Vite interface, with an optional Electron desktop shell |
| registry/recipes | One folder for each application with its Compose file and requirements |
| deploy | Sample files for systemd, Nginx, Caddy and PM2 |
| install.sh, run.sh, check.sh | Install, start and diagnose |
| docs, planning | Guides in English and Vietnamese, plans and roadmap |

## Install and check

1. Prepare Ubuntu or Debian with a GPU driver and the NVIDIA Container Toolkit
2. Run the installer. It adds Docker, Python and Node.js when they are missing
3. Open port 9000 on the machine itself and pick a small application first
4. Put a reverse proxy with sign-in and TLS in front before you allow other machines in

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

## Before you install

- **Meant for a trusted network.** Keep it on 127.0.0.1 or behind a proxy with sign-in. It controls Docker on the machine.
- **Applications differ in maturity.** Each recipe states its status. Some are experimental and open ports of their own.
- **Linux is the main target.** Windows and macOS are documented for development, not for running GPU applications.
- **Non-commercial licence.** Business use needs written permission. Each application keeps its own licence.

## Deck preview

[<img src="images/deck-en.png" alt="Deck preview">](nvidia-ai-hub-en.pdf)
