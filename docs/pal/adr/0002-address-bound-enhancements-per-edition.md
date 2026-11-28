# ADR-0002: Address-bound enhancements are enabled per edition, only with proven addresses

- Status: Accepted
- Date: 2026-11-28

## Context

Fukami's enhancements fall into two groups.

**Host-side, address-free.** These live in the PCSX2 GS bridge and the presentation layer, so they do not depend on the edition:
- internal resolution scale
- anti-aliasing (AA1, FXAA, CAS)
- anisotropic and texture filtering
- presentation aspect
- vsync and pacer settings

**Guest-side, address-bound.** These hook or rewrite guest functions and data:

| Variable | Feature | Where it lives |
|---|---|---|
| `RRV_RR5_WIDESCREEN` | Widescreen (projection block p[0]/p[2], intro profile) | patches.cpp |
| `RRV_RR5_DRAW_DISTANCE` | Draw distance (section lists) | patches.cpp |
| `RRV_RR5_CAR_LOD` | Car LOD | `rr5_car_builder.h` |
| `RRV_RR5_CAR_ZTIE` | Car z-tie | `rr5_car_builder.h` |
| `RRV_RR5_NATIVE_BUILDER` | Native builder | `rr5_car_builder.h` |
| `RRV_RR5_FAST_UNPACK` | Fast unpack; its gp offsets near 0x5Bxx are unknown for PAL | |
| `RRV_RR5_NATIVE_HOT` | Native hot functions (29 PAL addresses known) | `tools/ee-native` |

On `pal-gate`:
- patches.cpp was translated, so widescreen and draw distance have PAL addresses. They have not been run yet.
- `rr5_car_builder.h` and the fast-unpack offsets were not translated. Those features must stay off.

A wrong guest address does not crash cleanly. It corrupts game state silently.

## Decision

1. **Host-side features are available in every edition** without further work.
2. **Every guest-side feature declares the profile addresses it needs.** The edition profile (ADR-0001) marks a feature *available* only if all of those addresses have evidence `hash`, `instruction`, `content` or `data-hash`.
3. **Unavailable features stay off.** The menu shows them as "not available for this edition" and env variables are ignored with a log line. A PAL build never silently runs USA addresses.
4. **Acceptance for making a feature available on a new edition:**
   - Addresses are proven as above.
   - One A/B capture: feature off vs. on, same pad recording.
   - The guest simulation is unchanged where the USA feature guarantees it, for example identical lap clocks for draw distance.

## Consequences

- PAL can ship with a subset of the enhancements and gain the rest one at a time.
- The work items WI-03 to WI-06 follow from this.
