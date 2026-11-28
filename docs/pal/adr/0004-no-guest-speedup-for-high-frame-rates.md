# ADR-0004: Frame rates above 60: never by speeding up the guest

- Status: Proposed
- Date: 2026-11-28

## Context

Ridge Racer V already renders at full field rate, 59.94 fps in NTSC or PAL60 mode. Players with 120 Hz displays (ProMotion, the Steam Deck OLED at 90 Hz) ask for more. There are three ways:

| Option | What it does | Problems |
|---|---|---|
| A. Faster guest clock (a "60 fps patch" in reverse) | Run the guest at 120 fields/s | Game logic, physics, lap times and audio are tied to the field. A per-field timestep patch would have to find and scale every per-field constant. Replays and ghost data would break. Not verifiable. |
| B. Render-only interpolation | Keep the simulation at 59.94 Hz. Render an extra frame in between, from interpolated camera and object transforms. | Needs hooks in the transform/VU1 submit path for the camera block and the car and track matrices. VU1 microcode is shared by USA and PAL, so the hook points are edition-independent. Large effort, but the simulation stays exact. |
| C. Image-space frame generation | For example MetalFX frame interpolation or optical flow, after the GS output | No guest changes. Adds latency and artefacts on HUD and text, which is bad for a racing game. Platform-specific. |

## Decision (proposed)

- Option A is rejected permanently.
- Before B or C, the existing 60 fps path must be stable:
  - no dropped fields on the heavy race stretches (VU1-bound, see the upstream roadmap)
  - correct PAL pacing (ADR-0003)
- B is the preferred long-term path. It starts as a research spike (WI-09) that measures whether camera and car transforms can be captured per field.
- C may be offered as an experimental, clearly labelled option, only if B turns out to be infeasible.

## Consequences

- "More FPS" is not a short-term deliverable. Short-term work is stable 59.94 fps everywhere, including under higher internal resolution.
