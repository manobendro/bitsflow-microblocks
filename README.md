# bitsflow-microblocks

MicroBlocks support for the **BitsFlow** board (ESP32-S3, N8R8 / N16R8), plus a self-hosted web IDE on Cloudflare Pages.

- `smallvm/` – private fork of MicroBlocks (`bitsflow` branch). Remote `upstream` = official repo.
- `board/` – schematic and [pinout](board/pinout.md)
- `firmware/` – build / flash scripts
- `libraries/` – BitsFlow block libraries
- `hosting/` – web IDE build and Cloudflare Pages config
- `docs/` – [plan](docs/PLAN.md) and [source notes](docs/SOURCE_NOTES.md)

## Setup

```sh
git submodule update --init
uv venv .venv && uv pip install --python .venv platformio esptool
```

## Build stock ESP32-S3 VM (Phase 0 smoke test)

```sh
cd smallvm && ../.venv/bin/pio run -e esp32-s3
```

> Licence: MicroBlocks is MPL-2.0. Modified MicroBlocks files must have their source made available
> to users of the distributed firmware / web IDE (see docs/PLAN.md, Phase 5).
