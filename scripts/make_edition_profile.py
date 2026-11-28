#!/usr/bin/env python3
"""Edition profile: map the USA guest addresses in Fukami's hand-written sources to another edition.

docs/pal/adr/0001-edition-profile-instead-of-in-place-translation.md. Three commands:

  emit --edition pal   write src/edition/<id>/rrv_edition_addrs.inc, rrv_edition_gp.inc and
                       rrv_edition_symbols.inc from config/editions/<id>/address_map.tsv and gp_map.tsv
                       (numbers only). Fails if a wrapped address or a used generated-function symbol
                       has no entry.
  wrap                 one-time refactor: wrap every guest-address literal of the shared sources that the
                       USA->edition maps know in RRV_ADDR(...). Idempotent.
  check-usa REV        prove the USA build unchanged: every source with RRV_ADDR/RRV_GP, with the wrappers
                       removed again (and the edition includes dropped), equals its text at REV.

A USA build (RRV_EDITION=usa) evaluates RRV_ADDR(x) to x, so it compiles the same values as before.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The shared hand-written sources that name guest addresses (game_overrides.cpp belongs to another
# game and is not listed).
FILES = [
    'src/product/patches.cpp', 'src/product/rr5_car_builder.h', 'src/product/main_product.cpp', 'src/hle/vu0_math.cpp', 'src/hle/spu2.cpp',
    'src/hle/fp_math.cpp', 'src/hle/rrv_hle.h',
    'third_party/ps2recomp/ps2xRuntime/include/ps2_runtime.h',
    'third_party/ps2recomp/ps2xRuntime/include/rrv_temporal_owner.h',
    'third_party/ps2recomp/ps2xRuntime/include/runtime/diag_counters.h',
    'third_party/ps2recomp/ps2xRuntime/src/lib/gate3_temporal_runtime.inc',
    'third_party/ps2recomp/ps2xRuntime/src/lib/Kernel/Syscalls/System.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/Kernel/Syscalls/RPC.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/Kernel/Syscalls/Interrupt.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/Kernel/Stubs/CD.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/ps2_memory.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/ps2_runtime.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp',
    'third_party/ps2recomp/ps2xRuntime/src/lib/ps2_vu1.cpp',
    'tools/pcsx2-spu2/shim/IopMem.h',
    'src/diag/rrv_guest_state_trace.h', 'src/diag/rrv_m2_guest_provenance.h', 'src/diag/rrv_m2_guest_provenance.cpp',
    'src/diag/rrv_m2p_game001_fail_closed.cpp', 'src/diag/rrv_m2p_game001_fail_closed.h',
]
SYMBOL_FILES = ['src/product/patches.cpp']  # include rrv_edition_symbols.h

# A guest address literal: code (0x200000..) or guest data (..0x1f00000), with an optional suffix.
LIT = re.compile(r'\b0x(0{0,2}(?:[23][0-9A-Fa-f]{5}|1[0-9A-Fa-f]{6}))([uUlL]*)\b')
SYM = re.compile(r'\bsub_([0-9A-F]{8})_0x[0-9a-f]+\b')
WRAP = re.compile(r'RRV_ADDR\((0x[0-9A-Fa-f]+[uUlL]*)\)')
GPWRAP = re.compile(r'RRV_GP\(([^()]+)\)')
INCLUDE = '#include "rrv_edition.h"  // RRV_ADDR / RRV_GP (game edition profile)\n'
STUB_SELECT = '#if defined(RRV_EDITION_PAL)\n#include "pal/rrv_stub_addrs.inc"\n#else\n#include "rrv_stub_addrs.inc"\n#endif\n'
SYM_INCLUDE = '#include "rrv_edition_symbols.h"  // generated-function names of the build\'s edition\n'


def load_map(edition: str) -> dict[int, tuple[int | None, str, str]]:
    rows = {}
    for line in (ROOT / 'config/editions' / edition / 'address_map.tsv').read_text().splitlines():
        if not line or line.startswith('#') or line.startswith('usa\t'):
            continue
        usa, pal, cls, evidence, _ = (line.split('\t') + [''] * 5)[:5]
        rows[int(usa, 16)] = (int(pal, 16) if pal else None, cls, evidence)
    return rows


def load_gp(edition: str) -> list[tuple[int, int, str]]:
    rows = []
    for line in (ROOT / 'config/editions' / edition / 'gp_map.tsv').read_text().splitlines():
        if not line or line.startswith('#') or line.startswith('usa\t'):
            continue
        usa, pal, where = line.split('\t')
        rows.append((int(usa, 0), int(pal, 0), where))
    return rows


def split_code(line: str) -> list[tuple[str, bool]]:
    """Split a line into (text, is_code); comments and string/char literals are not code."""
    out, i, n, cur = [], 0, len(line), ''
    while i < n:
        if line.startswith('//', i):
            out.append((cur, True)); out.append((line[i:], False)); return out
        if line[i] == '"':
            out.append((cur, True)); cur = ''
            j = i + 1
            while j < n and line[j] != '"':
                j += 2 if line[j] == '\\' else 1
            out.append((line[i:j + 1], False)); i = j + 1; continue
        if line[i] == "'" and i + 2 < n:
            j = line.find("'", i + 1)
            if j > 0:
                out.append((cur, True)); cur = ''; out.append((line[i:j + 1], False)); i = j + 1; continue
        cur += line[i]; i += 1
    out.append((cur, True))
    return out


def code_lines(text: str):
    """Yield (index, line, skip) over a source; skip = inside a block comment or a preprocessor condition."""
    in_block = False
    for i, line in enumerate(text.split('\n')):
        s = line.lstrip()
        if in_block:
            if '*/' in line:
                in_block = False
            yield i, line, True
            continue
        if s.startswith('/*') and '*/' not in s:
            in_block = True
            yield i, line, True
            continue
        yield i, line, s.startswith(('*', '#include', '#pragma', '#if', '#elif'))


def wrappable(amap, value: int) -> bool:
    entry = amap.get(value)
    return entry is not None and entry[0] is not None and entry[1] not in ('runtime', 'foreign')


def cmd_wrap(args) -> int:
    amap = load_map(args.edition)
    total = 0
    for rel in FILES:
        path = ROOT / rel
        text = path.read_text()
        lines = text.split('\n')
        count = 0
        for i, line, skip in code_lines(text):
            if skip:
                continue
            parts = []
            for chunk, is_code in split_code(line):
                if is_code:
                    def rep(mo, chunk=chunk):
                        before = chunk[:mo.start()]
                        if before.endswith('RRV_ADDR(') or not wrappable(amap, int(mo.group(1), 16)):
                            return mo.group(0)
                        nonlocal count
                        count += 1
                        return f'RRV_ADDR({mo.group(0)})'
                    chunk = LIT.sub(rep, chunk)
                parts.append(chunk)
            lines[i] = ''.join(parts)
        new = '\n'.join(lines)
        if 'RRV_ADDR(' in new or 'RRV_GP(' in new:
            new = add_include(new, INCLUDE)
        if rel in SYMBOL_FILES:
            new = add_include(new, SYM_INCLUDE)
        if new != text:
            path.write_text(new)
        total += count
        if count:
            print(f'{rel}: {count} wrapped')
    print(f'{total} address literals wrapped')
    return 0


def add_include(text: str, include: str) -> str:
    if include in text:
        return text
    lines = text.split('\n')
    last = max((i for i, l in enumerate(lines[:80]) if l.startswith('#include')), default=None)
    if last is None:
        last = next((i for i, l in enumerate(lines) if l.startswith('#pragma once')), None)
        if last is None:  # a fragment included by another source (rr5_car_builder.h by patches.cpp)
            return text
    lines.insert(last + 1, include.rstrip('\n'))
    return '\n'.join(lines)


def strip_profile(text: str) -> str:
    text = text.replace(INCLUDE, '').replace(SYM_INCLUDE, '').replace(STUB_SELECT, '#include "rrv_stub_addrs.inc"\n')
    text = WRAP.sub(lambda mo: mo.group(1), text)
    return GPWRAP.sub(lambda mo: mo.group(1), text)


def cmd_check_usa(args) -> int:
    bad = 0
    for rel in FILES:
        now = (ROOT / rel).read_text()
        if 'RRV_' not in now:
            continue
        before = subprocess.run(['git', 'show', f'{args.rev}:{rel}'], cwd=ROOT, check=True,
                                capture_output=True, text=True).stdout
        if strip_profile(now) != before:
            bad += 1
            print(f'DIFFERS: {rel}')
    print('USA round trip: ' + ('all wrapped sources equal ' + args.rev if not bad else f'{bad} files differ'))
    return 1 if bad else 0


def cmd_emit(args) -> int:
    amap = load_map(args.edition)
    out = ROOT / 'src/edition' / args.edition
    out.mkdir(parents=True, exist_ok=True)
    used, errors = set(), []
    symbols = {}
    for rel in FILES:
        for mo in WRAP.finditer((ROOT / rel).read_text()):
            value = int(re.sub(r'[uUlL]+$', '', mo.group(1)), 16)
            if not wrappable(amap, value):
                errors.append(f'{rel}: RRV_ADDR({mo.group(1)}) has no {args.edition} address')
            used.add(value)
    for rel in SYMBOL_FILES:
        text = (ROOT / rel).read_text()
        for i, line, skip in code_lines(text):
            if skip:
                continue
            for chunk, is_code in split_code(line):
                if not is_code:
                    continue
                for mo in SYM.finditer(chunk):
                    usa = int(mo.group(1), 16)
                    entry = amap.get(usa)
                    if not entry or entry[0] is None:
                        errors.append(f'{rel}:{i + 1}: {mo.group(0)} has no {args.edition} function')
                        continue
                    pal = entry[0]
                    name = f'sub_{pal:08X}_0x{pal:x}'
                    if name != mo.group(0):
                        symbols[mo.group(0)] = name
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    head = (f'// Generated by scripts/make_edition_profile.py emit --edition {args.edition} from '
            f'config/editions/{args.edition}/. Do not edit.\n')
    rows = [f'{{0x{u:x}u, 0x{amap[u][0]:x}u}},  // {amap[u][1]}, {amap[u][2]}' for u in sorted(used)]
    (out / 'rrv_edition_addrs.inc').write_text(head + '\n'.join(rows) + '\n')
    gp = load_gp(args.edition)
    (out / 'rrv_edition_gp.inc').write_text(
        head + '\n'.join(f'{{{u}, {p}}},  // {w}' for u, p, w in gp) + '\n')
    sym = [head.rstrip('\n'),
           "// The USA names of generated functions the hand-written code calls, renamed to this edition's."]
    sym += [f'#define {u} {p}' for u, p in sorted(symbols.items())]
    (out / 'rrv_edition_symbols.inc').write_text('\n'.join(sym) + '\n')
    print(f'src/edition/{args.edition}: {len(rows)} addresses, {len(gp)} gp offsets, {len(symbols)} symbols')
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('emit', 'wrap'):
        p = sub.add_parser(name)
        p.add_argument('--edition', default='pal')
    p = sub.add_parser('check-usa')
    p.add_argument('rev', help='the revision before the wrap, e.g. origin/main')
    args = ap.parse_args()
    return {'emit': cmd_emit, 'wrap': cmd_wrap, 'check-usa': cmd_check_usa}[args.cmd](args)


if __name__ == '__main__':
    raise SystemExit(main())
