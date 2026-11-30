#!/usr/bin/env python3
"""load_bytes.py: bytes the groundwork skill loads per mode (SKILL.md plus the files that mode loads). Read-only.

CLI: python -I load_bytes.py --skill <dir> [--cap mode=N ...] [--max-skill N]
     python -I load_bytes.py --selftest
Prints a table of mode, bytes and cap. Exit 1 when any cap is exceeded or --max-skill is exceeded; 0 otherwise.
"""
import sys
sys.dont_write_bytecode = True
import os, argparse, tempfile
from pathlib import Path

T = "assets/templates/"
R = "references/"
# Mode map: mirrors the Links section of SKILL.md (keep in step when a load rule there changes).
MODES = {
    "audit": [R + "tailoring.md"],
    "retrofit": [R + "tailoring.md", R + "retrofit.md"],
    "init-t1": [R + "tailoring.md", R + "status-contract.md", T + "charter.md"],
    "init-t2": [R + "tailoring.md", R + "status-contract.md", R + "milestones-and-timeline.md", R + "raid-and-decisions.md",
                T + "brief.md", T + "plan.md", T + "raid.md", T + "decisions.md", T + "status.md"],
    "plan-status": [R + "milestones-and-timeline.md", R + "status-contract.md", R + "raid-and-decisions.md"],
    "portfolio": [R + "portfolio.md"],
    "close": [R + "close.md", R + "portfolio.md", T + "closure.md"],
}

def size(p):
    return p.stat().st_size if p.is_file() else None

def measure(skill):
    skill = Path(skill)
    base = size(skill / "SKILL.md")
    if base is None:
        raise SystemExit(f"load_bytes: {skill}/SKILL.md not found")
    out, missing = {}, []
    for mode, files in MODES.items():
        total = base
        for f in files:
            s = size(skill / f)
            if s is None:
                missing.append(f"{mode}: missing {f}")
            else:
                total += s
        out[mode] = total
    return base, out, missing

def run(skill, caps, max_skill):
    base, out, missing = measure(skill)
    bad = list(missing)
    print(f"{'mode':<12}{'bytes':>8}{'cap':>8}")
    for mode, n in out.items():
        cap = caps.get(mode)
        over = cap is not None and n > cap
        if over:
            bad.append(f"{mode}: {n} exceeds cap {cap}")
        print(f"{mode:<12}{n:>8}{(cap if cap is not None else '-'):>8}" + ("  OVER" if over else ""))
    print(f"SKILL.md    {base:>8}{(max_skill if max_skill is not None else '-'):>8}" + ("  OVER" if max_skill is not None and base > max_skill else ""))
    if max_skill is not None and base > max_skill:
        bad.append(f"SKILL.md: {base} exceeds {max_skill}")
    for b in bad:
        print("FAIL " + b)
    return 1 if bad else 0

def selftest():
    res = []
    with tempfile.TemporaryDirectory(dir=str(Path(os.environ.get("GW_SCRATCH") or Path.home())), prefix=".gw-selftest-") as d:
        root = Path(d)
        (root / "SKILL.md").write_text("x" * 100, encoding="utf-8")
        for files in MODES.values():
            for f in files:
                p = root / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("y" * 10, encoding="utf-8")
        base, out, missing = measure(root)
        res.append(("totals", out["audit"] == 110 and out["retrofit"] == 120 and out["init-t2"] == 190 and not missing))
        res.append(("no cap exceeded -> 0", run(root, {"audit": 110}, 100) == 0))
        res.append(("cap exceeded -> 1", run(root, {"audit": 109}, None) == 1))
        res.append(("max-skill exceeded -> 1", run(root, {}, 99) == 1))
        (root / "references" / "close.md").unlink()
        res.append(("missing file -> 1", run(root, {}, None) == 1))
    for n, ok in res:
        print(("PASS" if ok else "FAIL") + "  " + n)
    print(f"selftest: {sum(ok for _, ok in res)} passed, {sum(not ok for _, ok in res)} failed")
    return 0 if all(ok for _, ok in res) else 1

def main(argv=None):
    ap = argparse.ArgumentParser(prog="load_bytes.py", description=__doc__.splitlines()[0])
    ap.add_argument("--skill", help="skill directory holding SKILL.md")
    ap.add_argument("--cap", action="append", default=[], metavar="mode=N", help="byte cap for a mode (repeatable)")
    ap.add_argument("--max-skill", type=int, help="byte cap for SKILL.md alone")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.skill:
        ap.error("--skill is required")
    caps = {}
    for c in a.cap:
        k, _, v = c.partition("=")
        if k not in MODES or not v.isdigit():
            ap.error(f"bad --cap {c!r}; modes: {', '.join(MODES)}")
        caps[k] = int(v)
    return run(a.skill, caps, a.max_skill)

if __name__ == "__main__":
    sys.exit(main())
