# ADR-0005: Resolution and widescreen: reuse Fukami's existing features

- Status: Accepted
- Date: 2026-11-28

## Context

Upstream Fukami already has:

- **Internal resolution:** the GS bridge `UpscaleMultiplier` setting, shown in the menu as *scale*. The PAL gate run used 2x. This is host-side, so it is edition-independent.
- **Real widescreen:** `RRV_RR5_WIDESCREEN=16:9|16:10|21:9`.
  - It rescales the projection block in the camera build and the direct readers, keeps car LOD selection on the original value, and handles a separate intro profile.
  - The image is presented at the target ratio (`RRV_PCSX2_GS_ASPECT`).
  - 2D HUD and text are stretched by that ratio.
  - It is address-bound; on `pal-gate` the code is already translated.
- **Draw distance:** `RRV_RR5_DRAW_DISTANCE=N`. It adds the clipped section lists ahead of the camera, lowers throughput, and leaves the simulation unchanged.

## Decision

- **No new resolution or widescreen implementation.** The PAL work is to:
  - verify the translated addresses (ADR-0002)
  - enable the existing features for the PAL edition
- **Native HUD correction is a separate, later item (WI-08).** It means 2D drawn at 4:3 and pillarboxed instead of stretched. It needs its own design: identify the 2D sprite path in the GS stream or the guest 2D routines.
- **PAL-specific check:** PAL's 50 Hz mode uses a 512-line framebuffer, against 448 in NTSC. In 50 Hz mode, check scale, the field-offset correction (`OFY 0x7908->0x7900` in the bridge profile) and the aspect calculation. In 60 Hz mode the image should match USA.

## Consequences

- Fast route to "higher resolution + widescreen" on PAL (WI-03, WI-04).
- Any bug found is either a PAL address bug, which we fix, or an upstream bug, which we report.
