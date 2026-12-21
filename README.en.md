<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-logo.webp" />
    <img src="assets/branding/opl-autocast-assets-logo.webp" alt="OPL AutoCast Assets logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><strong>English</strong> | <a href="./README.md">中文</a></p>

<h1 align="center">OPL AutoCast Assets</h1>

<p align="center"><strong>Composable 2.5D papercut-theatre atomic props, 1:1 morph pairs, articulated skeletal rigs, and lyric-free stage audio for general-science and humanities films.</strong></p>

OPL AutoCast Assets (`v1.0.0`) is the public **2.5D Layered Cardstock Papercut Theatre (`papercut_theatre`)** companion library for [OPL AutoCast](https://github.com/gaofeng21cn/opl-autocast), shipping **530** lossless RGBA WebP cutouts (**441** reuse-safe modular/skeletal/atomic assets: **114** multi-part articulated rigs, **105** `1:1` silhouette-locked morph pairs = **210** state cutouts, and **117** single-subject atomic props across **12** scholarly categories) plus lyric-free stage audio. Built around a **4-tier composable & skeletal asset architecture** (`atomic_cutout`, `morph_pair_member`, `articulated_rig`, and frozen `composite_platter`), it enforces a **Zero-Forced-Reuse** philosophy: reuse existing atomic parts and articulated rigs when genuinely aligned, never shoehorn multi-object platters across eras, and treat bespoke per-episode asset production as a first-class workflow step.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-overview.webp" />
    <img src="assets/branding/opl-autocast-assets-overview.webp" alt="OPL AutoCast Assets architecture overview" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

| Articulated Mechanism Rig (Zhang Heng Seismoscope) | Articulated Creature Rig (Kraken / Architeuthis) | 1:1 Silhouette-Locked Morph (Lycurgus Dichroic Cup) |
| :---: | :---: | :---: |
| ![Zhang Heng seismoscope 4-pose QA board](assets/showcase/zhang_heng_seismoscope_pendulum_rig_v1_poses.webp) | ![Architeuthis Kraken 4-pose QA board](assets/showcase/architeuthis_kraken_giant_squid_rig_v1_poses.webp) | ![Lycurgus ruby backlit QA board](assets/showcase/lycurgus_dichroic_cup_ruby_backlit_qa.webp) |
| Damped inertia pendulum + hinged dragon jaw + falling ball | 4 independent phase-staggered articulated tentacles | Emerald front-lit → Ruby backlit `1.0000 IoU` silhouette lock |

[Composable Rigs & Architecture](docs/composable-rigs-and-assemblies.md) · [12-Category Coverage](docs/asset-coverage.md) · [Content-Addressed Storage](docs/media-storage.md) · [Governance & QA](docs/governance-and-review.md)

## Four-Tier Asset Architecture

Every payload is stored as a bit-verified lossless RGBA WebP (`payloads/<sha256>.webp`) and indexed across `collections/` and `schemas/`:

| Asset Tier | Collection & Schema | Stage Capability |
| --- | --- | --- |
| **Articulated Skeletal & Mechanism Rigs** (`articulated_rig`) | `collections/rigs.json` · `schemas/articulated-rig.schema.json` | Packed multi-part sprite atlas + `entries/<id>/<rev>/rig.json` joint hierarchy + 4-pose seam QA sheet (`qa/rigs/`), animated in real time via `drawArticulatedRig` (counter-rotating Antikythera gears, Zhang Heng seismoscope pendulum & ball drop, waving Kraken tentacles). |
| **1:1 Silhouette-Locked Morph Pairs** (`morph_pair_member`) | `collections/morph-pairs.json` | Joint-cropped state pairs with measured Alpha `IoU >= 0.99` (Pandora closed/hope pithos, Roman Lycurgus dichroic cup emerald/ruby) for zero-jitter in-place reveals. |
| **Single-Subject Atomic Cutouts & Modular Parts** (`atomic_cutout` / `modular_part`) | `collections/curation.json` · `collections/assemblies.json` | Clean single-artifact cutouts (Sword of Goujian, Rapa Nui Moai, Mycenaean Linear B tablet) with standardized anchor pivots for dynamic `drawComposableAssembly` slot composition. |
| **Legacy Composite Platters (Source-Locked)** (`composite_platter`) | `collections/curation.json` (`exact_source_episode_only`) | Early multi-object platters quarantined from cross-topic filler reuse by `--reuse-safe` and `audit_episode_fitness.py`. |

## Search, Fitness Audit, Packing & Staging

Requires Python 3.10 or newer:

```bash
# Query safe reusable atomic cutouts, articulated rigs, morph pairs, and assemblies
python3 tools/query_assets.py --reuse-safe --query bronze
python3 tools/query_assets.py --rigs
python3 tools/query_assets.py --morph-pairs
python3 tools/query_assets.py --assemblies

# Audit episode semantic fitness & generate a bespoke asset production plan (zero forced reuse)
python3 tools/audit_episode_fitness.py --narration /path/to/preproduction/narration.json

# Pack new atomic cutouts, 1:1 morph pairs, or multi-part articulated rigs & verify integrity
python3 tools/pack_papercut_asset.py --spec /path/to/pack_spec.json
python3 tools/verify_catalog.py

# Stage verified cutouts and rig.json specs directly into an episode project
python3 tools/query_assets.py \
  --stage-to-project /path/to/episode_project \
  --asset-id antikythera_bronze_gear_computer_rig_v1 \
  --asset-id goujian_bimetallic_diamond_bronze_sword
```

## License & Provenance

Original tooling code, schemas, and documentation are licensed under [Apache-2.0](LICENSE). Individual media payloads carry recorded SHA-256 provenance and reuse scope; see [NOTICE](NOTICE).

This public library ships universal props, composable rigs, and shared stage music only. Author-specific character rigs, cloned voice references, and private brand badges remain strictly inside private studio author vaults.
