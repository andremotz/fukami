# ADR-0001: Edition profile instead of in-place source translation

- Status: Accepted
- Date: 2026-11-28

## Context

Fukami is a static recompilation of the USA release, SLUS_200.02. Its hand-written layers hold several thousand USA guest addresses:
- patches, HLE, runtime hooks
- the stub table
- gp-relative offsets

The local `pal-gate` branch proved that the PAL release, SCES_500.00, runs. It does this by rewriting 395 literals and symbols in 17 shared source files in place. That is unacceptable upstream for three reasons:
- The USA build would change.
- Every upstream commit would need re-translation.
- Reviewers cannot see which address belongs to which edition.

The Japanese fork (mage2with-wizard/fukami) uses the same in-place approach and has the same problems.

## Decision

1. **One edition per build.** `fukami_generate.py --edition <id>` already selects the edition's ELF, config and reference manifests; this is done on the `pal-support` branch. The CMake option `RRV_EDITION=usa|pal` selects the matching generated profile. USA stays the default.
2. **Generated edition header.** `generated/editions/<id>/rrv_edition_addrs.h` is generated from `config/editions/<id>/address_map.tsv`. It has no game code, only numbers:
   - `constexpr` guest addresses with symbolic names, for example `kAddrCameraBuild`
   - gp offsets
   - section bounds
3. **Hand-written sources use names, not literals.** Each USA literal is replaced once by its symbolic name. The USA profile reproduces today's values exactly. Acceptance: the USA build is bit-identical before and after the change.
4. **Symbols of generated functions** (`sub_XXXXXXXX_0x...`) are reached through aliases emitted by the profile. Hand-written code never names a generated file directly.
5. **Every entry in `address_map.tsv` carries an evidence class:**
   - `hash`: the function was proven by SHA-256 of its rewritten body
   - `instruction`: read from a PAL instruction
   - `content`: table contents compared
   - `data-hash`
   - `interpolated`: neighbours agree, but the address itself is unproven
   - `open`

   The generator refuses an `open` entry that a compiled feature uses. `interpolated` entries are allowed only for features that are off by default (see ADR-0002).

## Consequences

- One mechanical, reviewable upstream change (literal → name) touches many files. After that, adding an edition never edits shared sources again.
- The JP edition can join with its own `address_map.tsv`. This is a real argument for the maintainer.
- The address map comes from the PAL port analysis (function alignment and a hash oracle over the generated C++); `scripts/make_edition_profile.py` turns it into the profile.
- The bit-identity of the USA build has to be checked in CI.

## Alternatives considered

- **Runtime edition switch** (one binary for both editions): rejected. The generated C++ differs per edition, about 1880 files each, so binary size doubles. Every hot path would also need an indirection.
- **Patch files applied at build time:** rejected. They are fragile against upstream changes and just as unreadable as in-place edits.

## Amendment (2026-11-28, implemented)

Point 3 is implemented differently from the plan. Sources do not get a hand-chosen name per address. Each USA literal is wrapped as `RRV_ADDR(0x2c3000u)`, which is a `consteval` lookup in `src/edition/rrv_edition.h`, and gp offsets are wrapped as `RRV_GP(...)`.

Why this way:
- The wrap is mechanical: `scripts/make_edition_profile.py wrap`.
- It keeps the original value readable in the source.
- It works in `case` labels and constant expressions.
- A missing entry is a compile error.
- In a USA build the lookup is the identity, so the USA build gets the same values as before.

**How it was checked:**
- **USA:** `make_edition_profile.py check-usa <rev>` shows that every wrapped file, with the wrappers removed, is byte-identical to its previous text. A USA binary hash cannot be compared because there is no USA ELF in this work.
- **PAL:** every expansion yields the same values as the in-place translation that was gate-tested.
- **Symbols:** generated-function names are renamed by `#define` in `src/edition/rrv_edition_symbols.h`, included by `patches.cpp` only.
- **Stub table:** each edition has its own copy, `src/edition/pal/rrv_stub_addrs.inc`.
