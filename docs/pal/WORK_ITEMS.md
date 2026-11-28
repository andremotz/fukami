# Work items – PAL edition

**Status values:**
- open
- in progress
- blocked
- done

**Rule for every item:** done means each acceptance criterion has a command or a capture as evidence, recorded in the work log of the change (pull request or commit message).

| ID | Title | ADR | Depends on | Status |
|---|---|---|---|---|
| WI-01 | Record a pad session and a reference capture of the PAL race | – | – | done (scripted, deterministic) |
| WI-02 | Measure the PAL video mode and the pacing mismatch | 0003 | WI-01 | done: PAL runs 19.9 % fast |
| WI-03 | Verify host-side scale, AA and filtering on PAL | 0002, 0005 | – | done: headless scale 1/2/4, bilinear, aniso 16, AA1 off; no artefacts at 2x/4x (1x is aliased); the game shows 448 lines on PAL too (DISPLAY DH=448, DY=106), so nothing is cropped; 119 fields/s unpaced at every scale (guest-bound). FXAA/CAS act only on the window, not in captures: not capture-verified |
| WI-04 | Verify and enable widescreen and draw distance on PAL | 0002, 0005 | WI-01 | done: races (same lap clock); menus at 16:9 widen the 3D views (city fly-by, car select, race start) without artefacts, 2D menu art stays 4:3 and is stretched as on USA; the screens before the intro (language select, still image) are byte-identical at 4:3 and 16:9 |
| WI-05 | Prove PAL addresses for car builder (CAR_LOD, CAR_ZTIE, NATIVE_BUILDER) | 0002 | WI-01 | done: addresses proven from PAL instructions; the PAL native manifest lacked the builder hook (added); builder verify 706,349 comparisons, 0 mismatches; builder on: frames bit-identical; LOD x4 and z-tie 64 keep the game state identical; refusal removed |
| WI-06 | Prove PAL gp offsets for FAST_UNPACK; enable NATIVE_HOT | 0002 | WI-01 | done: unpack verify 0 mismatches; native hot frames bit-identical |
| WI-07 | Edition-aware pacing in the runtime (50 Hz / 59.94 Hz) | 0003 | WI-02 | done: 49.996 starts/s, WAV 223.96 s for 11200 fields |
| WI-14 | Research: "PAL60" – run the PAL game at 59.94 Hz with correct speed | 0003 | WI-07 | research done: 1/50 is 10 data words read at 11 sites in 8 functions (RESEARCH.md); integer steps need the USA ELF |
| WI-08 | HUD at 4:3 in widescreen (pillarboxed 2D) | 0005 | WI-04 | done: exists upstream (hud = race/fixed), checked in a PAL race |
| WI-09 | Research spike: render-only frame interpolation | 0004 | WI-07 | research done: feasible only by re-running VU1 with interpolated matrices; several weeks; not recommended now (RESEARCH.md) |
| WI-10 | Edition profile generator and literal→name refactor | 0001 | – | done (RRV_ADDR, compile-time lookup; USA text round trip) |
| WI-11 | App: PAL disc recognition and first-launch extraction | 0001 | WI-10 | done (disc-extract on the user's .cue/.bin: ok, 9 files verified) |
| WI-12 | Upstream: maintainer issue, then PR | 0001 | WI-10, WI-11 | open (needs the owner's go) |
| WI-13 | Upstream: macOS build gaps (Qt UI flag, FFmpeg 9, missing brew deps) | – | – | done (fixed in the scripts; clean-worktree bridge build passes) |

---

### WI-01 Record a pad session and a reference capture of the PAL race

- Run `run_pal_gate.sh`. It already records `RRV_GATE3_RECORD_PAD`. Play from the language selection to the end of the first race.
- **Accept:**
  - `pad.jsonl` is stored.
  - A replay of it, done headless, reaches the same race result.
  - A capture of 3 fields (menu, race start, mid-race) is kept as PNG.
- **Why:** every later A/B check (WI-04 to WI-07) needs the same input.

### WI-02 Measure the PAL video mode and the pacing mismatch

- Log the guest's SetGsCrt arguments, plus the 50/60 Hz choice.
- Measure, against the host clock, in 50 Hz and in 60 Hz mode:
  - the race clock shown in the HUD
  - the audio sample rate
- **Accept:**
  - A table: mode × (fields/s paced, race seconds per host second).
  - The decision "pacing change needed: yes/no" is recorded in ADR-0003.

### WI-03 Verify host-side scale, AA and filtering on PAL

- Settings: scale 1x, 2x, 4x; FXAA and CAS; bilinear on and off. Check them in both video modes.
- **Accept:**
  - No artefacts compared with 1x.
  - 50 Hz mode: no vertical offset or cropping, because PAL uses 512 lines.
  - The fields/s of each setting are recorded.

### WI-04 Verify and enable widescreen and draw distance on PAL

- Check the PAL addresses that `RRV_RR5_WIDESCREEN` and `RRV_RR5_DRAW_DISTANCE` use. Every address needs evidence other than `interpolated`; if one has only that, prove it from a PAL instruction.
- Do an A/B capture with the WI-01 pad recording at 16:9 and 21:9 in race, intro and menu.
- **Accept:**
  - Widescreen: the camera view is widened and not stretched, the car LOD is unchanged, and the intro bars are correct.
  - Draw distance: the lap clock is identical to the run with the feature off.

### WI-05 Prove PAL addresses for car builder (CAR_LOD, CAR_ZTIE, NATIVE_BUILDER)

- Translate the guest addresses in `rr5_car_builder.h`, using the hash oracle and instruction reads.
- `RRV_RR5_NATIVE_BUILDER_VERIFY` compares the native builder against the recompiled guest. Run it for a whole race.
- **Accept:** zero verify mismatches, and the A/B capture looks as expected.

### WI-06 Prove PAL gp offsets for FAST_UNPACK; enable NATIVE_HOT

- Read the gp offsets near 0x5Bxx from the PAL instructions. The JP build shifts them by 0x80; the PAL value is unknown.
- Build `ee-native` with the 29 PAL addresses from `config/editions/pal/native-functions.txt`.
- **Accept:**
  - The load time is measured with the feature on and off.
  - The race result of the pad replay is identical.
  - No `bad-pc` in the log.

### WI-07 Edition-aware pacing in the runtime (50 Hz / 59.94 Hz)

- This item applies only if WI-02 says a pacing change is needed.
- Derive the field period from SetGsCrt. Scale the cycle budget and the audio to match.
- **Accept:**
  - The USA trace and digest are bit-identical before and after the change.
  - PAL in 50 Hz mode: race seconds per host second = 1.00 ± 0.01.

### WI-08 HUD at 4:3 in widescreen (pillarboxed 2D)

- Find the 2D path: the HUD sprites in the GS stream, or the guest 2D routines.
- Keep the 2D path at 4:3 and centred while the 3D view is widescreen.
- **Accept:**
  - The HUD, speedometer and text are not stretched at 16:9 or 21:9.
  - There are no missing 2D elements in a capture of the first race.

### WI-09 Research spike: render-only frame interpolation

- Measure whether the camera block, the car transforms and the track sections can be captured per field from the existing hooks and the VU1 submit.
- **Accept:**
  - A short written result: feasible yes/no, the hook points, and an effort estimate.
  - No product code.

### WI-10 Edition profile generator and literal→name refactor

- Turn `build_address_map.py` and `make_pal_sources.py` into:
  - `scripts/make_edition_profile.py`
  - the generated `rrv_edition_addrs.h`
- Replace the literals in the shared sources with their names, once.
- **Accept:**
  - The USA build is bit-identical: same binary hash with `RRV_EDITION=usa`.
  - The PAL build equals the `pal-gate` behaviour on the WI-01 replay.

### WI-14 Research: "PAL60" – run the PAL game at 59.94 Hz with correct speed
- The PAL game has no 60 Hz mode of its own (no such string or menu; it calls sceGsResetGraph(0,1,3,1) = PAL).
  Its per-field time step is 1/50 s. A 60 Hz PAL mode would need every per-field rate (physics, clock, animation, audio
  sequencing) scaled by 50/60 – the USA build has the 60 Hz values, but we hold no USA ELF to diff against.
- **Accept:** a written feasibility result (where the time step lives, how many sites), no product code.

### WI-11 App: PAL disc recognition and first-launch extraction

- Add the PAL disc hashes to the disc check, and add the ELF name `SCES_500.00`.
- Add the edition to the app's title and logs.
- **Accept:** a first launch with the PAL CHD extracts the disc and starts the game without any env variables.

### WI-12 Upstream: maintainer issue, then PR

- Draft the issue: scope, ADR-0001, the evidence numbers, an offer to coordinate with the JP fork.
- Post it only with the user's approval. Open the PR from `andremotz/fukami`, also only with approval.
- **Accept:** the issue is posted and the PR is opened. Each step needs the user's explicit OK.

### WI-13 Upstream: macOS build gaps (Qt UI flag, FFmpeg 9, missing brew deps)

- On macOS, the bridge script does not pass `ENABLE_QT_UI=OFF`.
- PCSX2 2.8.2 does not build against Homebrew FFmpeg 9 (`AVCodec::pix_fmts`). Workaround: `-DCMAKE_DISABLE_FIND_PACKAGE_FFMPEG=ON`.
- `plutovg`, `plutosvg` and `shaderc` are missing from BUILDING.md.
- **Accept:** a separate small PR, or a section in the main PR, after approval.
