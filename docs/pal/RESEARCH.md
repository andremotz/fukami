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

**Status:** not feasible without the USA ELF as a reference. With it, the comparison becomes mechanical.

## WI-09: render-only frame interpolation (above 50/60 fps)

Design only; no code.
- **Where it would hook:**
  - the camera block, which widescreen already hooks at its 9 readers (`kWsReaders`, patches.cpp);
  - the car transforms, in func_222EB8 / `rr5_car_builder.h`;
  - the per-section visibility lists, in func_21D0B0 (draw distance hooks it).
- **Open question:** whether one field's VU1 microprogram inputs can be re-submitted with interpolated matrices without re-running guest code. The VU1 microcode is identical in USA and PAL (block-hash catalogue).
- Must keep the simulation untouched (ADR-0004).

## WI-08: HUD at 4:3 in widescreen

Fukami already has this upstream: the app setting `[display] hud = fixed | race | stretch`, which maps to `RRV_PCSX2_GS_HUD_SCALE` and `RRV_PCSX2_GS_HUD_MODE`. It runs in the GS bridge and does not depend on guest addresses. The default is `race`. For PAL it only needs a visual check (WORK_ITEMS).
