# Fukami for the PAL release (Ridge Racer V, Europe, SCES-50000)

This branch runs the European release of Ridge Racer V (SCES-50000, boot file `SCES_500.00`). The USA build is unchanged. A build is always for **one** edition. The edition comes from the game code you generate: the generator writes it into `generated/rr5/source-manifest.json`, and CMake picks it up (`RRV_EDITION`).

**What works:**
- Language selection, menus and races.
- 50 Hz, which is the PAL game's own speed: there is no 60 Hz mode in this release. Measured: 49.996 field starts per host second, and the audio follows at 960 samples per field.
- The internal resolution scale and the other renderer options.
- Widescreen (`RRV_RR5_WIDESCREEN`) and the 4:3 HUD in races. Lap time and speed are identical to 4:3, so the simulation is unchanged.
- Draw distance (`RRV_RR5_DRAW_DISTANCE`).
- Fast unpack: verified, with 0 mismatches against the original in a race replay.
- Native hot functions: bit-identical frames against the generated code in a race replay.
- The app recognises and unpacks the PAL disc.

- Car LOD and the car depth tie: their addresses are proven from PAL instructions. In a race replay the game state is identical, and only the cars are drawn differently.
- Native car vertex builder: 706,349 comparisons against the generated code with 0 mismatches. With the builder on, the frames are bit-identical.

Nothing is off on PAL any more. In widescreen the 2D menus keep their 4:3 artwork and are stretched, as in the USA build.

## You need

- A Mac with Apple silicon and the tools from [BUILDING.md](../../BUILDING.md) step 0.
- **Your own** Ridge Racer V PAL disc as `.cue`/`.bin` or CHD. Nothing from the game is in this repository, and nothing may be added to it.

## Build

```sh
git clone https://github.com/andremotz/fukami.git && cd fukami
git checkout pal

# 1. Dependencies (once)
python3 scripts/prepare_dependencies.py --prepare
python3 scripts/prepare_sdl.py --prepare

# 2. Get SCES_500.00 from your disc
#    Mount the .bin with any ISO tool, or convert a CHD: chdman extractcd -i rrv.chd -o rrv.cue
#    Then copy SCES_500.00 from the disc's root folder.

# 3. Generate the game code for the PAL edition (about a minute, plus the recompiler build)
python3 scripts/fukami_generate.py --edition pal --elf /path/to/SCES_500.00

# 4. Build the runtime (the first build includes about 10 minutes for the PCSX2 bridge)
scripts/build_fukami_runtime.sh HEAD fukami-pal pal

# 5. Make the app (the icon needs Pillow)
python3 -m venv build/venv-pkg && build/venv-pkg/bin/pip install pillow
build/venv-pkg/bin/python scripts/package_fukami_app.py --runtime fukami-pal --zip
```

Step 3 checks the ELF and all 1881 generated files against `config/editions/pal/`. A different disc or a different generator version stops there.

The app is written to `local/app/<VERSION>/Fukami.app`. It runs on the macOS it was built on, or newer; set `FUKAMI_MACOS_TARGET` for step 4 to support older versions. **Do not pass the app or the zip on**: they contain code compiled from the game. Everyone builds their own from their own disc. On first launch:
1. Pick your `.cue` or CHD.
2. The app checks the nine game files and unpacks them to `~/Library/Application Support/Fukami/disc-pal/`.
3. Saves go to `mc-pal/`, separate from a USA installation.

## How it works

| | |
|---|---|
| [ADR-0001](adr/0001-edition-profile-instead-of-in-place-translation.md) | Hand-written code writes guest addresses as `RRV_ADDR(<USA value>)`. A PAL build maps them at compile time from `config/editions/pal/address_map.tsv` (797 addresses, each with its evidence). |
| [ADR-0002](adr/0002-address-bound-enhancements-per-edition.md) | An enhancement that patches guest code runs on PAL only with proven addresses. |
| [ADR-0003](adr/0003-frame-pacing-follows-guest-video-mode.md) | PAL runs at 50 fields/s. With the USA timing it ran 1.199× too fast. |
| [ADR-0004](adr/0004-no-guest-speedup-for-high-frame-rates.md) | Frame rates above the game's own rate: never by speeding up the game. |
| [ADR-0005](adr/0005-resolution-and-widescreen-reuse-existing-features.md) | Resolution and widescreen reuse Fukami's existing features. |
| [WORK_ITEMS.md](WORK_ITEMS.md) | What is done and what is open. |

To refresh the profile after changing `address_map.tsv` or `gp_map.tsv`, run `python3 scripts/make_edition_profile.py emit --edition pal`.
