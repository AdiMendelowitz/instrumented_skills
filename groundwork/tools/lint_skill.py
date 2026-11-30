#!/usr/bin/env python3
"""lint_skill.py: read-only lint of a groundwork skill directory (standard library only).

CLI: python -I lint_skill.py --skill <dir> --max-skill-bytes N
     python -I lint_skill.py --selftest
Checks (one line per failure, exit 1 on any failure, else 'lint: ok' and exit 0):
  1. no U+2014 in SKILL.md, references/**, assets/templates/**
  2. no match of any non-comment line of references/style-checks.txt (case-insensitive, searched as \\b<pattern>)
     over SKILL.md, references/** (except style-checks.txt itself) and assets/templates/**
  3. SKILL.md frontmatter has name and description; description under 1,024 characters and free of the words
     I, me, my, we, our, you, your
  4. every file under references/ (recursive) appears by relative path in SKILL.md
     (files under references/profiles/ are covered by the literal references/profiles/<profile>.md)
  5. every ## and ### heading in assets/templates/*.md outside fenced blocks is followed (next non-blank line)
     by a line starting '_Why:', except the headings in HEADING_ALLOWLIST
  6. SKILL.md is at most N bytes
"""
import sys
sys.dont_write_bytecode = True
import os, argparse, re, tempfile
from pathlib import Path

DASH = "\u2014"
# file name -> headings exempt from the _Why rule: container headings whose first child is a ### heading.
HEADING_ALLOWLIST = {
    "charter.md": ["## Brief", "## Plan"],
    "raid.md": ["## Entry fields"],
}
__doc__ += "\nHeading allowlist (container headings directly followed by a ### heading): " + "; ".join(
    f"{f}: {', '.join(h)}" for f, h in HEADING_ALLOWLIST.items()) + "\n"

def text_files(skill, rel_dirs):
    out = []
    for d in rel_dirs:
        for p in sorted((skill / d).rglob("*")):
            if p.is_file() and p.suffix in (".md", ".txt", ".yaml", ".yml", ".json"):
                out.append(p)
    return out

def read(p):
    return p.read_text(encoding="utf-8", errors="replace")

def frontmatter(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return None
    fm = {}
    for line in m[1].splitlines():
        k = re.match(r"([A-Za-z_-]+):\s*(.*)$", line)
        if k:
            v = k[2].strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1].replace('\\"', '"')
            fm[k[1]] = v
    return fm

def lint(skill, max_bytes):
    skill = Path(skill)
    fails = []
    sk = skill / "SKILL.md"
    if not sk.is_file():
        return [f"SKILL.md: not found in {skill}"]
    skt = read(sk)
    scope = [sk] + text_files(skill, ["references", "assets/templates"])
    # 1 em-dash
    for p in scope:
        for n, line in enumerate(read(p).splitlines(), 1):
            if DASH in line:
                fails.append(f"{p.relative_to(skill)}:{n}: U+2014 present")
    # 2 style patterns
    sc = skill / "references" / "style-checks.txt"
    pats = [l.strip() for l in read(sc).splitlines() if l.strip() and not l.lstrip().startswith("#")] if sc.is_file() else []
    if not sc.is_file():
        fails.append("references/style-checks.txt: not found")
    for pat in pats:
        try:
            rx = re.compile(r"\b" + pat, re.I)
        except re.error as e:
            fails.append(f"references/style-checks.txt: bad pattern {pat!r}: {e}")
            continue
        for p in scope:
            if p == sc:
                continue
            for n, line in enumerate(read(p).splitlines(), 1):
                m = rx.search(line)
                if m:
                    fails.append(f"{p.relative_to(skill)}:{n}: style pattern {pat!r} matches {m[0]!r}")
    # 3 frontmatter
    fm = frontmatter(skt)
    if fm is None:
        fails.append("SKILL.md: no frontmatter")
    else:
        for k in ("name", "description"):
            if not fm.get(k):
                fails.append(f"SKILL.md: frontmatter lacks {k}")
        d = fm.get("description", "")
        if len(d) >= 1024:
            fails.append(f"SKILL.md: description is {len(d)} characters, limit is under 1,024")
        for m in re.finditer(r"\bI\b|(?i:\b(?:me|my|we|our|you|your)\b)", d):
            fails.append(f"SKILL.md: description contains the word {m[0]!r}")
    # 4 references listed
    for p in sorted((skill / "references").rglob("*")):
        if p.is_file():
            rel = p.relative_to(skill).as_posix()
            if rel not in skt:
                if rel.startswith("references/profiles/") and "references/profiles/<profile>.md" in skt:
                    continue  # profile files load through the documented <profile> placeholder
                fails.append(f"SKILL.md: does not name {rel}")
    # 5 _Why lines under template headings
    for p in sorted((skill / "assets" / "templates").glob("*.md")):
        L, fenced, allow = read(p).splitlines(), False, HEADING_ALLOWLIST.get(p.name, [])
        for i, t in enumerate(L):
            if t.startswith("```"):
                fenced = not fenced
                continue
            if fenced or not re.match(r"#{2,3} ", t) or t.strip() in allow:
                continue
            j = i + 1
            while j < len(L) and not L[j].strip():
                j += 1
            if j >= len(L) or not L[j].startswith("_Why:"):
                fails.append(f"assets/templates/{p.name}:{i + 1}: heading {t.strip()!r} has no _Why line")
    # 6 size
    n = len(sk.read_bytes())
    if n > max_bytes:
        fails.append(f"SKILL.md: {n} bytes exceeds {max_bytes}")
    return fails

def build(root, desc="Plans projects. Use when a project starts.", extra_ref=True, why=True, dash=False, banned=False, size=10):
    (root / "references").mkdir(parents=True)
    (root / "assets" / "templates").mkdir(parents=True)
    body = "references/a.md references/style-checks.txt " + ("x" * size) + (DASH if dash else "")
    (root / "SKILL.md").write_text(f'---\nname: t\ndescription: "{desc}"\n---\n\n{body}\n', encoding="utf-8")
    (root / "references" / "a.md").write_text("fine text" + (" colour color" if banned else "") + "\n", encoding="utf-8")
    (root / "references" / "style-checks.txt").write_text("# comment\ncolor\ndelve\n", encoding="utf-8")
    if extra_ref:
        (root / "references" / "sub").mkdir()
        (root / "references" / "sub" / "b.md").write_text("ok\n", encoding="utf-8")
    (root / "assets" / "templates" / "t.md").write_text("# T\n\n## H\n\n" + ("_Why: reason._\n" if why else "text\n") + "\n```yaml\n## not a heading\n```\n", encoding="utf-8")

def selftest():
    res = []
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(dir=str(Path(os.environ.get("GW_SCRATCH") or Path.home())), prefix=".gw-selftest-") as d:
        d = Path(d)
        def case(name, expect, **kw):
            root = d / name.replace(" ", "_").replace(":", "")
            build(root, **kw)
            fails = lint(root, 10000)
            ok = (not fails) if expect is None else (len(fails) == 1 and expect in fails[0])
            res.append((name, ok, "; ".join(fails)))
        case("pass fixture", None, extra_ref=False)
        case("fail: unlisted reference", "does not name references/sub/b.md")
        case("fail: em-dash", "U+2014", extra_ref=False, dash=True)
        case("fail: banned word", "style pattern", extra_ref=False, banned=True)
        case("fail: first person in description", "the word", extra_ref=False, desc="Plans my projects.")
        case("fail: missing _Why", "no _Why line", extra_ref=False, why=False)
        case("fail: description too long", "characters", extra_ref=False, desc="a " * 600)
        root = d / "size"
        build(root, extra_ref=False, size=5000)
        res.append(("fail: SKILL.md over size", any("exceeds" in f for f in lint(root, 1000)), ""))
    for n, ok, detail in res:
        print(("PASS" if ok else "FAIL") + f"  {n}" + (f"  [{detail[:90]}]" if detail and not ok else ""))
    print(f"selftest: {sum(ok for _, ok, _ in res)} passed, {sum(not ok for _, ok, _ in res)} failed")
    return 0 if all(ok for _, ok, _ in res) else 1

def main(argv=None):
    ap = argparse.ArgumentParser(prog="lint_skill.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skill", help="skill directory holding SKILL.md")
    ap.add_argument("--max-skill-bytes", type=int, help="maximum size of SKILL.md in bytes")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.skill or a.max_skill_bytes is None:
        ap.error("--skill and --max-skill-bytes are required")
    fails = lint(a.skill, a.max_skill_bytes)
    print("\n".join(fails) if fails else "lint: ok")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
