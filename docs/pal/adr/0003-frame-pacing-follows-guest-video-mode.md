# ADR-0003: Frame pacing follows the guest's video mode (50 Hz / 59.94 Hz)

- Status: Accepted (measured and implemented 2026-11-28, WI-02/WI-07)
- Date: 2026-11-28

## Context

The runtime paces the guest at a fixed 60000/1001 field starts per second, the NTSC rate:
- `gate3_temporal_runtime.inc`: `kPeriodNum/kPeriodDen`
- `rrv_guest_time.h`: "Exact NTSC-interlaced candidate"

That is right for the USA disc. The PAL disc asks the player for 50 Hz or 60 Hz and then programs the GS CRT mode through SetGsCrt. In 50 Hz mode, a correct PS2 produces 50 vertical blanks per second.

If the game advances its logic per field, pacing a 50 Hz game at 59.94 Hz makes it run about 20 % too fast:
- race clock
- music and SPU2 timing relative to video
- the attract demo

If the game compensates per field, the same mismatch shows up as wrong timing instead. The user's first race ran fine, but we do not yet know which mode was chosen. Assumption: the 60 Hz mode.

## Decision

1. **The build's edition fixes the video standard.** One edition per build (ADR-0001), so the standard is a compile-time choice, `src/guest-time/rrv_video_standard.h`:
   - **NTSC** (USA): 60000/1001 fields/s, 262.5 lines per field.
   - **PAL**: 50 fields/s, 312.5 lines per field. The VBlank offsets are taken from pinned PCSX2 `vSyncInfoCalc`: GSBlank 3 lines, Blank 24.5 lines.
   - These rates move together: the field period, the line period (H-SYNC alarms, HBlank timer edges) and the host pacer period.
   - The audio follows by itself: the SPU2 mixes one 48 kHz frame per 768 IOP cycles, which is 960 frames per PAL field.
2. **No 60 Hz mode exists in the PAL game.** Making PAL run at 60 Hz with correct speed would be a game modification (WI-14, research).
3. **What is not changed:**
   - The GS CRTC registers keep today's NTSC display programming. This is the picture the gate build showed correctly.
   - A capture of the real PAL CRTC register block from PCSX2 with the user's BIOS is a follow-up.
4. **Presentation:** on a 60 Hz display, 50 fields/s means one repeated refresh per 5 fields. A VRR/ProMotion display shows them evenly.

## Consequences

- A USA build compiles the identical constants (`RRV_EDITION=usa`, the default).
- Audio resampling must follow the field rate. To be checked in the SPU2 shim.

## Measurement (WI-02, 2026-11-28)

- The PAL ELF calls `sceGsResetGraph(0, 1, 3, 1)` (PAL, interlaced, frame mode) from func_0021DDF8.
- Fukami's HLE `sceGsResetGraph` only programs CRTC sync registers for NTSC (omode 2). For PAL it leaves them unprogrammed, and the runtime paces at 60000/1001 regardless.
- **The PAL release has no 60 Hz option:**
  - no menu entry in the scripted route
  - no "60Hz"/"PAL60" string in SCES_500.00
- **Race clock against fields**, from the deterministic replay `route_race1`: the HUD lap time advances exactly 3.000 s per 150 fields, i.e. 1/50 s per field. Paced at 59.94 fields/s, game time ran 59.94/50 = **1.199× real time**: race and lap clock ~20 % too fast. Whether the music tempo was affected too depends on whether it is sequenced per field or streamed; that was not checked.
- The first "60 Hz mode" assumption above is wrong. Hence the decision above: PAL runs at its own 50 Hz, and a PAL60 mode is research (WI-14).

Evidence: headless replay captures of fields 9450–10950 of the scripted route (kept locally; they contain game imagery).
