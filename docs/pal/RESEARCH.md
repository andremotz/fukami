# PAL research notes (open work items)

These are findings, not features. Each note says what was measured and what is still missing.

## WI-14: a "PAL60" mode (PAL game at 59.94 Hz with correct speed)

**Measured** (2026-11-28, PAL ELF SCES_500.00):
- The game calls `sceGsResetGraph(0, 1, 3, 1)` (PAL) and has no 60 Hz option: no menu entry and no "60Hz" string.
- Its race clock advances 1/50 s per field.
- `.data`/`.rodata` hold the float 1/50 (0x3CA3D70A) **10 times** and 50.0f twice. The float 1/60 appears 0 times. These are likely the per-field time steps that the USA build has as 1/60.
- Integer per-field steps (counters, animation frames) cannot be found by value: the immediates 50/25 and 60/30 occur hundreds of times in unrelated code.

**What it would take:**
1. A PAL60 build would run the guest at 59.94 fields/s (the NTSC video standard), replace the 10 float constants with 1/60, and find every integer per-field step.
2. The reliable way to find the integer steps is a function-by-function comparison with the USA release. The USA ELF is not part of this work.
3. The 773 PAL functions that the hash oracle did not prove identical to USA are where the PAL changes live. The functions that read the 1/50 constants are the place to start.

**Code sites** (2026-11-28, `scripts/wp12/find_const_refs.py` in the analysis workspace; gp = 0x342C70 from crt0 at 0x200048):

| Constant | Data locations | Code sites | Functions (PAL) |
|---|---|---|---|
| 1/50 (0x3CA3D70A) | 10 (.rodata 0x324AA0, .lit4 0x33B2AC..0x33BCF4) | 11 | 0x214768, 0x2194F8, 0x2423A0, 0x244D78, 0x247D30, 0x24A280, 0x26CF20, 0x2743D8 |
| 50.0 (0x42480000) | 2 (0x30C89C, 0x324A80) | 10 (2 table reads in 0x244838, 8 inline `lui`) | 8 |
| 1/60 (0x3C888889) | 0 | 0 | – |
| 60.0 (0x42700000) | 1 (0x30C988) | 15 inline `lui` | 9 (likely angles/timers, not per-field steps) |

Every 1/50 use is a single gp-relative or `lui`+offset load. So a PAL60 build could replace these 10 data words, with no code change. What stays open are the **integer** per-field steps: frame counters and the race clock in 1/100 s. Those cannot be found by value.

**Status:**
- The float part is mechanical: 10 data words.
- The integer part needs the USA ELF as a diff reference, or a per-function audit of the 8 functions above and their callers.
- No product code.

## WI-09: render-only frame interpolation (above 50/60 fps)

**Result (2026-11-28):** feasible only as a large project, and not recommended now. No product code.

**What is available per field:**
- The camera block at 0x1DE0CB0 (PAL 0x1DE94B0): screen distance and X/Y factors. It has 9 readers, which widescreen already hooks (`kWsReaders`).
- The car vertex loop, natively in `rr5_car_builder.h`, which sees every car vertex before VU0 transforms it.
- The scenery visibility list from func_21D0B0, which draw distance hooks.

**Why that is not enough:**
- The world reaches VU1 through VIF unpacks and is projected there (VU1 microprogram). What the GS receives is already in screen space.
- A between-field image needs either of two things:
  - (a) run the render half of the guest a second time with an interpolated camera. That touches guest state: the double-buffered display list, its cursor at 0x34F8A0, and the stream pair at gp-0x5920. It therefore breaks ADR-0004.
  - (b) record each field's VU1 inputs (the microprogram, its VU memory after the unpacks, and the matrices) and re-run them host-side with interpolated matrices. The VU1 AOT code is in the runtime, so (b) is possible in principle.

**Effort for (b):**
- Record the VIF1 stream per field.
- Find the view matrix inside VU1 memory for every microprogram. The block-hash catalogue lists them.
- Run VU1 a second time into a host-only GS context, which needs a second GS state in the bridge.
- Handle the 2D/HUD passes and GS feedback such as the depth-of-field and blur copies.
- Estimate: several weeks, with a risk of artefacts on every effect that reads back the frame.

**Recommendation:**
- Keep 50 Hz on PAL.
- For higher frame rates, the NTSC/USA build at 59.94 Hz with host VRR is the practical limit.

## WI-08: HUD at 4:3 in widescreen

Fukami already has this upstream: the app setting `[display] hud = fixed | race | stretch`, which maps to `RRV_PCSX2_GS_HUD_SCALE` and `RRV_PCSX2_GS_HUD_MODE`. It runs in the GS bridge and does not depend on guest addresses. The default is `race`. For PAL it only needs a visual check (WORK_ITEMS).
