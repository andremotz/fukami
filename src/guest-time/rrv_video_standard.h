#pragma once

#include <cstdint>

// The video standard of the game edition this build runs (one edition per build, docs/pal/adr).
// It sets the guest's video clock: field period, line period and the VBlank offsets, all as
// numerators over kCycleDenominator (125) EE cycles at 294912000 cycles/s.
//
// NTSC (SLUS-20002): 60000/1001 fields/s, 262.5 lines/field, VBlank-start->GS VBlank 3.5 lines,
//   VBlank 22.5 lines.
// PAL (SCES-50000): 50 fields/s, 312.5 lines/field (15625 lines/s), GS VBlank 3 lines, VBlank 24.5
//   lines: pinned PCSX2 2.8.2 Counters.cpp vSyncInfoCalc (GSBlank 3, Blank 24.5 for PAL). The PAL
//   release has no 60 Hz mode and steps its game time 1/50 s per field, so paced at 59.94 it ran
//   1.199x too fast (docs/pal/adr/0003).
//
// Audio follows on its own: the SPU2 mixes one 48 kHz frame per 768 IOP cycles, i.e. 800.8 frames
// per NTSC field and 960 per PAL field.
// The build defines RRV_VIDEO_STANDARD_PAL for a PAL edition (CMakeLists.txt, RRV_EDITION).

namespace rrv::guest_time {

constexpr uint32_t kCycleDenominator = 125;

#if defined(RRV_VIDEO_STANDARD_PAL)
constexpr bool kVideoStandardPal = true;
constexpr uint64_t kFieldPeriodNumerator = 737280000;  // 5898240 cycles
constexpr uint64_t kLineNumerator = 2359296;           // 18874.368 cycles
constexpr uint64_t kFieldOffsetNumerator = 7077888;    // 3 lines
constexpr uint64_t kEndOffsetNumerator = 57802752;     // 24.5 lines
// Host pacing: one field start every kFieldNanosNum / kFieldNanosDen ns.
constexpr uint64_t kFieldNanosNum = 1000000000ull, kFieldNanosDen = 50ull;
constexpr const char* kVideoStandardName = "PAL 50";
#else
constexpr bool kVideoStandardPal = false;
constexpr uint64_t kFieldPeriodNumerator = 615014400;  // 4920115.2 cycles
constexpr uint64_t kLineNumerator = 2342912;           // 18743.296 cycles
constexpr uint64_t kFieldOffsetNumerator = 8200192;    // 3.5 lines
constexpr uint64_t kEndOffsetNumerator = 52715520;     // 22.5 lines
constexpr uint64_t kFieldNanosNum = 1001000000000ull, kFieldNanosDen = 60000ull;
constexpr const char* kVideoStandardName = "NTSC 60000/1001";
#endif

static_assert(kFieldPeriodNumerator * 2 == kLineNumerator * (kVideoStandardPal ? 625 : 525),
              "a field is half an interlaced frame of lines");

}  // namespace rrv::guest_time
