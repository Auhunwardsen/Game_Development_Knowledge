# Asset sources: free packs across game development

Where to get premade assets for every part of a game, so a project builds on top of them or learns from them instead of starting from scratch. These are **source lists**, not downloads: nothing here is fetched, bundled or tracked by this repository.

Read the license on the page of the **individual file** before using it, and record it in the game's asset record (`harness/schemas/asset-record.schema.json`, with `source`, `license`, `url` and a hash). Never put a downloaded pack into this public repository (see [the rights rules](../harness/datasets/NOTICE.md)). Download only the one asset the current scene needs, keep it out of Git or in the game's own LFS, and delete raw downloads once imported.

## License key

| Mark | Meaning |
|---|---|
| **CC0** | Public domain dedication; no conditions, no attribution needed (credit is still good practice). |
| **OFL** | SIL Open Font License: free to use, embed and ship; do not sell the font by itself. |
| **BY / BY-SA** | Credit required; SA also requires derivatives to use the same license. |
| **Mixed** | The license differs per file or per pack. Filter for CC0 or check each file; never assume. |
| **Check** | No blanket site license was confirmed here; read the file page before use. |

## 3D models and props

| Source | Covers | License | Note |
|---|---|---|---|
| [Quixel Megascans & Megaplants (Fab)](https://www.fab.com/) | photoreal scanned 3D props, modular kits, decals, Megaplants foliage | **Fab Standard** (free Nov 2026+) | Cross-engine commercial shipping & AI model training permitted on newly claimed Fab assets (unlike MetaHuman's no-AI-training rule). Re-claim legacy Quixel Bridge downloads on Fab before non-UE use. |
| [Poly Haven](https://polyhaven.com/models) | props, furniture, tools, nature | **CC0** | Also textures and HDRIs. `harness/datasets/fetch_cc0.py --asset NAME --out DIR` fetches one at 1K. |
| [Kenney](https://kenney.nl/assets) | modular kits, characters, props, interface, audio | **CC0** | Whole-kit style; good starting shapes. |
| [Quaternius](https://quaternius.com/) | low-poly characters, creatures, environments | **Mixed** | Each kit names CC0 or its own QAL, which forbids reselling the kit. |
| [ambientCG](https://ambientcg.com/) | PBR materials, some models and atlases | **CC0** | |
| [OpenGameArt](https://opengameart.org/) | models, sprites, audio, tilesets | **Mixed** (CC0, CC-BY, CC-BY-SA, OGA-BY, WTFPL) | Filter by license on the search page. |
| [Sketchfab](https://sketchfab.com/) | scans, props, characters | **Mixed** | Filter to CC0 / downloadable, then check the file. |
| [Blend Swap](https://www.blendswap.com/) | Blender scenes and props | **Mixed** | Filter by CC0. |
| [Smithsonian Open Access](https://www.si.edu/openaccess) | real-object scans for scale | **Mixed** | Only items marked CC0 are free of conditions. |
| [The Base Mesh](https://thebasemesh.com/) | plain human base meshes at real scale | **Check** | Good for proportions. |
| [Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets) | small reference glTF files for pipeline tests | **Mixed** | Per-model license file in the repo. |

## Digital humans and parametric characters

See [MetaHuman and digital humans](METAHUMAN_AND_DIGITAL_HUMANS.md) for full plugin paths, `LODSync` budgets, `Mutable` wardrobe anti-clipping, and mandatory no-AI-training guardrails.

| Source | Covers | License | Note |
|---|---|---|---|
| [MetaHuman Creator (UE 5.6–5.9)](https://www.metahuman.com/license) | photoreal parametric humans, RigLogic `.dna`, Animator facial/audio solve | **UE-EULA** (free <\$1M rev; any engine allowed in 5.6+) | **Strict no-AI-training prohibition.** Legacy <=5.5 & `City Sample` packs remain **UE-Only**. |
| [Game Animation Sample (GASP)](https://www.unrealengine.com/blog/game-animation-sample) | 900+ mocap clips, Pose Search Motion Matching, Chooser, MetaHuman retargets | **UE-EULA** | Commercial UE projects allowed; no AI dataset training. |
| [MPFB2 (MakeHuman for Blender)](https://github.com/makehumancommunity/mpfb2) | cross-engine parametric human meshes, rigs, `MHCLO` clothes, skins | **CC0** (output & bundled assets; code GPL-3.0) | Cleanest zero-royalty digital human source for Godot, Unity and UE5. |
| [CharMorph](https://github.com/Upliner/CharMorph) | Blender human morphing & Rigify face rig | **CC0** (`Vitruvian`) / **CC-BY** (`Antonia`, `Reom`) | **Avoid `MB-Lab` base meshes (AGPL-3.0)** in proprietary commercial games. |

## Textures, materials and HDRIs

| Source | Covers | License | Note |
|---|---|---|---|
| [Poly Haven](https://polyhaven.com/textures) | PBR textures and [HDRIs](https://polyhaven.com/hdris) | **CC0** | Up to 8K; prefer 1K–2K per the production standard. |
| [ambientCG](https://ambientcg.com/) | PBR materials, ground, surfaces | **CC0** | |
| [cc0-textures.com](https://cc0-textures.com/) | tileable textures | **CC0** | |
| [Texture Ninja](https://texture.ninja/) | photographic texture images | **CC0** | |
| [ShareTextures](https://www.sharetextures.com/) | PBR materials | **Check** | Read the per-pack terms. |

## Animations and motion

| Source | Covers | License | Note |
|---|---|---|---|
| [Mixamo](https://www.mixamo.com/) | humanoid locomotion, combat, emotes | **Check** (Adobe account terms) | Free with an Adobe account; read the terms before shipping. |
| [Quaternius](https://quaternius.com/) | stylized character animation sets | **Mixed** | Same QAL caveat as models. |
| [Carnegie Mellon CMU Mocap](http://mocap.cs.cmu.edu/) | BVH motion capture clips | **Check** | Academic dataset; read its use terms. |
| [100STYLE](https://www.100style.com/) | locomotion style clips | **Check** | Read the per-clip terms. |
| [Truebones](https://truebones.gumroad.com/) | mocap clip packs | **Check** | |
| [Poly Haven](https://polyhaven.com/) | none (no rigs) | — | Use it for props, not motion. |

## 2D: sprites, tilesets, pixel art

| Source | Covers | License | Note |
|---|---|---|---|
| [Kenney](https://kenney.nl/assets) | tiles, sprites, UI, backgrounds | **CC0** | Many packs; consistent style. |
| [OpenGameArt](https://opengameart.org/) | tilesets, sprites, pixel art | **Mixed** | Filter by license. |
| [itch.io free assets](https://itch.io/game-assets/free) | tiles, sprites, UI, fonts | **Mixed** | License is per creator; read the pack page. |
| [Lospec palette list](https://lospec.com/palette-list) | pixel-art palettes | **Check** | Palettes, not art. |
| [Piskel](https://www.piskelapp.com/) | sprite editor | Tool | Free, open source. |
| [Aseprite](https://www.aseprite.org/) | pixel-art editor | Tool (paid) | Source is available; compiled builds are paid. |
| [LibreSprite](https://libresprite.github.io/) | free fork of Aseprite | Tool | GPL. |

## UI, icons and fonts

| Source | Covers | License | Note |
|---|---|---|---|
| [Game-icons.net](https://game-icons.net/) | 4,000+ game icons | **CC BY 3.0** | Credit the authors. |
| [Kenney UI packs](https://kenney.nl/assets/category:UI) | buttons, panels, cursors | **CC0** | |
| [Google Fonts](https://fonts.google.com/) | hundreds of families | **OFL / Apache** | Check the family page; OFL is the usual one. |
| [Font Squirrel](https://www.fontsquirrel.com/) | free fonts | **Mixed** | Filter to 100% free / OFL. |
| [Font Awesome Free](https://fontawesome.com/license/free) | icon set | **CC BY 4.0** (icons) | Free tier; credit required. Fonts are under OFL; check the license page. |
| [Lucide](https://lucide.dev/) | open icon set | **ISC** | |
| [Material Symbols](https://fonts.google.com/icons) | icon font | **Apache 2.0** | |

## Audio: sound effects and music

| Source | Covers | License | Note |
|---|---|---|---|
| [Freesound](https://freesound.org/) | recordings, foley, ambience | **Mixed** | License differs per sound; filter for CC0 and note each link and license. |
| [Sonniss GDC Game Audio bundles](https://sonniss.com/gameaudiogdc) | large SFX and music libraries | **Check** (royalty-free bundle terms) | Read the bundle's license file before shipping. |
| [OpenGameArt audio](https://opengameart.org/art-search-advanced?field_art_type_tid%5B%5D=12) | SFX and music | **Mixed** | Filter by license. |
| [Kenney audio](https://kenney.nl/assets/category:Audio) | UI, impact, interface sounds | **CC0** | |
| [Free Music Archive](https://freemusicarchive.org/) | music tracks | **Mixed** | Per-track Creative Commons license. |
| [Incompetech (Kevin MacLeod)](https://incompetech.com/music/royalty-free/) | music tracks | **CC BY 4.0** | Credit required. |
| [ccMixter](http://dig.ccmixter.org/) | music and stems | **Mixed** | Per-track license. |
| [BBC Sound Effects](https://sound-effects.bbcrewind.co.uk/) | archival SFX | **Check** (BBC terms) | Read the terms; not all uses are permitted. |
| [Audacity](https://www.audacityteam.org/) | audio editor | Tool | Free, open source. |

## VFX, shaders and reference

| Source | Covers | License | Note |
|---|---|---|---|
| [Shadertoy](https://www.shadertoy.com/) | shader reference and effects | **Mixed** | Per-shader license; many are CC BY-NC-SA (non-commercial). Read before reusing. |
| [The Book of Shaders](https://thebookofshaders.com/) | shader learning | **Text: CC BY-NC-SA** | Learning material, not shippable code. |
| [Godot Shaders](https://godotshaders.com/) | Godot shader snippets | **Mixed** | Per-snippet license. |
| [Kenney Particle Pack](https://kenney.nl/assets/particle-pack) | particle sprites | **CC0** | |
| [OpenGameArt VFX](https://opengameart.org/) | sprites and effects | **Mixed** | Filter by license. |

## Tools and validators

| Tool | Use | License |
|---|---|---|
| [Blender](https://www.blender.org/) | modeling, animation, export | GPL |
| [glTF Validator](https://github.com/KhronosGroup/glTF-Validator/releases) | check exported glTF/GLB | Apache 2.0 |
| [Godot](https://godotengine.org/) | engine | MIT |
| [Unreal Engine](https://www.unrealengine.com/) | engine | EULA |
| [Unity](https://unity.com/) | engine | EULA |
| [FFmpeg](https://ffmpeg.org/) | audio and video conversion | LGPL/GPL |
| [SoX](https://sox.sourceforge.net/) | audio processing | GPL |
| [Pure Data](https://puredata.info/) | procedural audio | BSD-like |
| [FluidSynth](https://www.fluidsynth.org/) | MIDI to audio | LGPL |

## Rules when using a source

1. **License first.** Read the license on the page of the exact file. A site-wide banner is not the file's license; many libraries are mixed.
2. **Record it.** Put `source`, `license`, `url` and a hash in the game's `asset-records.json` (schema in `harness/schemas/asset-record.schema.json`).
3. **One asset at a time.** Fetch only what the current scene needs; delete raw downloads once imported or baked. Never commit a whole pack into this public repository.
4. **No generated art.** Use verified free human-made assets and native visual tools for production art; synthetic fixtures are isolated QA data only.
5. **Learn, don't copy.** Study proportions, topology and material habits from a reference; build original work. Do not redistribute a source's files as your own.
6. **Attribution.** When a license is BY or BY-SA, credit the author and keep the license text with the asset.
7. **Online tools.** Keep keys and account details out of pages and Git. If a game allows output from a generator, its record also holds the tool and version, its terms, a hash of the prompt and of the output, and who owns the inputs. A tool's own terms do not prove that the output is free to use.

This list is a reading list for people and agents. It is not `harness/datasets/sources.json`, which holds only pinned repositories that `build.py` turns into training data. Counts and licenses change; re-check before relying on a link.
