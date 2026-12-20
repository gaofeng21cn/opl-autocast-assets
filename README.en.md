<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-logo.webp" />
    <img src="assets/branding/opl-autocast-assets-logo.webp" alt="OPL AutoCast Assets logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><strong>English</strong> | <a href="./README.md">中文</a></p>

<h1 align="center">OPL AutoCast Assets</h1>

<p align="center"><strong>Reusable 2.5D papercut-theatre props, landmarks, and lyric-free stage audio for general-science and humanities films.</strong></p>

OPL AutoCast Assets is the public **2.5D Layered Cardstock Papercut Theatre (`papercut_theatre`)** companion library for [OPL AutoCast](https://github.com/gaofeng21cn/opl-autocast). Every cutout is stored as a content-addressed lossless RGBA WebP (`payloads/<sha256>.webp`), audited against tri-background QA boards for zero magenta fringe and clean internal aperture knockouts, and paired with a seamless 48 kHz acoustic lyre stage loop for unconstrained-length narrative episodes.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-overview.webp" />
    <img src="assets/branding/opl-autocast-assets-overview.webp" alt="OPL AutoCast Assets architecture overview" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

| 1:1 Silhouette-Locked Reveal Pair | Classical & Archaeological Props | Maritime Trade & Botanical Exchange |
| :---: | :---: | :---: |
| ![Pandora pithos closed QA board](assets/showcase/pandora_pithos_closed_qa.webp) | ![Knossos labrys & bull fresco QA board](assets/showcase/knossos_labrys_bull_fresco_qa.webp) | ![Manila galleon & Potosi silver QA board](assets/showcase/manila_galleon_potosi_silver_pesos_qa.webp) |
| `0.9973 IoU` locked cross-dissolve silhouette | Lossless RGBA WebP with clean inner apertures | Tri-background (ivory / deep teal / walnut) verified |

[Asset Coverage](docs/asset-coverage.md) · [Content-Addressed Storage](docs/media-storage.md) · [Governance & Review](docs/governance-and-review.md)

## What's Inside

Organized under `collections/taxonomy.json` across five cross-disciplinary categories, indexed by exact SHA-256 revision in `catalog.json`:

| Category | Representative Cutouts & Stage Role |
| --- | --- |
| **Mythology & Classical Antiquity** (`mythology_antiquity`) | Prometheus torch, Pandora closed/hope pithos (`1:1` reveal pair), Athena owl & scroll, Apollo golden lyre, Medusa mirror shield, Trojan horse, Yggdrasil, Ma'at feather scale |
| **Civilization Architecture & Manuscripts** (`civilization_architecture`) | Knossos fresco, Linear B clay tablet, Uruk Ishtar Gate, Mesopotamian ziggurat & flood tablet, Egyptian Nile pylon, Phoenician cedar ship, Tea-Horse Road caravan, Neolithic cheese strainer, indigo fermentation vat & blue calico rack, Venetian velvet & bobbin-lace sumptuary scroll, Victorian arsenic-emerald gown & whalebone corset, Uruk hollow clay bulla & Lydian lion coin with tally sticks, Venetian double-entry ledger & share scroll with striped tulip, Song Jiaozi woodblock note & silver sycee with dengzi scale |
| **Cosmos, Geography & Natural Science** (`cosmos_nature`) | Chaos-to-cosmos vortex, Thera caldera & tsunami, Andean tubers basket, terraced chili peppers, tomato vine & pewter pasta plate, Tyrian murex & imperial toga, prickly-pear cochineal & scarlet coat, beaver pelt & felt top hat |
| **Engineering Mechanisms & Mobility** (`mechanisms_artifacts`) | Indian Ocean monsoon dhow & compass, Manila galleon, Canton tea clipper, Atlantic salt-cod schooner, Appert canning jar & citrus, Mocha coffee roaster, silkworm wooden loom & bamboo staff, Spinning Jenny & chintz roll, flax-wool spindle & nylon parachute, khaki trench coat & cubist camouflage helmet, Jacquard punched-card loom, treadle sewing machine & ocean shipping container, Babylonian sexagesimal sundial & decimal brass clock, medieval verge-escapement bell tower & pocket watch, gimbaled marine chronometer & steam railway timezone clock |
| **Stage Props & Lyric-Free Theatre Audio** (`stage_props_audio`) | `classical_myth_papercut_v1.wav` — 48 kHz stereo seamless classical lyre & harp loop engineered for `-stream_loop -1` sidechain-ducked longform narration |

## Getting Started

### With OPL AutoCast

Installing **OPL AutoCast** through OPL Software Center automatically pulls this companion asset extension:

```bash
opl pack install opl-autocast --json
```

### Standalone Search, Verification & Project Staging

Requires Python 3.10 or newer:

```bash
# Search by keyword or category
python3 tools/query_assets.py --query pithos
python3 tools/query_assets.py --category civilization_architecture --limit 5

# Verify every SHA-256 lossless WebP payload, QA board, and audio stem
python3 tools/query_assets.py --verify
python3 tools/verify_catalog.py

# Stage verified cutouts directly into an episode project
python3 tools/query_assets.py \
  --stage-to-project /path/to/episode_project \
  --asset-id pandora_pithos_closed \
  --asset-id pandora_pithos_hope
```

## Learn More

- [Documentation Index](docs/README.md)
- [Asset Coverage & Taxonomy](docs/asset-coverage.md)
- [Content-Addressed Storage & Private Persona Overlay](docs/media-storage.md)
- [Governance, Tri-Background QA & Licensing](docs/governance-and-review.md)

## License & Provenance

Original tooling code, schemas, and documentation are licensed under [Apache-2.0](LICENSE). Individual media payloads carry recorded SHA-256 provenance and reuse scope; see [NOTICE](NOTICE).

This public library ships universal props and shared stage music only. Author-specific character rigs, cloned voice references, and private brand badges stay strictly inside private studio author vaults.
