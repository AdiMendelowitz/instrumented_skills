#!/usr/bin/env python3
"""status_check.py: recompute the groundwork status block and diff it against STATUS.md (or CHARTER.md at T1).

Purpose: checker for the `groundwork` skill. It is read-only by default: it prints the computed block, the diff and the
integrity checks and writes no file. `--write` is the single opt-in: it replaces only the computed values of the status
block (plus `updated`) after a byte-for-byte backup; prose keys, Notes and every other byte stay as they were.
`--portfolio` is read-only unless `--write` is given with it: then it refreshes only the next milestone, next milestone
date and last touched cells of reachable rows from each project's own status block, after the same verified backup.
All input files are DATA.
Implements references/status-contract.md and references/milestones-and-timeline.md (working days, forecast and uplift,
status words) under the 0.8.0 rules R1 to R11.
Inputs in <dir>: BRIEF.md, PLAN.md, RAID.md, STATUS.md, optionally DECISIONS.md and CLOSURE.md. When none of the five T2
files exists and CHARTER.md does, the tool reads CHARTER.md at T1 (Brief, Plan, Risks and assumptions, Decisions, Status).
CLI: python -I status_check.py --project <dir> [--today YYYY-MM-DD] [--week sun-thu|mon-fri] [--json] [--write]
     python -I status_check.py --portfolio <PORTFOLIO.md> [--root-map WIN=POSIX ...] [--write [--today YYYY-MM-DD]]
     python -I status_check.py --selftest [--fixtures <dir>]
Week default: first of "Sunday to Thursday" or "Monday to Friday" named in the PLAN.md header, else mon-fri.
Exit codes: 0 no difference; 2 at least one DIFF, CHECK or portfolio finding; 3 parse or usage error (file and line
named, also --write with no status block or no free backup name); 4 --write refused because a milestone's variance
exceeds tolerance (re-baseline first); 1 self-test failure.
"""
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, json, os, re, shutil, statistics, tempfile
from datetime import date, timedelta
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]  # skills/groundwork
FIX_ROOT = str(SKILL_DIR / "evals" / "fixtures")
TPL = SKILL_DIR / "assets" / "templates" / "charter.md"
T2 = ("BRIEF.md", "PLAN.md", "RAID.md", "STATUS.md", "DECISIONS.md")
FILES = T2 + ("CLOSURE.md", "CHARTER.md")
WEEKS = {"mon-fri": (0, 1, 2, 3, 4), "sun-thu": (6, 0, 1, 2, 3)}  # date.weekday(): Monday 0 ... Sunday 6
DIMS = ("schedule", "risk", "decisions", "outcome")
WORDS = ("PLANNED", "ON TRACK", "AT RISK", "LATE", "DONE", "DROPPED")
NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
ISO = r"\d{4}-\d{2}-\d{2}"
RANK = {"green": 0, "amber": 1, "red": 2}
LABELS = ("software", "ml-research", "data-analysis", "writing", "skill-building", "personal-programme", "other")
CR_ID = re.compile(r"CR-(\d+)([a-z]?)(?:-([AE])(\d+))?")  # R2

class ParseError(Exception):
    def __init__(self, f, line, msg):
        super().__init__(f"{f}:{line}: {msg}")
        self.f, self.line, self.msg = f, line, msg

# ---------- dates and working days ----------
def sdate(v):
    """Soft date: leading ISO date of v, else None."""
    m = re.match(ISO + r"(?!\d)", (v or "").strip().strip("'\""))
    try:
        return date.fromisoformat(m.group()) if m else None
    except ValueError:
        return None

def pdate(v, f, ln):
    """Strict date: empty and 'not applicable' forms give None; anything else must be a valid ISO date."""
    v = (v or "").strip().strip("'\"")
    if not v or re.match(r"(?i)(not applicable|none|\(none)", v):
        return None
    d = sdate(v)
    if d is None:
        raise ParseError(f, ln, f"expected YYYY-MM-DD, found {v[:40]!r}")
    return d

def wd_between(a, b, wk):
    """Signed working days from a to b: exclusive of a, inclusive of b."""
    if b < a:
        return -wd_between(b, a, wk)
    return sum(1 for i in range(1, (b - a).days + 1) if (a + timedelta(i)).weekday() in WEEKS[wk])

def add_wd(a, n, wk):
    while n > 0:
        a += timedelta(1)
        n -= a.weekday() in WEEKS[wk]
    return a

def rnd(x):
    return int(x + 0.5)

def fmt(r):
    return f"{r:.2f}"[:-1] if f"{r:.2f}".endswith("0") else f"{r:.2f}"

def section(text, pat):
    """(line number, line) pairs under the first H2 whose title matches pat."""
    out, on, done = [], False, False
    for no, t in enumerate((text or "").splitlines(), 1):
        if t.startswith("## "):
            done = done or on
            on = (not done) and bool(re.search(pat, t[3:], re.I))
        elif on:
            out.append((no, t))
    return out

def fenced(lines):
    out, on = [], False
    for no, t in lines:
        on = not on if t.startswith("```") else on
        if on and not t.startswith("```"):
            out.append((no, t))
    return out

def items(lines):
    """Line-parsed list items: '- key: v' opens an item, two-space and four-space children follow."""
    out, cur, parent = [], None, None
    for no, raw in lines:
        m = re.match(r"- (\w+):\s*(.*)$", raw)
        if m:
            cur, parent = {"_line": no, "_ln": {m[1]: no}, m[1]: m[2].strip()}, None
            out.append(cur)
            continue
        m = re.match(r"( {2}| {4})(\w+):\s*(.*)$", raw)
        if m and cur is not None:
            k, v = m[2], m[3].strip()
            parent = (k if v == "" else None) if len(m[1]) == 2 else parent
            k = k if len(m[1]) == 2 or not parent else parent + "." + k
            cur[k], cur["_ln"][k] = v, no
    return out

def cells(ln):
    """Cells of one pipe-table row. As in GitHub-flavoured Markdown, '\\|' is a literal pipe inside a cell, not a separator."""
    s = ln.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", s)]

def tables(text, f):
    """Yield (header cells lower-cased, rows of (line number, cells)) for each pipe table."""
    L = (text or "").splitlines()
    for i in range(len(L) - 1):
        if L[i].startswith("|") and re.match(r"\|[\s:|-]+$", L[i + 1].strip()) and "-" in L[i + 1]:
            hdr, rows, j = [h.lower() for h in cells(L[i])], [], i + 2
            while j < len(L) and L[j].startswith("|"):
                c = cells(L[j])
                if len(c) != len(hdr):
                    raise ParseError(f, j + 1, f"table row has {len(c)} cells, header has {len(hdr)}")
                rows.append((j + 1, c))
                j += 1
            yield hdr, rows

# ---------- T1: CHARTER.md read as the five T2 files (R9) ----------
def norm(parts):
    """Lines as matched: the BOM dropped from the first, the carriage return dropped from each; indexes are unchanged."""
    return [(x.lstrip("\ufeff") if i == 0 else x).rstrip("\r") for i, x in enumerate(parts)]

def heads(lines, pre, lo, hi):
    """Fence-aware (title, heading index, end index) for each line from lo to hi that starts with pre ('## ' or '### ')."""
    out, fence = [], False
    for i in range(lo, hi):
        fence = not fence if lines[i].startswith("```") else fence
        if not fence and lines[i].startswith(pre):
            out.append([lines[i][len(pre):].strip(), i, hi])
            if len(out) > 1:
                out[-2][2] = i
    return [tuple(x) for x in out]

def find_block(parts, t1=False):
    """The one place that finds the status block: (first body index, closing fence index) in parts, or None. A block is a
    line '```yaml' (trailing blanks allowed) followed by a line starting 'updated:'. At T1 only the '## Status' section of
    CHARTER.md is searched. Reading (parse_block) and writing (rewrite) both use this span."""
    L, lo, hi = norm(parts), 0, len(parts)
    if t1:
        sec = next(((h, e) for t, h, e in heads(L, "## ", 0, len(L)) if t == "Status"), None)
        if sec is None:
            return None
        lo, hi = sec[0] + 1, sec[1]
    for i in range(lo, hi - 1):
        if re.fullmatch(r"```yaml[ \t]*", L[i]) and L[i + 1].startswith("updated:"):
            j = next((k for k in range(i + 1, hi) if L[k].startswith("```")), None)
            if j is not None:
                return i + 1, j
    return None

def from_charter(files):
    """Synthesise BRIEF, PLAN, RAID, DECISIONS and STATUS texts from CHARTER.md when no T2 file exists. Section titles match
    exactly ('## Plan', not '## Planning notes'). files['_map'] maps each synthesised line back to its CHARTER.md line."""
    ch = files.get("CHARTER.md")
    if ch is None or any(files.get(n) is not None for n in T2):
        return files
    L = norm(ch.split("\n"))
    top = {}
    for t, h, e in heads(L, "## ", 0, len(L)):
        top.setdefault(t, (h, e))
    out, maps = {**files, "_t1": True}, {}
    for n in T2:
        out[n] = None
    def put_(name, pieces, tail=""):
        out[name] = "\n".join(t for t, _ in pieces) + tail
        maps[name] = [s for _, s in pieces]
    def body(h, e):
        return [(L[i], i + 1) for i in range(h + 1, e)]
    if "Brief" in top:
        h, e = top["Brief"]
        o = next(((t, hh, ee) for t, hh, ee in heads(L, "### ", h + 1, e) if t.lower().startswith("outcome and metric")), None)
        put_("BRIEF.md", [("## Brief" if o is None else "## Outcome and metric", h + 1)] + ([] if o is None else body(o[1], o[2])), "\n" if o is None else "")
    if "Plan" in top:
        h, e = top["Plan"]
        subs = {}
        for t, hh, ee in heads(L, "### ", h + 1, e):
            subs.setdefault(t.lower(), (hh, ee))
        pieces = []
        for k, new in (("header", "Header"), ("milestones", "Milestones"), ("change records", "Change records"), ("buffer and tolerance", "Tolerance")):
            if k in subs:
                pieces += [(f"## {new}", subs[k][0] + 1)] + body(*subs[k])
        put_("PLAN.md", pieces, "\n")
    for name, title in (("RAID.md", "Risks and assumptions"), ("DECISIONS.md", "Decisions")):
        if title in top:
            put_(name, body(*top[title]))
    if "Status" in top:
        h, e = top["Status"]
        pieces, blk = body(h, e), find_block(L[h + 1:e])
        if blk is not None:
            pieces = pieces + [("", e), ("## Notes", e)] + [(L[i], i + 1) for i in range(h + 1 + blk[1] + 1, e)]
        put_("STATUS.md", pieces)
    out["_map"] = maps
    return out

def relocate(e, files):
    """At T1 a ParseError raised on a synthesised file is re-named CHARTER.md with the real line number."""
    mp = (files.get("_map") or {}).get(e.f)
    if not mp:
        return e
    return ParseError("CHARTER.md", mp[e.line - 1] if 1 <= e.line <= len(mp) else mp[0], e.msg)

# ---------- file parsers ----------
STRICT_FROM = date(2026, 12, 14)  # strict rules apply to records dated from here; earlier ones keep the 0.9.3 matcher
PLACEHOLDERS = {"pending", "awaiting", "waiting", "draft", "tbd", "todo", "name", "approver", "owner", "someone", "n/a"}  # strict rule R3

def unq(v):
    """One layer of YAML single quoting removed: a value that both starts and ends with ' loses them, and '' inside becomes '.
    Double quotes are kept, because the approval token itself is double-quoted."""
    s = v.strip()
    return s[1:-1].replace("''", "'") if len(s) >= 2 and s[0] == s[-1] == "'" else v

def _shape(v, own, rdate, today):
    """Strict rules R2 to R4 on one field value: the reason code, or '' when the value is a valid approval."""
    b = re.fullmatch(r"APPROVE change (\S+)", v.strip())
    if b:
        return "NO_ATTRIBUTION" if b[1] == own else "WRONG_ID"  # C1
    q = re.match(r'"APPROVE change ([^"]*)"', v)
    if q and q[1] != own:
        return "WRONG_ID"
    m = re.fullmatch(r'"APPROVE change ' + re.escape(own) + r'" \(([^,()]*),\s*(' + ISO + r')[^\n]*\)\s*', v)
    if not m:
        return "SHAPE"  # C3
    nm = m[1].strip()
    if not nm[:1].isalpha():
        return "NO_ATTRIBUTION"
    if PLACEHOLDERS & set(re.findall(r"n/a|[a-z]+", nm.lower())):
        return "PLACEHOLDER"
    ad = sdate(m[2])
    if ad is None:
        return "SHAPE"
    if today and ad > today:
        return "DATE_FUTURE"
    if rdate and ad < rdate:
        return "STALE"
    return ""

def _strict(it, own, rdate=None, today=None):
    """Strict rule R1: only the keys approval and confirmation are read. Returns (ok, reason code); no code when the record carries no APPROVE text."""
    vals = [unq(v) for k, v in it.items() if k in ("approval", "confirmation") and isinstance(v, str)]
    if not any("APPROVE change" in v for v in vals):
        return False, ("FIELD" if any(isinstance(v, str) and "APPROVE change" in v for v in it.values()) else "")
    first = ""
    for v in vals:
        code = _shape(v.lstrip(), own, rdate, today)
        if not code:
            return True, ""
        first = first or (code if "APPROVE change" in v else "")
    return False, first

def _legacy_approved(it, own):  # the 0.9.3 matcher, unchanged except that one layer of YAML single quotes is removed first
    """R1: a field whose key starts with approval or confirmation holds the quoted token for the record's own id, or equals the bare sentence."""
    for k, v in it.items():
        if not isinstance(v, str) or not k.startswith(("approval", "confirmation")):
            continue
        v = unq(v).lstrip()
        if v.startswith('"APPROVE change ' + own + '"') or v.strip() == "APPROVE change " + own:
            return True
    return False

def approved(it, own, rdate=None, today=None, strict_from=STRICT_FROM):
    """Records dated before strict_from, or with no date, use the 0.9.3 matcher; the rest use R1 to R6. Returns (ok, reason code)."""
    if rdate is None or rdate < strict_from:
        ok = _legacy_approved(it, own)
        if ok or not any(isinstance(v, str) and "APPROVE change" in v for v in it.values()):
            return ok, ""
        unquoted = any(isinstance(v, str) and k.startswith(("approval", "confirmation"))
                       and re.fullmatch(r"APPROVE change " + re.escape(own) + r" \(.+\)\s*", unq(v).strip()) for k, v in it.items())
        return False, ("LEGACY_UNQUOTED" if unquoted else "LEGACY")  # LEGACY_UNQUOTED: quote the token to migrate
    return _strict(it, own, rdate, today)

def cr_key(c):
    """R2: (date, number, letter, suffix kind, suffix number, position in file)."""
    return (c["date"] or date.min, c["n"], c["letter"], c["kind"], c["sn"], c["i"])

def id_rx(ids):
    """F5: pattern for the plan's own milestone ids (any id with a letter: M2, G2b, WP-1) plus M<number>; longest first, so G2 never matches inside G2b."""
    own = sorted({i for i in ids if re.search(r"[A-Za-z]", i)}, key=lambda i: (-len(i), i))
    return r"(?<!\w)(?:" + "|".join([re.escape(i) for i in own] + [r"M\d+"]) + r")(?!\w)"

def parse_plan(text, today=None, strict_from=STRICT_FROM):
    F = "PLAN.md"
    ms, crs = [], []
    for it in items(fenced(section(text, r"^milestones"))):
        ln = it["_ln"]
        d = lambda k: pdate(it.get(k), F, ln.get(k, it["_line"]))
        sv = it.get("status", "").upper()
        mm = re.match(r"\d+(?:\.\d+)?", it.get("estimate.M", ""))
        if "id" not in it:
            raise ParseError(F, it["_line"], "milestone has no id")
        rv = it.get("remaining", "").strip().strip("'\"").strip()
        rm = re.fullmatch(r"\d+(?:\.\d+)?", rv)
        if rv and not rm:
            raise ParseError(F, ln.get("remaining", it["_line"]), f"remaining must be a single number, found {rv[:40]!r}")
        pu = re.fullmatch(r"(\d+(?:\.\d+)?)(?:\s.*)?", unq(it.get("estimate.uplift", it.get("uplift", ""))).strip().strip('"'))
        pu = float(pu[1]) if pu and float(pu[1]) > 0 else None  # the plan's own uplift field (section 5: PLAN consumes the uplift)
        ms.append(dict(id=it["id"], base=d("baseline_date"), tgt=d("current_target_date"), act=d("actual_date"),
                       status=next((w for w in WORDS if sv.startswith(w)), sv), M=float(mm[0]) if mm else None,
                       basis=it.get("estimate.basis", ""), deps=it.get("dependencies", ""), line=it["_line"],
                       rem=float(rm[0]) if rm else None, ver=it.get("verified", ""), pu=pu,
                       fixed=it.get("date_type", "").strip().lower().startswith("fixed")))
    rx = id_rx(m["id"] for m in ms)
    for i, it in enumerate(items(fenced(section(text, r"^change records")))):
        if "id" not in it:
            raise ParseError(F, it["_line"], "change record has no id")
        nb = it.get("new_baseline", "")
        pairs = re.findall("(" + rx + r")\s+(" + ISO + ")", nb)
        ids, dts = re.findall(rx, it.get("milestone", "")), re.findall(ISO, nb)
        # F5: one id and one date pair up; for an id other than M<number> the date must open the value, alone or after that same id, because prose can hold another item's date
        lead = lambda i: r"[\"']?(?:" + re.escape(i) + r"\s+)?(?:baseline(?:_date)?\s+)?" + ISO
        if not pairs and len(ids) == 1 and len(dts) == 1 and (re.fullmatch(r"M\d+", ids[0]) or re.match(lead(ids[0]), nb)):
            pairs = [(ids[0], dts[0])]
        pairs = [(a, pdate(b, F, it["_ln"].get("new_baseline", it["_line"]))) for a, b in pairs]
        rd = pdate(it.get("date"), F, it["_ln"].get("date", it["_line"]))
        ok, why = approved(it, it["id"], rd, today, strict_from)
        lab = "legacy (no date)" if rd is None else ("legacy" if rd < strict_from else "")
        would = ""
        if lab and ok:
            s_ok, s_why = _strict(it, it["id"], rd, today)
            would = "" if s_ok else (s_why or "UNKNOWN")
        g = CR_ID.match(it["id"])
        crs.append(dict(id=it["id"], date=rd, pairs=pairs,
                        ok=ok, why=why, legacy=lab, would=would, n=int(g[1]) if g else 0, letter=(g[2] if g else "") or "",
                        kind=(g[3] if g else "") or "", sn=int(g[4]) if g and g[4] else 0, i=i))
    seen = set()  # strict rule R5: the first approved record of an id counts
    for c in crs:
        if c["ok"] and not c["legacy"]:  # legacy verdicts stay the 0.9.3 matcher's
            if c["id"] in seen:
                c["ok"], c["why"] = False, "DUPLICATE"
            else:
                seen.add(c["id"])
    hd = re.search(r"(?m)^date_baselined:\s*(.*)$", text)
    tol = " ".join(t for _, t in section(text, r"^tolerance"))
    m = re.search(r"(\d+)\s*(?:%|per cent|percent)\s+of M\s+or\s+(\w+)\s+working days", tol, re.I)
    tolv = (int(m[1]) / 100, int(m[2]) if m[2].isdigit() else NUM.get(m[2].lower(), 5)) if m else (0.20, 5)
    return ms, crs, sdate(hd[1]) if hd else None, tolv

def week_from(text):
    m = re.search(r"(?mi)^working_week:\s*(.*)$", text)
    scope = m[1] if m else text.split("\n## Milestones")[0]
    hits = [(x.start(), w) for w, p in (("sun-thu", "sunday to thursday"), ("mon-fri", "monday to friday"))
            for x in [re.search(p, scope, re.I)] if x]
    return min(hits)[1] if hits else None

def word(s):
    return (re.match(r"[A-Za-z]+", s) or [""])[0].upper()

def parse_raid(text):
    for hdr, rows in tables(text, "RAID.md"):
        if {"id", "type", "status", "review date"} <= set(hdr):
            out = []
            for no, c in rows:
                r = dict(zip(hdr, c))
                if word(r["status"]) not in ("OPEN", "WATCHING", "TRIGGERED", "CLOSED"):
                    raise ParseError("RAID.md", no, f"unknown status {r['status'][:30]!r}")
                out.append(dict(id=(r["id"].split() or [""])[0], type=r["type"][:1].upper(), status=word(r["status"]),
                                rev=sdate(r["review date"]), need=sdate(r.get("need-by date", "")), exp=sdate(r.get("expiry date", ""))))
            return out
    return None

def parse_decisions(text, t1=False):
    """Records from a decisions table (status and decision columns) and from '## ' blocks ('- key: v' or '### key').
    At T1 (R9) the six-column table gives ids 'row <n>' and only PROPOSED or ACCEPTED rows."""
    recs, KNOWN = [], ("PROPOSED", "ACCEPTED", "SUPERSEDED", "REJECTED")
    for hdr, rows in tables(text, "DECISIONS.md"):
        ix = lambda p: next((i for i, h in enumerate(hdr) if h.startswith(p)), None)
        si, di, ni = ix("status"), ix("decision"), ix("needed")
        if t1:
            for n, (no, c) in enumerate(rows if si is not None else [], 1):
                if word(c[si]) in ("PROPOSED", "ACCEPTED"):
                    recs.append(dict(id=f"row {n}", status=word(c[si]), need=sdate(c[ni]) if ni is not None else None))
            continue
        for no, c in (rows if si is not None and di is not None else []):
            if word(c[si]) in KNOWN:
                recs.append(dict(id=(c[di].split() or ["?"])[0], status=word(c[si]), need=sdate(c[ni]) if ni is not None else None))
    for b in ([] if t1 else re.split(r"(?m)^(?=## )", text or "")):
        f, key = {}, None
        for raw in b.splitlines()[1:]:
            h, m = re.match(r"### (.+?)\s*$", raw), re.match(r"- ([A-Za-z][\w-]*):\s*(.*)$", raw)
            if h or m:
                key = (h or m)[1].lower().replace("_", "-") if h else None
                if m:
                    f.setdefault(m[1].lower().replace("_", "-"), m[2].strip())
            elif key and raw.strip():
                f.setdefault(key, raw.strip())
                key = None
        if word(f.get("status", "")) in KNOWN:
            recs.append(dict(id=f.get("id") or (b.split()[1:2] or ["?"])[0], status=word(f["status"]), need=sdate(f.get("needed-by", ""))))
    return recs

def parse_block(text, t1=False):
    """The status block of STATUS.md (of CHARTER.md at T1, '## Status' section only), found by find_block: flat dict with
    dotted child keys, or None. Parse errors name the file and its real line."""
    if text is None:
        return None
    parts = text.split("\n")
    span = find_block(parts, t1)
    if span is None:
        return None
    out, parent = {}, None
    for k in range(span[0], span[1]):
        raw = norm(parts)[k]
        c = re.match(r"(  )?(\w+):\s*(.*)$", raw)
        if not raw.strip():
            continue
        if not c or (c[1] and parent is None):
            raise ParseError("CHARTER.md" if t1 else "STATUS.md", k + 1, "line is not 'key: value' or a two-space child key")
        out[parent + "." + c[2] if c[1] else c[2]] = c[3].strip()
        if not c[1]:
            parent = c[2] if not c[3].strip() else None
    return out

READS = ("BRIEF.md", "PLAN.md", "RAID.md", "DECISIONS.md")  # the registry files this tool reads by name

def registry(text):
    """(concept, path) for each filled entry of the registry block of STATUS.md ('registry:' then two-space children).
    The path runs to the first '.md' (so a Windows path with spaces stays whole), else it is the first word; any '#anchor'
    is removed; empty and 'not applicable' entries are skipped."""
    out, on = [], False
    for raw in (text or "").splitlines():
        if raw.rstrip() == "registry:":
            if on:  # a second 'registry:' line ends the first block; only the first block is read
                break
            on = True
            continue
        if on:
            m = re.match(r"  (\w+):\s*(.*)$", raw)
            if not m:
                break
            e = m[2].strip().strip("`'\"")
            md = re.match(r"[^`'\"#,;]*?\.md\b", e)
            v = (md[0] if md else (e.split() or [""])[0]).split("#")[0].strip().strip("`'\"")
            if v and not re.match(r"(?i)(not\b|none\b|n/a\b|\()", v):
                out.append((m[1], v))
    return out

def registry_notes(files):
    """Text-only lines for registry entries that name a file this tool reads by name (READS) when that file is not in the
    project folder, so a partial copy does not read as a project with no plan, risks or decisions. Exit code and JSON unchanged."""
    if files.get("_t1"):
        return []
    out = []
    for k, p in registry(files.get("STATUS.md")):
        n = Path(p.replace("\\", "/")).name
        if n in READS and files.get(n) is None:
            out.append(f"registry: {k} names {p}; {n} is not in the project folder, so {k} is graded as absent")
    return out

def block_of(files):
    return parse_block(files.get("CHARTER.md"), True) if files.get("_t1") else parse_block(files.get("STATUS.md"))

NUMRE = r"-?\d+(?:\.\d+)?"

def outcome_level(brief, st, closure, today):
    """R5, in order."""
    if brief is None:
        return "grey", "no brief"
    body = "\n".join(t for _, t in section(brief, r"outcome and metric") if not re.match(r"_Why:.*_\s*$", t)).strip()
    if not body or not re.search("metric", body, re.I):
        return "red", "brief has no outcome metric"
    m = re.search(r"(?m)^- Baseline:\s*(.*)$", body) or re.search(r"Baseline:\s*([^\n]*)", body)
    bm = re.search(r"unmeasured,\s*measure by (" + ISO + ")", m[1]) if m else None
    if bm and sdate(bm[1]) and sdate(bm[1]) < today:
        return "amber", f"baseline overdue since {bm[1]}"
    notes = "\n".join(t for _, t in section(st, r"^notes")) + "\n" + (closure or "")
    res = re.findall(r"(?mi)^[ \t>*-]*result:[ \t]*(.*)$", notes)
    tg = re.search(r"(?mi)^[ \t>*-]*target:[ \t]*(>=|<=|>|<|=)[ \t]*(\S+)", body) or \
        re.search(r"(?mi)^[ \t>*-]*target:[ \t]*(>=|<=|>|<|=)[ \t]*(\S+)", brief)
    if res:
        rm = re.match(r"(\S+)\s+on\s+" + ISO, res[-1].strip())
        if rm and tg and re.fullmatch(NUMRE, rm[1]) and re.fullmatch(NUMRE, tg[2]):
            x, y, op = float(rm[1]), float(tg[2]), tg[1]
            met = {">=": x >= y, "<=": x <= y, ">": x > y, "<": x < y, "=": x == y}[op]
            return ("green", f"result {rm[1]} meets target {op} {tg[2]}") if met else ("red", f"result {rm[1]} misses target {op} {tg[2]}")
        return "amber", "result recorded, not comparable with target"
    mm = re.search(r"(?m)^- Measurement date:\s*(" + ISO + ")", body) or re.search(r"\bMeasured\b[^.\n]*?(" + ISO + ")", body)
    md = sdate(mm[1]) if mm else None
    if md is None:
        return "amber", "no measurement date recorded"
    return ("amber", f"measurement due {md}") if md < today else ("grey", f"measurement due {md}")

def dep_ids(m, rx):
    """Milestone ids named in dependencies, without the milestone itself and without ids stated as 'not a dependency'."""
    txt = re.sub(rx + r"(?=[^;.\n]{0,20}\bnot a dependency)", "", m["deps"])
    return [t for t in dict.fromkeys(re.findall(rx, txt)) if t != m["id"]]

def evaluate(files, today, week=None):
    try:
        return _evaluate(files, today, week)
    except ParseError as e:
        raise relocate(e, files)

def _evaluate(files, today, week=None):
    plan, raid, dec, st = files.get("PLAN.md"), files.get("RAID.md"), files.get("DECISIONS.md"), files.get("STATUS.md")
    wk = week or (week_from(plan) if plan else None) or "mon-fri"
    ms, crs, hdr, (tpct, tdays) = parse_plan(plan, today) if plan else ([], [], None, (0.2, 5))
    byid = {m["id"]: m for m in ms}
    rx = id_rx(byid)
    eff = {m["id"]: m["base"] for m in ms}
    appr = sorted((c for c in crs if c["ok"]), key=cr_key)
    for c in appr:
        for mid, dt in c["pairs"]:
            eff[mid] = dt
    def start(m):  # actual dates only: used for the estimation ratios of DONE milestones
        cands = [hdr] if hdr else []
        for t in dep_ids(m, rx):
            d = byid.get(t)
            if d is None or d["status"] == "DROPPED":
                continue
            if d["act"] is None:
                return None, f"dependency {t} has no actual date"
            cands.append(d["act"])
        return (max(cands), "") if cands else (None, "plan has no start date")
    ratios, per = [], []
    for m in ms:
        if m["status"] != "DONE":
            continue
        s, why = start(m)
        why = ("no actual date" if m["act"] is None else "no estimate.M" if not m["M"] else why
               or ("actual date precedes start" if wd_between(s, m["act"], wk) < 0 else ""))
        if not why:
            ratios.append(wd_between(s, m["act"], wk) / m["M"])
        per.append(f"{m['id']} UNKNOWN ({why})" if why else f"{m['id']} {fmt(ratios[-1])}")
    uplift = statistics.median(ratios) if ratios else None
    um = lambda m: uplift if uplift is not None else (m["pu"] or 1.0)  # this project's median first, then the plan's own uplift field, then 1.0
    memo = {}
    def fstart(m, stack):  # R4: later of the header date, DONE dependencies' actual dates, open dependencies' forecasts
        cands = [hdr] if hdr else []
        for t in dep_ids(m, rx):
            d = byid.get(t)
            if d is None or d["status"] == "DROPPED":
                continue
            if d["status"] == "DONE":
                if d["act"] is None:
                    return None
                cands.append(d["act"])
            else:
                f = fcast(d, stack + (m["id"],))
                if f is None:
                    return None
                cands.append(f[0])
        return max(cands) if cands else None
    def fcast(m, stack=()):
        """(forecast date, note) or None when it cannot be computed."""
        if m["id"] in memo:
            return memo[m["id"]]
        res = None
        if m["id"] not in stack:
            s = fstart(m, stack)
            if s is not None and m["rem"] is not None:
                res = (add_wd(max(s, today), rnd(m["rem"] * um(m)), wk), "")
            elif s is not None and m["M"]:
                fc = add_wd(s, rnd(m["M"] * um(m)), wk)
                res = (max(fc, add_wd(today, 1, wk)), " (no remaining estimate)") if s <= today else (fc, "")
        memo[m["id"]] = res
        return res
    opens = [m for m in ms if m["status"] not in ("DONE", "DROPPED")]
    nm = min(opens, key=lambda m: (m["tgt"] or date.max, m["line"])) if opens else None
    na = "not applicable: no open milestone"
    unplanned = "" if (files.get("CLOSURE.md") or "").strip() else ", next horizon unplanned"
    nxt, var, ml, over = dict(id=na + unplanned, baseline_date=na, current_target_date=na, forecast_date=na), na, [], []
    for m in opens:  # R3: every open milestone gets a status word
        b, t = eff.get(m["id"]), m["tgt"]
        if b is None or t is None:
            raise ParseError("PLAN.md", m["line"], f"open milestone {m['id']} lacks a baseline or current target date")
        v, tol, f = wd_between(b, t, wk), (0 if m.get("fixed") else max(tpct * (m["M"] or 0), tdays)), fcast(m)
        fd = f[0] if f else None
        w, lv, why = (("LATE", "red", f"target {t} passed with no actual date") if t < today else
                      ("LATE", "red", f"variance +{v} exceeds tolerance {tol:g}") if v > tol else
                      ("AT RISK", "amber", f"target {v} working days after baseline") if v > 0 else
                      ("AT RISK", "amber", f"forecast {fd} passes baseline {b}") if fd and fd > b else
                      ("PLANNED" if m["status"] == "PLANNED" else "ON TRACK", "green", ""))
        if v > tol:
            over.append(m["id"])
        ml.append(dict(id=m["id"], word=w, level=lv, why=why, variance=v, tolerance=tol, baseline=str(b), target=str(t),
                       forecast=(f"{fd}" + (" (forecast basis: none)" if uplift is None and m["pu"] is None else "") + f[1]) if f else
                       "not applicable: no start date or estimate"))
        if m is nm:
            nxt = dict(id=m["id"], baseline_date=str(b), current_target_date=str(t), forecast_date=ml[-1]["forecast"])
            var = "0" if v == 0 else f"{v:+d}"
    worst = max((x["level"] for x in ml), key=RANK.get) if ml else None
    sched = ("grey", "no open milestone") if not ml else (worst, ", ".join(
        f"{x['id']} {x['word']}" + (f", {x['why']}" if x["why"] else "") for x in ml if x["level"] == worst))
    rows = parse_raid(raid) if raid else None
    live = [r for r in rows or [] if r["status"] != "CLOSED"]
    red = [r["id"] for r in rows or [] if r["status"] == "TRIGGERED" or (r["type"] == "D" and r["need"] and r["need"] < today and r["status"] != "CLOSED")]
    amb = [r["id"] for r in live if r["status"] in ("OPEN", "WATCHING") and r["rev"] and r["rev"] < today]
    amber = ([", ".join(amb) + " past review date"] if amb else []) + \
        [f"{r['id']} no review date" for r in live if r["id"] not in red and r["rev"] is None] + \
        [f"{r['id']} expired {r['exp']}" for r in live if r["type"] == "A" and r["exp"] and r["exp"] < today and r["id"] not in red]
    risk = (("grey", "no RAID register") if not rows else ("red", ", ".join(red)) if red else
            ("amber", ", ".join(amber)) if amber else ("green", f"{len(live)} live, none past review"))
    recs = parse_decisions(dec, bool(files.get("_t1"))) if dec else []
    pend = [r for r in recs if r["status"] == "PROPOSED"]
    late = [r for r in pend if r["need"] and r["need"] < today]
    soon = [r for r in pend if not r["need"] or wd_between(today, r["need"], wk) <= 5]
    decs = (("grey", "no decision record") if not recs else
            ("red", ", ".join(f"{r['id']} needed by {r['need']}" for r in late)) if late else
            ("amber", ", ".join(f"{r['id']} {r['need'] or 'no needed-by date'}" for r in soon)) if soon else
            ("green", f"{len(pend)} pending"))
    dated = [r["need"] for r in pend if r["need"]]
    oldest = str(min(dated)) if dated else ("not applicable: no needed-by date" if pend else "not applicable: none pending")
    health = dict(zip(DIMS, (sched, risk, decs, outcome_level(files.get("BRIEF.md"), st, files.get("CLOSURE.md"), today))))
    lvl = next(x for x in ("red", "amber", "grey", "green") if any(health[d][0] == x for d in DIMS))
    health["overall"] = (lvl, ", ".join(d for d in DIMS if health[d][0] == lvl))
    unb = [m["id"] for m in ms if not m["basis"] or re.match(r"NONE\b", m["basis"], re.I)]
    def unverified(v):  # R7: empty, '' or "", or 'not applicable' without ': <reason>'
        v = v.strip()
        q = re.fullmatch(r"([\"'])(.*)\1", v)
        v = q[2].strip() if q else v
        return not v or bool(re.match(r"(?i)not applicable", v) and not re.match(r"(?i)not applicable\s*:\s*\w", v))
    checks = [f"CHECK: {m['id']} DONE without verified date" for m in ms if m["status"] == "DONE" and unverified(m["ver"])]  # R7
    both = [n for n in T2 if files.get(n) is not None] if not files.get("_t1") and files.get("CHARTER.md") is not None else []
    if both:  # a CHARTER.md beside T2 files: the T2 files win and the leftover is flagged
        checks.insert(0, f"CHECK: both CHARTER.md and {', '.join(both)} present; T2 files used")
    return dict(updated=str(today), week=wk, health={k: list(v) for k, v in health.items()}, next_milestone=nxt,
                variance_working_days=var, per_done_milestone=", ".join(per) or "none",
                running_median=fmt(uplift) if uplift is not None else "none", decisions_pending=str(len(pend)),
                oldest_needed_by=oldest, risks_open=", ".join(f"{r['id']} {r['status']}" for r in live) or "none",
                last_change_record=appr[-1]["id"] if appr else "none", unbased_estimates=", ".join(unb) or "none",
                milestones=ml, over=over, checks=checks)

# ---------- report, diff, --write, --portfolio, CLI ----------
def render(r):
    h, n, w = r["health"], r["next_milestone"], "(not computed: writer prose)"
    L = [f"updated: {r['updated']}", f"position: {w}", "health:"] + [f"  {k}: {h[k][0]} | {h[k][1]}" for k in (*DIMS, "overall")]
    L += ["next_milestone:"] + [f"  {k}: {v}" for k, v in n.items()]
    L += [f"variance_working_days: {r['variance_working_days']}", "estimation_ratio:", f"  per_done_milestone: {r['per_done_milestone']}",
          f"  running_median: {r['running_median']}"]
    L += [f"{k}: {r[k]}" for k in ("decisions_pending", "oldest_needed_by")] + [f"changed_since_last: {w}", f"risks_open: {r['risks_open']}", f"blockers: {w}"]
    return L + [f"{k}: {r[k]}" for k in ("last_change_record", "unbased_estimates")]

def computed(r):
    """R8 and R10: every computed key of the block as (dotted key, full value, compared by level only)."""
    h, n = r["health"], r["next_milestone"]
    out = [(f"health.{k}", f"{h[k][0]} | {h[k][1]}", True) for k in (*DIMS, "overall")]
    out += [(f"next_milestone.{k}", n[k], False) for k in ("id", "baseline_date", "current_target_date", "forecast_date")]
    out += [("variance_working_days", r["variance_working_days"], False), ("estimation_ratio.per_done_milestone", r["per_done_milestone"], False),
            ("estimation_ratio.running_median", r["running_median"], False)]
    return out + [(k, r[k], False) for k in ("decisions_pending", "oldest_needed_by", "risks_open", "last_change_record", "unbased_estimates")]

def is_init(cur):
    """An init block: every dimension and overall read 'grey | not yet assessed' and changed_since_last reads 'first status'."""
    return cur is not None and cur.get("changed_since_last", "").strip() == "first status" and \
        all(cur.get(f"health.{k}", "").strip() == "grey | not yet assessed" for k in (*DIMS, "overall"))

def diffs(r, cur, init_ok=False):
    """init_ok (check mode only): an init block is a valid first status, so its health lines are not compared; every other
    computed key still is. --write passes False, so it still replaces the placeholder health lines."""
    if cur is None:
        return ["status_block: STATUS has none | rules give the block above"]
    skip = init_ok and is_init(cur) and all(r["health"][k][0] in ("green", "grey") for k in DIMS)
    xs = [(k, "(absent)" if cur.get(k) is None else cur[k].split("|")[0].strip().lower() if lvl else cur[k].strip(),
           v.split("|")[0].strip() if lvl else v) for k, v, lvl in computed(r) if not (skip and k.startswith("health."))]
    return [f"{k}: STATUS has {x} | rules give {y}" for k, x, y in xs if x != y]

def load(d):
    return {n: (Path(d) / n).read_text(encoding="utf-8-sig", errors="replace") if (Path(d) / n).is_file() else None for n in FILES}

def rewrite(raw, r, t1=False):
    """R10: replace the computed values (and updated) inside the status block of raw text; every other byte is kept.
    The block is the span find_block gives, the same one parse_block reads."""
    vals = {"updated": r["updated"], **{k: v for k, v, _ in computed(r)}}
    parts, seen, name = raw.split("\n"), set(), "CHARTER.md" if t1 else "STATUS.md"
    span = find_block(parts, t1)
    if span is None:
        raise ParseError(name, 0, "no status block (a yaml block whose first line is 'updated:')")
    k0, parent = span[0], None
    for j in range(span[0], span[1]):
        ln = parts[j]
        eol = "\r" if ln.endswith("\r") else ""
        c = re.match(r"(  )?(\w+):([ \t]*)(.*?)\r?$", ln)
        if not c:
            continue
        key = parent + "." + c[2] if c[1] else c[2]
        if not c[1]:
            parent = c[2] if not c[4].strip() else None
        if key in vals:
            seen.add(key)
            parts[j] = f"{c[1] or ''}{c[2]}:{c[3] or ' '}{vals[key]}{eol}"
    miss = sorted(set(vals) - seen)
    if miss:
        raise ParseError(name, k0 + 1, f"status block lacks computed key {miss[0]}; add it by hand, then run again")
    return "\n".join(parts)

def free_backup(t, today):
    for n in [""] + [f"-{i}" for i in range(2, 10)]:
        b = t.parent / f"{t.name}.bak-{today}{n}"
        if not b.exists():
            return b
    return None

def write_mode(project, today, week):
    """R10 --write: returns the exit code; writes nothing on every refusal."""
    try:
        files = from_charter(load(project))
        t1 = bool(files.get("_t1"))
        t = Path(project) / ("CHARTER.md" if t1 else "STATUS.md")
        if t.is_symlink():
            print(f"parse error: {t.name} is a symlink; refusing to replace the link, write to the real file", file=sys.stderr)
            return 3
        r = evaluate(files, today, week)
        old = t.read_bytes() if t.is_file() else b""
        text = old.decode("utf-8")
        cur = parse_block(text, t1)
    except (ParseError, UnicodeDecodeError) as e:
        print(f"parse error: {e}", file=sys.stderr)
        return 3
    if cur is None:
        print(f"parse error: {t.name} has no status block; run groundwork status to create it", file=sys.stderr)
        return 3
    for x in registry_notes(files):
        print(x, file=sys.stderr)  # stderr: the --write stdout contract stays as it was
    if r["over"]:
        print(f"REFUSED: re-baseline needed for {', '.join(r['over'])}; run groundwork status")
        return 4
    if r["checks"]:
        print("\n".join(r["checks"]))
        return 2
    d = diffs(r, cur)
    if not d:
        print("no change")
        return 0
    try:
        new = rewrite(text, r, t1).encode("utf-8")
    except ParseError as e:
        print(f"parse error: {e}", file=sys.stderr)
        return 3
    bak = free_backup(t, today)
    if bak is None:
        print(f"parse error: {t.name}.bak-{today} to -9 all exist; remove one and run again", file=sys.stderr)
        return 3
    with open(bak, "xb") as f:
        f.write(old)
    if Path(bak).read_bytes() != old:
        print(f"parse error: backup {bak} does not match the original; nothing written", file=sys.stderr)
        return 3
    # Direct write after a verified backup: no temporary file, because a Cowork connected folder
    # refuses deletes and renames over an existing file, which would strand a temp file.
    with open(t, "r+b") as f:
        f.write(new)
        f.truncate()
        f.flush()
        os.fsync(f.fileno())
    if t.read_bytes() != new:
        print(f"parse error: read-back of {t.name} differs; restore from {bak}", file=sys.stderr)
        return 3
    print("\n".join(d))
    print(f"backup: {bak}")
    print(f"md5: {hashlib.md5(new).hexdigest()}")
    print("reminder: update position and changed_since_last by hand if they moved")
    return 0

def scratch_root():
    """Selftest scratch: GW_SCRATCH, else the home folder; never the skill folder or an OS temp folder."""
    import os as _os
    from pathlib import Path as _P
    return str(_P(_os.environ.get("GW_SCRATCH") or _P.home()))

def check_mode(project, today, week, as_json):
    try:
        files = from_charter(load(project))
        r = evaluate(files, today, week)
        d = diffs(r, block_of(files), True)
    except ParseError as e:
        print(f"parse error: {e}", file=sys.stderr)
        return 3
    if as_json:
        print(json.dumps(dict(computed=r, diff=d, checks=r["checks"]), indent=2))
    else:
        print(f"groundwork status check: project={project} today={today} week={r['week']}\n")
        print("\n".join(render(r)))
        if r["checks"]:
            print("\n" + "\n".join(r["checks"]))
        if registry_notes(files):  # text report only, like strict rule R6
            print("\n" + "\n".join(registry_notes(files)))
        if files.get("PLAN.md"):  # strict rule R6: text report only
            cl = parse_plan(files["PLAN.md"], today)[1]
            bad = [c for c in cl if c["why"]]
            lg = [c for c in cl if c["legacy"]]
            wf = [c for c in lg if c["would"]]
            hint = lambda c: f" (migrate: put the token in double quotes, \"APPROVE change {c['id']}\" (Name, date ...))" if c["why"] == "LEGACY_UNQUOTED" else ""
            print("\n" + "\n".join([f"approval rejected: {c['id']} {c['why']}{hint(c)}" for c in bad]
                                    + [f"legacy: {c['id']} would fail {c['would']}" for c in wf]
                                    + [f"approvals: {sum(c['ok'] for c in cl)} accepted, {len(bad)} rejected ({len(lg)} under legacy rules, {len(wf)} of them would fail the new rules)"]))
        print("\nDIFF" + ("" if d else ": none"))
        print("\n".join(d))
    return 2 if d or r["checks"] else 0

def resolve_root(cell, maps):
    """R11: the project path cell through the first matching WIN=POSIX prefix; backslashes become slashes."""
    p = (cell or "").strip().strip("`").replace("\\", "/")
    if not p or p.lower().startswith("unknown"):
        return None
    for win, posix in maps:
        w = win.replace("\\", "/").rstrip("/")
        if p.lower() == w.lower() or p.lower().startswith(w.lower() + "/"):
            return Path(posix) / p[len(w):].lstrip("/")
    return Path(p)

REFRESH = ("next milestone", "next milestone date", "last touched")

def _set_cells(body, vals):
    """Replace cell texts by index inside one table row, keeping each cell's own padding and the row's pipes. An escaped
    pipe stays inside its cell, so the indexes agree with cells()."""
    parts = re.split(r"(?<!\\)\|", body)
    for k, v in vals.items():
        seg = parts[k + 1]
        lead = seg[:len(seg) - len(seg.lstrip())]
        trail = seg[len(seg.rstrip()):]
        parts[k + 1] = lead + v + trail
    return "|".join(parts)

def portfolio_mode(path, maps, write=False, today=None):
    """R11: read-only unless write. Returns (lines, exit code). With write, only the REFRESH cells of reachable rows
    change, from the project's own status block (next_milestone.id, current_target_date) and the local-date mtime of the
    file that holds it; last touched never moves earlier; state, tier, profile, hours and kill criteria are never touched."""
    raw = Path(path).read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    body_bytes = raw[3:] if bom else raw
    if write:
        try:
            text = body_bytes.decode("utf-8")
        except UnicodeDecodeError as e:
            raise ParseError(Path(path).name, 1, f"not UTF-8 ({e.reason} at byte {e.start}); nothing written")
    else:
        text = body_bytes.decode("utf-8", errors="replace")
    sec_lines = {no for no, _ in section(text, r"^projects")}
    sec = "\n".join(t for _, t in section(text, r"^projects")) or text
    base = min(sec_lines) - 1 if sec_lines else 0
    out, bad, rows, changes = [], 0, 0, {}
    for hdr, rs in tables(sec, "PORTFOLIO.md"):
        if not {"name", "path", "profile"} <= set(hdr):
            continue
        for no, c in rs:
            row = dict(zip(hdr, c))
            rows += 1
            name = row["name"]
            root = resolve_root(row["path"], maps)
            hit = next((root / s for s in ("notes/project", "data/notes/project")
                        if root and any((root / s / f).is_file() for f in ("STATUS.md", "CHARTER.md"))), None)
            if row["profile"].strip() not in LABELS:
                out.append(f"{name}: profile '{row['profile']}' is not a label")
                bad += 1
            if hit is None:
                why = "no path" if root is None else ("path not found" if not root.is_dir() else "no STATUS.md or CHARTER.md under notes/project")
                out.append(f"{name}: unreachable ({why})")
                continue
            try:
                f = from_charter(load(hit))
                blk = block_of(f)
            except ParseError as e:
                out.append(f"{name}: STATUS block unreadable ({e})")
                bad += 1
                continue
            sv = "no status block" if blk is None else f"{blk.get('next_milestone.id', '')} {blk.get('next_milestone.current_target_date', '')}".strip()
            rv = f"{row.get('next milestone', '')} {row.get('next milestone date', '')}".strip()
            if write:
                src = hit / ("STATUS.md" if (hit / "STATUS.md").is_file() else "CHARTER.md")
                want = {}
                if blk is None:
                    out.append(f"{name}: no status block in {src.name}; milestone cells left as they are")
                    bad += 1
                elif blk.get("next_milestone.id") and blk.get("next_milestone.current_target_date"):
                    want["next milestone"] = blk["next_milestone.id"]
                    want["next milestone date"] = blk["next_milestone.current_target_date"]
                else:
                    out.append(f"{name}: status block in {src.name} has no next_milestone id and current_target_date; milestone cells left as they are")
                    bad += 1
                mt = date.fromtimestamp(src.stat().st_mtime).isoformat()
                cur_lt = row.get("last touched", "")
                if not (re.fullmatch(ISO, cur_lt.strip()) and cur_lt.strip() >= mt):
                    want["last touched"] = mt
                vals = {}
                for k, v in want.items():
                    if k in hdr and c[hdr.index(k)] != v:
                        out.append(f"{name}: {k} {c[hdr.index(k)]} -> {v} (from {src.name})")
                        vals[hdr.index(k)] = v
                if vals:
                    changes[base + no] = vals
            elif sv != rv:
                out.append(f"{name}: next milestone {rv} vs STATUS {sv}")
                bad += 1
    if write:
        if not changes:
            out.append("no change")
        else:
            p = Path(path)
            if p.is_symlink():
                raise ParseError(p.name, 1, "is a symlink; refusing to replace the link")
            L = text.splitlines(True)
            for ln, vals in changes.items():
                line = L[ln - 1]
                body = line.rstrip("\r\n")
                L[ln - 1] = _set_cells(body, vals) + line[len(body):]
            new = (b"\xef\xbb\xbf" if bom else b"") + "".join(L).encode("utf-8")
            day = today or date.today()
            bak = free_backup(p, day)
            if bak is None:
                raise ParseError(p.name, 1, f"{p.name}.bak-{day} to -9 all exist; remove one and run again")
            with open(bak, "xb") as fh:
                fh.write(raw)
            if Path(bak).read_bytes() != raw:
                raise ParseError(p.name, 1, f"backup {bak} does not match the original; nothing written")
            with open(p, "r+b") as fh:
                fh.write(new)
                fh.truncate()
                fh.flush()
                os.fsync(fh.fileno())
            if p.read_bytes() != new:
                raise ParseError(p.name, 1, f"read-back differs; restore from {bak}")
            out.append(f"backup: {bak}")
            out.append(f"md5: {hashlib.md5(new).hexdigest()}")
    out.append(f"portfolio: {rows} rows, {bad} findings")
    return out, 2 if bad else 0

class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(self.format_usage() + f"usage error: {message}", file=sys.stderr)
        raise SystemExit(3)

def main(argv=None):
    ap = Parser(prog="status_check.py", description="Recompute the groundwork status block and diff it against STATUS.md. Read-only unless --write.")
    ap.add_argument("--project", help="directory holding BRIEF.md, PLAN.md, RAID.md, STATUS.md (or CHARTER.md at T1)")
    ap.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: local date)")
    ap.add_argument("--week", choices=sorted(WEEKS), help="working week (default: from PLAN.md, else mon-fri)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of the text report")
    ap.add_argument("--write", action="store_true", help="opt-in: back up STATUS.md (CHARTER.md at T1) and replace only the computed values of the block")
    ap.add_argument("--portfolio", help="PORTFOLIO.md to cross-check against each project's STATUS block (read-only unless --write)")
    ap.add_argument("--root-map", action="append", default=[], metavar="WIN=POSIX", help="path prefix map for --portfolio (repeatable)")
    ap.add_argument("--selftest", action="store_true", help="run the fixture and mutant self-test")
    ap.add_argument("--fixtures", default=FIX_ROOT, help="fixture root used by --selftest")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest(a.fixtures, TPL)
    if a.portfolio:
        if not Path(a.portfolio).is_file():
            ap.error("--portfolio must name an existing file")
        maps = []
        for x in a.root_map:
            if "=" not in x:
                ap.error(f"--root-map {x!r} is not WIN=POSIX")
            maps.append(tuple(x.split("=", 1)))
        try:
            lines, code = portfolio_mode(a.portfolio, maps, a.write, a.today)
        except ParseError as e:
            print(f"parse error: {e}", file=sys.stderr)
            return 3
        print("\n".join(lines))
        return code
    if not a.project or not Path(a.project).is_dir():
        ap.error("--project must name an existing directory")
    today = a.today or date.today()
    if a.write:
        return write_mode(a.project, today, a.week)
    return check_mode(a.project, today, a.week, a.json)

# ---------- self-test (in memory: mutants are string edits of the loaded files; only the R10 and R11 tests touch disk, in a
# directory the test creates next to this file and removes afterwards) ----------
def sub(name, old, new):
    def f(files):
        t = files.get(name)
        if t is None or old not in t:
            raise AssertionError(f"mutation target {old!r} not found in {name}")
        return {**files, name: t.replace(old, new, 1)}
    return f

def put(name, text):
    return lambda files: {**files, name: text}

def add(name, text):
    return lambda files: {**files, name: (files.get(name) or "") + text}

def cr(id, new="2026-10-06", ms="M2", dt="2026-09-25", **kv):
    """One change record as yaml text; kv are extra fields (approval and so on)."""
    return f"- id: {id}\n  date: {dt}\n  milestone: {ms}\n  old_baseline: x\n  new_baseline: {ms} {new}\n" + "".join(f"  {k}: {v}\n" for k, v in kv.items())

def crs(*recs):
    return sub("PLAN.md", "(none)", "".join(recs))

D_RAID = "| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |\n|---|---|---|---|---|---|---|---|---|\n| D1 | D | export | none | chase | 2026-12-01 | n/a | {} | OPEN |\n"
A_RAID = "| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |\n|---|---|---|---|---|---|---|---|---|\n| A1 | A | assumed | test | resp | 2026-12-01 | {} | n/a | OPEN |\n| R9 | R | risk | test | resp | 2026-12-01 | 2026-01-01 | n/a | OPEN |\n"
CR = "- id: CR-01\n  date: 2026-09-25\n  milestone: M2\n  old_baseline: 2026-10-02\n  new_baseline: 2026-10-06\n  approval: \"APPROVE change CR-01\" (Sam, 2026-09-25)\n"
CASES = [  # name, fixture, today, expected levels
    ("t2 mid-project: grey decisions and outcome, overall grey", "governed-t2", "2026-09-28", "green green grey grey grey"),
    ("t2 after M2 target: LATE red, risk amber, overall red", "governed-t2", "2026-10-05", "red amber grey grey red"),
    ("noraid: risk grey", "governed-t2-noraid", "2026-09-28", "green grey grey grey grey"),
    ("decisions far from need-by: green, nothing measured yet, overall grey", "governed-t2-decisions", "2026-09-21", "green green green grey grey"),
    ("decisions within five working days: amber, overall amber", "governed-t2-decisions", "2026-09-28", "green green amber grey amber"),
    ("decisions past need-by: red, overall red", "governed-t2-decisions", "2026-10-05", "red amber red grey red"),
    ("closing: no open milestone grey, measurement due amber", "closing-project", "2026-10-20", "grey green grey amber amber"),
]
MUTANTS = [  # name, fixture, today, pre-mutations, post-mutations, dimension, level before, level after
    ("RAID R1 to TRIGGERED", "governed-t2", "2026-09-28", [], [sub("RAID.md", "| WATCHING |", "| TRIGGERED |")], "risk", "green", "red"),
    ("RAID type D need-by in the past, not CLOSED", "governed-t2", "2026-09-28", [put("RAID.md", D_RAID.format("2026-10-30"))], [put("RAID.md", D_RAID.format("2026-09-01"))], "risk", "green", "red"),
    ("RAID review date in the past", "governed-t2", "2026-09-28", [], [sub("RAID.md", "2026-10-30", "2026-09-01")], "risk", "green", "amber"),
    ("PLAN target 2 working days past baseline (within tolerance)", "governed-t2", "2026-09-28", [], [sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-06")], "schedule", "green", "amber"),
    ("PLAN target 6 working days past baseline (beyond tolerance)", "governed-t2", "2026-09-28", [], [sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-12")], "schedule", "green", "red"),
    ("PLAN baseline date moved earlier than target by 9 working days", "governed-t2", "2026-09-28", [], [sub("PLAN.md", "baseline_date: 2026-10-02", "baseline_date: 2026-09-21")], "schedule", "green", "red"),
    ("PLAN approved change record re-baselines a slipped milestone", "governed-t2", "2026-09-28", [sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-06")], [sub("PLAN.md", "(none)", CR)], "schedule", "amber", "green"),
    ("PLAN removed", "governed-t2", "2026-09-28", [], [put("PLAN.md", None)], "schedule", "green", "grey"),
    ("DECISIONS needed-by moved into the past", "governed-t2-decisions", "2026-09-21", [], [sub("DECISIONS.md", "2026-10-01", "2026-09-10")], "decisions", "green", "red"),
    ("DECISIONS needed-by removed", "governed-t2-decisions", "2026-09-21", [], [sub("DECISIONS.md", "### needed-by\n2026-10-01", "### needed-by\nnot applicable: unknown")], "decisions", "green", "amber"),
    ("DECISIONS record accepted", "governed-t2-decisions", "2026-09-28", [], [sub("DECISIONS.md", "PROPOSED", "ACCEPTED")], "decisions", "amber", "green"),
    ("BRIEF baseline measure-by date moved past today", "governed-t2", "2026-09-28", [sub("BRIEF.md", "Baseline: 0 of 6 questions.", "Baseline: unmeasured, measure by 2026-09-20.")], [sub("BRIEF.md", "measure by 2026-09-20", "measure by 2026-10-20")], "outcome", "amber", "grey"),
    ("BRIEF outcome section emptied", "governed-t2", "2026-09-28", [], [lambda f: {**f, "BRIEF.md": re.sub(r"(## Outcome and metric[^\n]*\n)[^#]*", r"\1\n", f["BRIEF.md"])}], "outcome", "grey", "red"),
    ("BRIEF removed", "governed-t2", "2026-09-28", [sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: >= 5\nMeasured at the readout"), add("STATUS.md", "\n## Notes\n- result: 5 on 2026-11-13\n")], [put("BRIEF.md", None)], "outcome", "green", "grey"),
    # R1: unapproved record leaves the slip in place
    ("R1 unapproved record (awaiting sentence) does not re-baseline", "governed-t2", "2026-09-28", [sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-06")], [crs(cr("CR-03", approval="awaiting APPROVE change CR-03"))], "schedule", "amber", "amber"),
    # R3: the later open milestone drives the schedule level
    ("R3 later open milestone LATE: schedule red", "governed-t2", "2026-09-28", [], [sub("PLAN.md", "current_target_date: 2026-11-13", "current_target_date: 2026-11-25")], "schedule", "green", "red"),
    # R4: remaining given and beyond the baseline makes the milestone AT RISK
    ("R4 remaining 5 working days passes the baseline", "governed-t2", "2026-09-28", [], [sub("PLAN.md", "  status: ON TRACK", "  status: ON TRACK\n  remaining: 5")], "schedule", "green", "amber"),
    # R5
    ("R5 result meets target", "governed-t2", "2026-09-28", [], [sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: >= 5\nMeasured at the readout"), add("STATUS.md", "\n## Notes\n- result: 5 on 2026-11-13\n")], "outcome", "grey", "green"),
    ("R5 result misses target", "governed-t2", "2026-09-28", [], [sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: >= 5\nMeasured at the readout"), add("STATUS.md", "\n## Notes\n- result: 4 on 2026-11-13\n")], "outcome", "grey", "red"),
    ("R5 result line without a comparable target", "governed-t2", "2026-09-28", [], [add("STATUS.md", "\n## Notes\n- result: 4 on 2026-11-13\n")], "outcome", "grey", "amber"),
    ("R5 no measurement date recorded", "governed-t2", "2026-09-28", [], [sub("BRIEF.md", "Measured at the readout on 2026-11-13.", "Measured at the readout.")], "outcome", "grey", "amber"),
    ("R5 measurement date passed, no result line", "governed-t2", "2026-11-20", [add("STATUS.md", "\n## Notes\n- result: 5 on 2026-11-13\n- target note\n"), sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: >= 5\nMeasured at the readout")], [sub("STATUS.md", "- result: 5 on 2026-11-13\n", "")], "outcome", "green", "amber"),
    ("R5 CLOSURE.md alone is not a result", "governed-t2", "2026-11-20", [put("CLOSURE.md", "")], [put("CLOSURE.md", "Closed. All fine.\n")], "outcome", "amber", "amber"),
    # R6
    ("R6 live row with no review date", "governed-t2", "2026-09-28", [], [sub("RAID.md", "| 2026-10-02 | WATCHING |", "| n/a | WATCHING |")], "risk", "green", "amber"),
    ("R6 type A row past its expiry date", "governed-t2", "2026-09-28", [put("RAID.md", A_RAID.format("2026-12-01"))], [put("RAID.md", A_RAID.format("2026-09-01"))], "risk", "green", "amber"),
]

def selftest(root, tpl_path=TPL, nested=False):
    res = []

    def report(name, ok, detail=""):
        print(("PASS" if ok else "FAIL") + f"  {name}" + (f"  [{detail}]" if detail and not ok else ""))
        res.append(ok)

    def fx(name):
        files = load(Path(root) / name / "project")
        if files["PLAN.md"] is None:
            raise AssertionError(f"fixture {name} not found under {root}")
        return files

    def ev(name, today, muts=(), week=None):
        files = fx(name)
        for m in muts:
            files = m(files)
        return evaluate(files, date.fromisoformat(today), week)

    def levels(name, today, muts):
        return {k: v[0] for k, v in ev(name, today, muts)["health"].items()}

    skipped = []
    def attempt(name, fn):
        try:
            r = fn()
            if r and r[0] == "SKIP":
                skipped.append(name)
                print(f"SKIP  {name}  [{r[1]}]")
                return
            report(name, *r)
        except Exception as e:
            report(name, False, f"{type(e).__name__}: {e}")

    def cap(fn, *args):
        import contextlib, io
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = fn(*args)
        return code, o.getvalue(), e.getvalue()

    def tmpdir():
        return tempfile.TemporaryDirectory(dir=scratch_root(), prefix=".gw-selftest-")

    def mkproj(d, files, name="proj"):
        p = Path(d) / name
        p.mkdir(parents=True, exist_ok=True)
        for n, t in files.items():
            if t is not None and not n.startswith("_"):
                (p / n).write_bytes(t.encode("utf-8") if isinstance(t, str) else t)
        return p

    def snapshot(p):
        return {str(x.relative_to(p)): hashlib.md5(x.read_bytes()).hexdigest() for x in sorted(Path(p).rglob("*")) if x.is_file()}

    d = date
    attempt("working days: Friday 2026-10-02 to Friday 2026-10-16 is 10", lambda: (wd_between(d(2026, 10, 2), d(2026, 10, 16), "mon-fri") == 10,))
    attempt("working days: 2026-10-05 to 2026-11-13 is 29", lambda: (wd_between(d(2026, 10, 5), d(2026, 11, 13), "mon-fri") == 29,))
    attempt("working days: sun-thu counts Sunday, skips Friday", lambda: (wd_between(d(2026, 10, 18), d(2026, 10, 25), "sun-thu") == 5,))
    for name, fxn, today, exp in CASES:
        want = dict(zip((*DIMS, "overall"), exp.split()))
        attempt(f"{name} ({fxn} @ {today})", lambda: ((g := levels(fxn, today, [])) == want, "" if g == want else f"got {g}"))
    for name, fxn, today, pre, post, dim, b, a in MUTANTS:
        attempt(f"mutant: {name}: {dim} {b} -> {a}", lambda: (((x := levels(fxn, today, pre)[dim]), (y := levels(fxn, today, pre + post)[dim])) == (b, a), f"got {x} -> {y}"))

    def bad_date():
        try:
            levels("governed-t2", "2026-09-28", [sub("PLAN.md", "baseline_date: 2026-10-02", "baseline_date: 2026-13-45")])
        except ParseError as e:
            return bool(re.match(r"PLAN\.md:\d+:", str(e))), str(e)
        return False, "no ParseError raised"
    attempt("parse error: invalid date names file and line", bad_date)

    # ---- R1: change-record approval ----
    def approved_of(*recs):
        return [c["ok"] for c in parse_plan(crs(*recs)(fx("governed-t2"))["PLAN.md"], strict_from=date.min)[1]]
    NEG = [("awaiting sentence", cr("CR-03", approval="awaiting APPROVE change CR-03")),
           ("quoted awaiting sentence", cr("CR-03", approval='"awaiting APPROVE change CR-03"')),
           ("not yet approved", cr("CR-03", approval="not yet approved")),
           ("token naming another id", cr("CR-03", approval='"APPROVE change CR-04"')),
           ("CR-12 with the CR-1 token", cr("CR-12", approval='"APPROVE change CR-1"')),
           ("CR-1 with the CR-12 token", cr("CR-1", approval='"APPROVE change CR-12"')),
           ("bare sentence with trailing words", cr("CR-03", approval="APPROVE change CR-03 please")),
           ("unquoted token before other text", cr("CR-03", approval="APPROVE change CR-03 (Sam, 2026-10-25)"))]
    for nm, rec in NEG:
        attempt(f"R1 unapproved: {nm}", lambda: ((o := approved_of(rec)) == [False], f"got {o}"))
    POS = [("live: quoted token with attribution", cr("CR-02", approval='"APPROVE change CR-02" (Sam, 2026-10-25, whole turn)')),
           ("live: prose approval, quoted confirmation", cr("CR-06", approval="Decision 1, CR-06 as amended. I approve CR-06", confirmation='"APPROVE change CR-06" (Sam, 2026-11-09 09:09, whole turn)'))]
    for nm, rec in POS:
        attempt(f"R1 approved: {nm}", lambda: ((o := approved_of(rec)) == [True], f"got {o}"))

    # ---- strict approval matcher R1 to R6 ----
    def why_of(*recs, today=None):
        return [(c["ok"], c["why"]) for c in parse_plan(crs(*recs)(fx("governed-t2"))["PLAN.md"], today, strict_from=date.min)[1]]
    CF = {}
    def tally(g, ok):
        CF.setdefault(g, [0, 0])[0 if ok else 1] += 1
    def run(g, nm, recs, want, today=None):
        def f():
            o = why_of(*recs, today=today)
            tally(g, o[0][0])
            return o == want, f"got {o}"
        attempt(nm, f)
    try:  # the existing groups are tallied only; their own cases are the R1 loops above
        for nm, rec in NEG:
            tally("existing negatives", approved_of(rec)[0])
        for nm, rec in POS:
            tally("existing positives", approved_of(rec)[0])
    except AssertionError:  # nested self-test with absent fixtures
        pass
    FLIP = [("bare sentence as the whole value (C1)", cr("CR-01", approval="APPROVE change CR-01"), "NO_ATTRIBUTION"),
            ("approval_sentence alias (C2)", cr("CR-01", approval_sentence="APPROVE change CR-01"), "FIELD"),
            ("CR-12 quoted token alone (C3)", cr("CR-12", approval='"APPROVE change CR-12"'), "SHAPE")]
    for nm, rec, code in FLIP:
        run("flipped", f"strict flipped: {nm} -> {code}", [rec], [(False, code)])
    HELD = ['APPROVE change CR-13 (pending)', 'APPROVE change CR-13 (awaiting Sam, 2026-12-01)', 'APPROVE change CR-13 (waiting on Sam, 2026-12-01)', 'APPROVE change CR-13 (Sam pending, 2026-12-01)', 'APPROVE change CR-13 (draft)']
    for v in HELD:
        run("held", f"strict held case 2026-11-30: {v}", [cr("CR-13", approval=v)], [(False, "SHAPE")])
    GOOD = '"APPROVE change CR-03" (Sam, 2026-10-25)'
    SYN = [("stale approval dated before its record", [cr("CR-03", dt="2026-10-10", approval='"APPROVE change CR-03" (Sam, 2026-10-01)')], [(False, "STALE")]),
           ("duplicate id: the later record is rejected", [cr("CR-03", approval=GOOD), cr("CR-03", approval=GOOD)], [(True, ""), (False, "DUPLICATE")]),
           ("approval line quoted inside what_changed, approval pending", [cr("CR-03", what_changed=GOOD, approval="pending")], [(False, "FIELD")]),
           ("quoted token followed by (see example)", [cr("CR-03", approval='"APPROVE change CR-03" (see example)')], [(False, "SHAPE")])]
    for nm, recs, want in SYN:
        run("synthetic", f"strict synthetic: {nm}", recs, want)
    for w in sorted(PLACEHOLDERS):
        run("generated", f"strict generated: placeholder {w!r} in the name slot", [cr("CR-03", approval=f'"APPROVE change CR-03" ({w.title()}, 2026-10-25)')], [(False, "PLACEHOLDER")])
    run("generated", "strict generated: future date with today set is rejected", [cr("CR-03", approval='"APPROVE change CR-03" (Sam, 2026-12-02)')], [(False, "DATE_FUTURE")], date(2026, 12, 1))
    def leg(nm, rec, ok, why, lab, would):
        def f():
            c = parse_plan(crs(rec)(fx("governed-t2"))["PLAN.md"])[1][0]
            tally("legacy", c["ok"])
            got = (c["ok"], c["why"], c["legacy"], c["would"])
            return got == (ok, why, lab, would), f"got {got}"
        attempt(nm, f)
    S = "APPROVE change CR-01"
    leg("cutover legacy: bare approval_sentence dated 2026-11-30 is accepted and would fail FIELD", cr("CR-01", dt="2026-11-30", approval_sentence=S), True, "", "legacy", "FIELD")
    leg("cutover strict: same record dated 2026-12-14 is rejected as FIELD", cr("CR-01", dt="2026-12-14", approval_sentence=S), False, "FIELD", "", "")
    leg("cutover legacy (no date): bare sentence is accepted", cr("CR-01", approval=S).replace("  date: 2026-09-25\n", ""), True, "", "legacy (no date)", "NO_ATTRIBUTION")
    # ---- G1: one layer of YAML single quotes; unquoted legacy form named ----
    Q4 = "'\"APPROVE change CR-04\" (Sam, 2026-12-19 19:07, whole message)'"
    run("quoting", "G1 strict: the exact form wrapped in YAML single quotes is accepted", [cr("CR-04", approval=Q4)], [(True, "")])
    run("quoting", "G1 strict: a single-quoted awaiting sentence stays SHAPE", [cr("CR-03", approval="'awaiting APPROVE change CR-03'")], [(False, "SHAPE")])
    run("quoting", "G1 strict: a double-quoted token alone keeps SHAPE (double quotes are not stripped)", [cr("CR-12", approval='"APPROVE change CR-12"')], [(False, "SHAPE")])
    leg("G1 legacy: the quoted token with attribution in single quotes is accepted", cr("CR-01", dt="2026-11-21", approval="'\"APPROVE change CR-01\" (Sam, 2026-11-21 22:54, whole message)'"), True, "", "legacy", "")
    leg("G1 legacy: the unquoted token with attribution in single quotes is LEGACY_UNQUOTED", cr("CR-01", dt="2026-11-21", approval="'APPROVE change CR-01 (Sam, 2026-11-21 22:54, whole message)'"), False, "LEGACY_UNQUOTED", "legacy", "")
    leg("G1 legacy: an awaiting sentence stays LEGACY", cr("CR-01", dt="2026-11-21", approval="awaiting APPROVE change CR-01"), False, "LEGACY", "legacy", "")
    leg("G1 legacy: the unquoted token naming another id stays LEGACY", cr("CR-01", dt="2026-11-21", approval="APPROVE change CR-02 (Sam, 2026-11-21)"), False, "LEGACY", "legacy", "")
    print("strict matcher confusion table (accepted/rejected):", "; ".join(f"{g} {a}/{r}" for g, (a, r) in CF.items()) + ("" if HELD else "; held SKIPPED"))

    # ---- R2: id grammar and ordering ----
    def last_cr(*recs):
        r = ev("governed-t2", "2026-09-28", [crs(*recs)])
        return r["last_change_record"], r["next_milestone"]["baseline_date"]
    A = lambda i, new, **k: cr(i, new=new, approval=f'"APPROVE change {i}" (Sam, 2026-09-25)', **k)
    attempt("R2 CR-15b-A1 listed first is ordered after CR-15b (baseline of the later one wins)",
            lambda: ((o := last_cr(A("CR-15b-A1", "2026-10-08"), A("CR-15b", "2026-10-06"))) == ("CR-15b-A1", "2026-10-08"), f"got {o}"))
    attempt("R2 CR-14b is parsed and wins over CR-14 listed after it",
            lambda: ((o := last_cr(A("CR-14b", "2026-10-08"), A("CR-14", "2026-10-06"))) == ("CR-14b", "2026-10-08"), f"got {o}"))
    attempt("R2 CR-10 is ordered after CR-9 (numbers, not strings)",
            lambda: ((o := last_cr(A("CR-10", "2026-10-08"), A("CR-9", "2026-10-06"))) == ("CR-10", "2026-10-08"), f"got {o}"))
    attempt("R2 CR-08-E1 after CR-08, date outranks number",
            lambda: ((o := last_cr(A("CR-08-E1", "2026-10-08"), A("CR-08", "2026-10-06"), A("CR-30", "2026-10-07", dt="2026-09-20"))) == ("CR-08-E1", "2026-10-08"), f"got {o}"))
    attempt("R2 grammar fields (CR-15b-A2)", lambda: ((g := CR_ID.match("CR-15b-A2").groups()) == ("15", "b", "A", "2"), f"got {g}"))

    # ---- R3: every open milestone ----
    def r3():
        r = ev("governed-t2", "2026-09-28", [sub("PLAN.md", "current_target_date: 2026-11-13", "current_target_date: 2026-11-25")])
        s = r["health"]["schedule"]
        return s[0] == "red" and "M3 LATE" in s[1] and "M2" not in s[1] and r["next_milestone"]["id"] == "M2" and r["over"] == ["M3"], str(s)
    attempt("R3 two open milestones, the later one LATE: schedule red names it, next_milestone stays M2", r3)
    def r3b():
        r = ev("governed-t2", "2026-09-28", [sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-06"), sub("PLAN.md", "current_target_date: 2026-11-13", "current_target_date: 2026-11-17")])
        s = r["health"]["schedule"]
        return s[0] == "amber" and "M2 AT RISK" in s[1] and "M3 AT RISK" in s[1], str(s)
    attempt("R3 every milestone at the worst level is named, comma separated", r3b)

    def p1():
        a, b = (ev("closing-project", "2026-10-20", [put("CLOSURE.md", x)])["next_milestone"]["id"] for x in ("", "Closed.\n"))
        return a == "not applicable: no open milestone, next horizon unplanned" and b == "not applicable: no open milestone", f"{a} | {b}"
    attempt("P1 no open milestone: next horizon unplanned until CLOSURE.md has text", p1)

    # ---- R4: forecast ----
    def fc(today, muts=(), i=0):
        r = ev("governed-t2", today, muts)
        return [m["forecast"] for m in r["milestones"]][i]
    attempt("R4 no remaining, start before today: later of start + M x uplift and tomorrow, with the suffix",
            lambda: ((o := fc("2026-09-28")) == "2026-09-29 (no remaining estimate)", o))
    attempt("R4 no remaining, start after today: start + M x uplift, no suffix",
            lambda: ((o := fc("2026-09-10")) == "2026-09-28", o))
    attempt("R4 remaining 3: forecast = add_wd(max(start, today), 3 x 1.2 rounded) = 2026-10-02",
            lambda: ((o := fc("2026-09-28", [sub("PLAN.md", "  status: ON TRACK", "  status: ON TRACK\n  remaining: 3")])) == "2026-10-02", o))
    attempt("R4 dependency not DONE: M3 starts from M2's forecast 2026-09-29, plus 5 x 1.2 = 6 working days",
            lambda: ((o := fc("2026-09-28", (), 1)) == "2026-10-07", o))
    attempt("R4 no history: uplift 1.0 and the basis suffix",
            lambda: ((o := fc("2026-09-10", [sub("PLAN.md", "  actual_date: 2026-09-14", "  actual_date:"), sub("PLAN.md", "  status: DONE", "  status: ON TRACK")], 1)).endswith("(forecast basis: none)"), o))
    attempt("R4 forecast later than the baseline makes the milestone AT RISK",
            lambda: ((s := ev("governed-t2", "2026-09-28", [sub("PLAN.md", "  status: ON TRACK", "  status: ON TRACK\n  remaining: 5")])["health"]["schedule"])[0] == "amber" and "forecast 2026-10-06 passes baseline 2026-10-02" in s[1], str(s)))
    attempt("R4 a dependency cycle or self-reference gives no forecast and no hang",
            lambda: ((o := fc("2026-09-28", [sub("PLAN.md", "dependencies: M2", "dependencies: M3, M2"), sub("PLAN.md", "dependencies: M1, September", "dependencies: M3, September")], 1)).startswith("not applicable"), o))

    # ---- R5 branches not covered by the mutant table ----
    attempt("R5 reasons: met, missed, not comparable, no date, due", lambda: (
        (a := ev("governed-t2", "2026-09-28", [sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: >= 5\nMeasured at the readout"), add("STATUS.md", "\n## Notes\n- result: 5 on 2026-11-13\n")])["health"]["outcome"]) == ["green", "result 5 meets target >= 5"] and
        (b := ev("governed-t2", "2026-09-28", [sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: <= 3\nMeasured at the readout"), add("STATUS.md", "\n## Notes\n- result: 4 on 2026-11-13\n")])["health"]["outcome"]) == ["red", "result 4 misses target <= 3"] and
        (c := ev("governed-t2", "2026-09-28", [add("STATUS.md", "\n## Notes\n- result: 4 on 2026-11-13\n")])["health"]["outcome"]) == ["amber", "result recorded, not comparable with target"] and
        (e := ev("governed-t2", "2026-09-28", [sub("BRIEF.md", "Measured at the readout on 2026-11-13.", "Measured at the readout.")])["health"]["outcome"]) == ["amber", "no measurement date recorded"] and
        (f := ev("governed-t2", "2026-11-20")["health"]["outcome"]) == ["amber", "measurement due 2026-11-13"] and
        (g := ev("governed-t2", "2026-09-28")["health"]["outcome"]) == ["grey", "measurement due 2026-11-13"], f"{a} {b} {c} {e} {f} {g}"))
    attempt("R5 S3-3: a result that meets its target turns outcome green, and overall green when schedule, risk and decisions are green", lambda: (
        (h := ev("governed-t2-decisions", "2026-09-21", [sub("BRIEF.md", "Measured at the readout", "Measured at the readout\n- target: >= 5\nMeasured at the readout"), add("STATUS.md", "\n## Notes\n- result: 5 on 2026-11-13\n")])["health"])["outcome"][0] == "green" and h["overall"][0] == "green", str(h)))
    attempt("R5 grey: no brief", lambda: ((o := ev("governed-t2", "2026-09-28", [put("BRIEF.md", None)])["health"]["outcome"]) == ["grey", "no brief"], str(o)))
    attempt("R5 amber: baseline overdue names the date", lambda: ((o := ev("governed-t2", "2026-09-28", [sub("BRIEF.md", "Baseline: 0 of 6 questions.", "Baseline: unmeasured, measure by 2026-09-20.")])["health"]["outcome"]) == ["amber", "baseline overdue since 2026-09-20"], str(o)))

    # ---- R6 reasons ----
    attempt("R6 reasons: no review date and expired assumption, joined with a comma", lambda: (
        (a := ev("governed-t2", "2026-09-28", [sub("RAID.md", "| 2026-10-02 | WATCHING |", "| n/a | WATCHING |")])["health"]["risk"]) == ["amber", "R1 no review date"] and
        (b := ev("governed-t2", "2026-09-28", [put("RAID.md", A_RAID.format("2026-09-01"))])["health"]["risk"]) == ["amber", "A1 expired 2026-09-01"] and
        (c := ev("governed-t2", "2026-10-05", [sub("RAID.md", "| 2026-10-30 | OPEN |", "| n/a | OPEN |")])["health"]["risk"]) == ["amber", "R1 past review date, A1 no review date"], f"{a} {b} {c}"))

    # ---- R7: integrity checks ----
    def r7():
        e = lambda v: ev("governed-t2", "2026-09-28", [sub("PLAN.md", "  verified: 2026-09-14", f"  verified:{v}")])["checks"]
        want = ["CHECK: M1 DONE without verified date"]
        return e("") == want and e(" not applicable") == want and e(" not applicable:") == want and e(" not applicable: validated at readout") == [] and e(" 2026-09-14") == [], str((e(""), e(" not applicable: x")))
    attempt("R7 DONE with empty or bare 'not applicable' verified gives a CHECK; a reason or a date does not", r7)
    def r7b():
        with tmpdir() as t:
            files = fx("governed-t2")
            ok = cap(check_mode, str(mkproj(t, files, "a")), d(2026, 9, 28), None, False)
            bad = cap(check_mode, str(mkproj(t, sub("PLAN.md", "  verified: 2026-09-14", "  verified:")(files), "b")), d(2026, 9, 28), None, False)
        return ok[0] == 2 and "CHECK" not in ok[1] and "DIFF" in ok[1] and bad[0] == 2 and "CHECK: M1 DONE without verified date" in bad[1], f"{ok[0]} {bad[0]}"
    attempt("R7 a CHECK line is printed and keeps exit code 2", r7b)

    # ---- R8: diff coverage ----
    def r8():
        r = ev("governed-t2", "2026-09-28")
        cur = {k: v for k, v, _ in computed(r)}
        cur.update({"position": "prose", "changed_since_last": "prose", "blockers": "prose", "health.risk": "green | a different reason"})
        if diffs(r, cur):
            return False, f"clean block differs: {diffs(r, cur)}"
        bad = []
        for k, v, lvl in computed(r):
            c = dict(cur)
            c[k] = "violet | x" if lvl else v + " X"
            ds = diffs(r, c)
            if len(ds) != 1 or not ds[0].startswith(k + ":"):
                bad.append((k, ds))
        return not bad and len(computed(r)) == 17, f"{len(computed(r))} keys; {bad}"
    attempt("R8 each of the 17 computed keys, changed alone, gives exactly one DIFF naming it; prose keys and reasons give none", r8)
    def r8b():
        r = ev("governed-t2", "2026-09-28")
        block = "```yaml\n" + "\n".join(render(r)) + "\n```\n"
        if diffs(r, parse_block(block)) != []:
            return False, "rendered block differs from itself"
        ds = diffs(r, parse_block(block.replace("forecast_date: 2026-09-29 (no remaining estimate)", "forecast_date: 2026-10-01")))
        return len(ds) == 1 and ds[0].startswith("next_milestone.forecast_date:"), str(ds)
    attempt("R8 a forecast mismatch in a parsed STATUS block produces a DIFF", r8b)
    def r8c():  # init state: plan header has no baseline date, M1 open with no actual date
        r = ev("governed-t2", "2026-09-28", [sub("PLAN.md", "date_baselined: 2026-09-04", "date_baselined: not applicable: status PROPOSED"),
                                             sub("PLAN.md", "  actual_date: 2026-09-14", "  actual_date:"), sub("PLAN.md", "  verified: 2026-09-14", "  verified:"),
                                             sub("PLAN.md", "  status: DONE", "  status: PLANNED")])
        got = r["next_milestone"]["forecast_date"]
        return r["next_milestone"]["id"] == "M1" and got == "not applicable: no start date or estimate", repr(got)
    attempt("R4 a milestone with no start date or estimate reads exactly 'not applicable: no start date or estimate'", r8c)

    # ---- A216: an init block is a valid first status in check mode ----
    def init_case():
        r = ev("governed-t2", "2026-09-28")
        base = "\n".join(render(r))
        init = re.sub(r"(?m)^(  (?:schedule|risk|decisions|outcome|overall)): .*$", r"\1: grey | not yet assessed", base)
        init = re.sub(r"(?m)^changed_since_last: .*$", "changed_since_last: first status", init)
        def run(block):
            with tmpdir() as t:
                files = {**fx("governed-t2"), "STATUS.md": "```yaml\n" + block + "\n```\n"}
                return cap(check_mode, str(mkproj(t, files, "i")), d(2026, 9, 28), None, False)
        good = run(init)
        m1 = run(init.replace("changed_since_last: first status", "changed_since_last: position moved"))
        m2 = run(init.replace("  risk: grey | not yet assessed", "  risk: grey | not assessed"))
        ok = good[0] == 0 and "CHECK" not in good[1] and "DIFF: none" in good[1]
        m3 = run(init.replace("  overall: grey | not yet assessed", "  overall: green | all dimensions"))
        m4 = run(init.replace("changed_since_last: first status", "changed_since_last: first status report"))
        killed = all(x[0] == 2 and "DIFF" in x[1] and "DIFF: none" not in x[1] for x in (m1, m2, m3, m4))
        return ok and killed, f"init {good[0]}, moved {m1[0]}, reworded {m2[0]}, overall {m3[0]}, suffix {m4[0]}"
    attempt("A216 an init block is a valid first status: exit 0, no CHECK line; mutants (changed_since_last moved, one reason reworded, overall not a placeholder, changed_since_last suffixed) exit 2", init_case)
    def init_forecast():  # the init exemption covers health only: a wrong forecast_date still gives a DIFF
        r = ev("governed-t2", "2026-09-28")
        cur = {k: v for k, v, _ in computed(r)}
        cur.update({f"health.{k}": "grey | not yet assessed" for k in (*DIMS, "overall")}, changed_since_last="first status")
        cur["next_milestone.forecast_date"] = "1999-01-01"
        ds = diffs(r, cur, True)
        return len(ds) == 1 and ds[0].startswith("next_milestone.forecast_date:") and len(diffs(r, cur)) > len(ds), str(ds)
    attempt("A216 mutant: an init block with a wrong forecast_date still gives one DIFF; without init_ok the health lines differ too", init_forecast)
    def init_block(today):
        base = "\n".join(render(ev("governed-t2", today)))
        init = re.sub(r"(?m)^(  (?:schedule|risk|decisions|outcome|overall)): .*$", r"\1: grey | not yet assessed", base)
        return "```yaml\n" + re.sub(r"(?m)^changed_since_last: .*$", "changed_since_last: first status", init) + "\n```\n"
    def init_stale():  # the exemption ends when any computed dimension reads amber or red
        with tmpdir() as t:
            p = mkproj(t, {**fx("governed-t2"), "STATUS.md": init_block("2026-10-05")}, "s")
            code, out, _ = cap(check_mode, str(p), d(2026, 10, 5), None, False)
        return code == 2 and "health.schedule: STATUS has grey | rules give red" in out, f"exit {code}"
    attempt("A216 an init block is not exempt once a computed dimension reads amber or red (governed-t2 @ 2026-10-05: schedule red)", init_stale)
    def init_stale_dim(name, day, line):
        def f():
            y, m_, dd = (int(x) for x in day.split("-"))
            base = "\n".join(render(ev(name, day)))
            init = re.sub(r"(?m)^(  (?:schedule|risk|decisions|outcome|overall)): .*$", r"\1: grey | not yet assessed", base)
            blk = "```yaml\n" + re.sub(r"(?m)^changed_since_last: .*$", "changed_since_last: first status", init) + "\n```\n"
            with tmpdir() as t:
                code, out, _ = cap(check_mode, str(mkproj(t, {**fx(name), "STATUS.md": blk}, "d")), d(y, m_, dd), None, False)
            return code == 2 and line in out, f"exit {code}"
        return f
    attempt("A216 init exemption ends on amber alone (governed-t2-decisions @ 2026-09-28: decisions amber)", init_stale_dim("governed-t2-decisions", "2026-09-28", "health.decisions: STATUS has grey | rules give amber"))
    attempt("A216 init exemption ends on schedule alone (governed-t2-noraid @ 2026-10-05: schedule red)", init_stale_dim("governed-t2-noraid", "2026-10-05", "health.schedule: STATUS has grey | rules give red"))
    def init_write():  # --write is not exempt: it replaces the placeholder health lines
        with tmpdir() as t:
            p = mkproj(t, {**fx("governed-t2"), "STATUS.md": init_block("2026-09-28")}, "w")
            code = cap(write_mode, str(p), d(2026, 9, 28), None)[0]
            new = (p / "STATUS.md").read_text(encoding="utf-8")
        return code == 0 and "not yet assessed" not in new and diffs(ev("governed-t2", "2026-09-28"), parse_block(new)) == [], f"exit {code}"
    attempt("A216 --write on an init block replaces the placeholder health lines", init_write)

    # ---- date_type fixed: tolerance zero ----
    def dfix():
        f = fx("governed-t2")
        old = "- id: M2\n"
        plan = f["PLAN.md"].replace("  baseline_date: 2026-10-02\n  current_target_date: 2026-10-02\n", "  baseline_date: 2026-10-02\n  current_target_date: 2026-10-06\n", 1)
        r0 = evaluate(dict(f, **{"PLAN.md": plan}), d(2026, 9, 28))
        r1 = evaluate(dict(f, **{"PLAN.md": plan.replace(old, old + "  date_type: fixed\n", 1)}), d(2026, 9, 28))
        return r0["health"]["schedule"][0] == "amber" and r1["health"]["schedule"][0] == "red", f"{r0['health']['schedule']} -> {r1['health']['schedule']}"
    attempt("date_type fixed sets tolerance to zero for that milestone", dfix)

    # ---- R9: T1 from CHARTER.md ----
    def tpl():  # read inside the cases that need it, so an absent template is a FAIL and not a crash
        return Path(tpl_path).read_text(encoding="utf-8")
    MS = ("- id: M1\n  baseline_date: 2026-11-16\n  current_target_date: 2026-11-16\n  actual_date:\n  estimate:\n    O: 3\n    M: 5\n    P: 8\n"
          "    basis: INFERENCE from one earlier task\n    uplift: (no history)\n  dependencies: none\n  verified:\n  status: ON TRACK\n")
    def fill(need="2026-11-12", review="2026-12-01"):
        t = tpl().replace("date_baselined:\n", "date_baselined: 2026-11-02\nworking_week: Monday to Friday\n", 1)
        t = re.sub(r"(### Milestones\n.*?```yaml\n)(.*?)(```)", lambda m: m[1] + MS + m[3], t, count=1, flags=re.S)
        t = re.sub(r"(### Outcome and metric[^\n]*\n\n_Why:[^\n]*\n)", lambda m: m[1] + "\n- Metric: pages\n- Baseline: 0\n- Target: >= 5\n- Measurement date: 2026-12-01\n", t, count=1)
        t = re.sub(r"(## Risks and assumptions\n.*?^\|---\|---\|---\|---\|---\|---\|---\|---\|---\|$)", lambda m: m[0] + f"\n| R1 | R | late | test | resp | {review} | not applicable: not an assumption | not applicable: not a dependency | WATCHING |", t, count=1, flags=re.S | re.M)
        t = re.sub(r"(## Decisions\n.*?^\|---\|---\|---\|---\|---\|---\|$)", lambda m: m[0] + f"\n| 2026-11-03 | use X | because | Y | PROPOSED | {need} |\n| 2026-11-03 | use Z | because | Y | ACCEPTED | not applicable: decided |", t, count=1, flags=re.S | re.M)
        return t.replace("updated:\nposition:", "updated: 2026-11-10\nposition: hand-written\nPLACEHOLDER", 1).replace("\nPLACEHOLDER", "", 1)
    def t1(need="2026-11-12", review="2026-12-01"):
        return from_charter({"CHARTER.md": fill(need, review), **{n: None for n in FILES if n != "CHARTER.md"}})
    attempt("R9 CHARTER.md at T1: levels from Plan, Risks, Decisions (ids 'row <n>') and Brief", lambda: (
        (r := evaluate(t1(), d(2026, 11, 10)))["health"]["schedule"] == ["green", "M1 ON TRACK"] and r["health"]["risk"][0] == "green" and
        r["health"]["decisions"] == ["amber", "row 1 2026-11-12"] and r["health"]["outcome"] == ["grey", "measurement due 2026-12-01"] and
        r["decisions_pending"] == "1" and r["oldest_needed_by"] == "2026-11-12" and r["risks_open"] == "R1 WATCHING", str(r["health"])))
    attempt("R9 T1 mutant: needed-by in the past turns decisions red naming 'row 1'", lambda: ((o := evaluate(t1("2026-11-05"), d(2026, 11, 10))["health"]["decisions"]) == ["red", "row 1 needed by 2026-11-05"], str(o)))
    attempt("R9 T1 mutant: review date in the past turns risk amber", lambda: ((o := evaluate(t1(review="2026-11-01"), d(2026, 11, 10))["health"]["risk"]) == ["amber", "R1 past review date"], str(o)))
    attempt("R9 T1 status block is read from the Status section and diffed", lambda: (
        (r := evaluate(f := t1(), d(2026, 11, 10)), block_of(f))[1] is not None and
        any(x.startswith("health.schedule:") for x in diffs(r, block_of(f))), ""))
    attempt("R9 the five T2 files take precedence over CHARTER.md", lambda: (
        (f := {**fx("governed-t2"), "CHARTER.md": fill()}) is not None and from_charter(f) is f, ""))

    # ---- R10: --write (disk, inside a directory this test creates and removes) ----
    def stale_status(today="2026-09-28", eol="\n", bom=b""):
        r = ev("governed-t2", today)
        L = [("position: 2026-09-01 hand-written position" if x.startswith("position:") else "changed_since_last: hand-written change line" if x.startswith("changed_since_last:")
              else "blockers: none" if x.startswith("blockers:") else x) for x in render(r)]
        doc = "# Status\n\n## Status block\n\n```yaml\n" + "\n".join(L) + "\n```\n\n## Notes\n\n- note one\n- note two\n"
        return bom + doc.replace("\n", eol).encode("utf-8")
    def proj_with(t, status, muts=(), name="proj"):
        files = fx("governed-t2")
        for m in muts:
            files = m(files)
        files["STATUS.md"] = status
        return mkproj(t, files, name)
    TODAY = d(2026, 10, 1)
    def r10a():
        with tmpdir() as t:
            orig = stale_status()
            p = proj_with(t, orig)
            os.chmod(p / "STATUS.md", 0o640)
            mode0 = (p / "STATUS.md").stat().st_mode  # Windows keeps only the read-only bit, so compare with the mode before the write
            code, out, err = cap(write_mode, str(p), TODAY, None)
            new = (p / "STATUS.md").read_bytes()
            mode_ok = (p / "STATUS.md").stat().st_mode == mode0
            baks = sorted(x.name for x in p.glob("STATUS.md.bak-*"))
            md5 = re.search(r"^md5: ([0-9a-f]{32})$", out, re.M)
            c2, o2, e2 = cap(write_mode, str(p), TODAY, None)
            baks2 = sorted(x.name for x in p.glob("STATUS.md.bak-*"))
            lines = new.decode().splitlines()
            return (code == 0 and mode_ok and baks == ["STATUS.md.bak-2026-10-01"] and (p / baks[0]).read_bytes() == orig and md5 and md5[1] == hashlib.md5(new).hexdigest()
                    and "backup: " in out and "reminder: update position and changed_since_last by hand" in out and "next_milestone.forecast_date" in out
                    and c2 == 0 and o2.strip() == "no change" and baks2 == baks
                    and "position: 2026-09-01 hand-written position" in lines and "changed_since_last: hand-written change line" in lines
                    and new.decode().endswith("\n## Notes\n\n- note one\n- note two\n") and "updated: 2026-10-01" in lines), f"{code} {baks} {baks2} {out[-200:]} {err}"
    attempt("R10 first run writes with a byte-equal backup and md5; second run prints 'no change' and makes no backup; prose and Notes kept", r10a)
    def r10b():
        with tmpdir() as t:
            orig = stale_status(eol="\r\n", bom=b"\xef\xbb\xbf")
            p = proj_with(t, orig)
            code, out, err = cap(write_mode, str(p), TODAY, None)
            new = (p / "STATUS.md").read_bytes()
            ol, nl = orig.split(b"\n"), new.split(b"\n")
            keys = {"updated", "schedule", "risk", "decisions", "outcome", "overall", "id", "baseline_date", "current_target_date", "forecast_date", "variance_working_days",
                    "per_done_milestone", "running_median", "decisions_pending", "oldest_needed_by", "risks_open", "last_change_record", "unbased_estimates"}
            chg = [(a, b) for a, b in zip(ol, nl) if a != b]
            ok = (code == 0 and new.startswith(b"\xef\xbb\xbf") and new.count(b"\n") == new.count(b"\r\n") and len(ol) == len(nl) and chg and
                  all(re.match(rb"\s*(\w+):", a)[1].decode() in keys and b.endswith(b"\r") for a, b in chg))
            return bool(ok), f"{code} {len(chg)} changed lines {err}"
    attempt("R10 CRLF and BOM kept; only computed lines differ", r10b)
    def r10c():
        with tmpdir() as t:
            p = proj_with(t, stale_status(), [sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-12")])
            before = snapshot(p)
            code, out, err = cap(write_mode, str(p), TODAY, None)
            return code == 4 and out.strip() == "REFUSED: re-baseline needed for M2; run groundwork status" and snapshot(p) == before, f"{code} {out!r}"
    attempt("R10 refusal on tolerance: exit 4, nothing written", r10c)
    def r10d():
        with tmpdir() as t:
            orig = stale_status()
            p = proj_with(t, orig)
            (p / "STATUS.md.bak-2026-10-01").write_bytes(b"older")
            code, out, err = cap(write_mode, str(p), TODAY, None)
            ok1 = code == 0 and (p / "STATUS.md.bak-2026-10-01-2").read_bytes() == orig and (p / "STATUS.md.bak-2026-10-01").read_bytes() == b"older"
            p2 = proj_with(t, orig, name="full")
            for n in [""] + [f"-{i}" for i in range(2, 10)]:
                (p2 / f"STATUS.md.bak-2026-10-01{n}").write_bytes(b"x")
            before = snapshot(p2)
            c2, o2, e2 = cap(write_mode, str(p2), TODAY, None)
            return ok1 and c2 == 3 and snapshot(p2) == before, f"{code} {c2} {e2}"
    attempt("R10 backup name takes -2 when taken; refuses with exit 3 beyond -9", r10d)
    def r10e():
        with tmpdir() as t:
            out = []
            for nm, st, mu in (("noblock", fx("governed-t2")["STATUS.md"], ()), ("baddate", stale_status(), [sub("PLAN.md", "baseline_date: 2026-10-02", "baseline_date: 2026-13-45")]),
                               ("missingkey", stale_status().replace(b"variance_working_days: 0\n", b""), ())):
                p = proj_with(t, st, mu, name=nm)
                before = snapshot(p)
                code, o, e = cap(write_mode, str(p), TODAY, None)
                out.append(code == 3 and snapshot(p) == before)
            return all(out), str(out)
    attempt("R10 no block, parse error, block without a computed key: exit 3, nothing written", r10e)
    def r10f():
        with tmpdir() as t:
            f = fill()
            f = f.replace("updated: 2026-11-10", "updated: 2026-11-09", 1)
            p = mkproj(t, {"CHARTER.md": f}, "t1")
            code, out, err = cap(write_mode, str(p), d(2026, 11, 10), None)
            new = (p / "CHARTER.md").read_text(encoding="utf-8")
            c2, o2, e2 = cap(write_mode, str(p), d(2026, 11, 10), None)
            return (code == 0 and (p / "CHARTER.md.bak-2026-11-10").read_text(encoding="utf-8") == f and new.split("## Status")[0] == f.split("## Status")[0]
                    and "health:\n  schedule: green | M1 ON TRACK" in new and c2 == 0 and o2.strip() == "no change"), f"{code} {err} {o2}"
    attempt("R10 at T1 the backup and the write go to CHARTER.md; text before the Status section is unchanged", r10f)

    # ---- R11: --portfolio ----
    def r11():
        with tmpdir() as t:
            t = Path(t)
            blk = lambda mid, dt: f"# Status\n\n```yaml\nupdated: 2026-10-01\nnext_milestone:\n  id: {mid}\n  current_target_date: {dt}\n```\n"
            (t / "work" / "alpha" / "notes" / "project").mkdir(parents=True)
            (t / "work" / "alpha" / "notes" / "project" / "STATUS.md").write_text(blk("M2", "2026-10-02"), encoding="utf-8")
            (t / "work" / "beta" / "data" / "notes" / "project").mkdir(parents=True)
            ch = fill().replace("next_milestone:\n  id:\n  baseline_date:\n  current_target_date:", "next_milestone:\n  id: M1\n  baseline_date: 2026-11-16\n  current_target_date: 2026-11-16", 1)
            (t / "work" / "beta" / "data" / "notes" / "project" / "CHARTER.md").write_text(ch, encoding="utf-8")
            hdr = "| name | path | profile | tier | state | next milestone | next milestone date |\n|---|---|---|---|---|---|---|\n"
            rows = ["| Alpha | C:\\Work\\alpha | software | T2 | ACTIVE | M2 | 2026-10-02 |", "| Beta | c:\\work\\beta | kernel only | T1 | ACTIVE | M1 | 2026-11-30 |",
                    "| Gamma | D:\\Elsewhere\\gamma | writing | T1 | ACTIVE | M1 | 2026-10-01 |", "| Delta | unknown | other | T1 | PAUSED | unknown | unknown |"]
            (t / "PORTFOLIO.md").write_text("# Portfolio\n\n## Projects\n\n" + hdr + "\n".join(rows) + "\n\n## Loose ends\n", encoding="utf-8")
            before = snapshot(t)
            lines, code = portfolio_mode(str(t / "PORTFOLIO.md"), [("C:\\Other", str(t / "nowhere")), ("C:\\Work", str(t / "work"))])
            want = ["Beta: profile 'kernel only' is not a label", "Beta: next milestone M1 2026-11-30 vs STATUS M1 2026-11-16", "Gamma: unreachable (path not found)", "Delta: unreachable (no path)"]
            l2, c2 = portfolio_mode(str(t / "PORTFOLIO.md"), [("C:\\Work\\alpha", str(t / "nowhere")), ("C:\\Work", str(t / "work"))])
            (t / "P2.md").write_text("# Portfolio\n\n## Projects\n\n" + hdr + rows[0] + "\n", encoding="utf-8")
            l3, c3 = portfolio_mode(str(t / "P2.md"), [("C:\\Work", str(t / "work"))])
            before2 = {k: v for k, v in before.items()}
            after = {k: v for k, v in snapshot(t).items() if k in before2}
            return (lines[:-1] == want and code == 2 and "Alpha: unreachable (path not found)" in l2 and l3 == ["portfolio: 1 rows, 0 findings"] and c3 == 0 and after == before2), f"{lines} {l2} {l3}"
    attempt("R11 root-map (first matching prefix wins, backslashes, case-insensitive), unreachable, row mismatch, profile flag, exit 2; clean portfolio exits 0; nothing written", r11)

    def r11b():
        with tmpdir() as t:
            t = Path(t)
            blk = "# Status\n\n```yaml\nupdated: 2026-10-01\nnext_milestone:\n  id: M3\n  current_target_date: 2026-12-03\n```\n"
            pj = t / "work" / "alpha" / "notes" / "project"
            pj.mkdir(parents=True)
            (pj / "STATUS.md").write_text(blk, encoding="utf-8")
            os.utime(pj / "STATUS.md", (1794838323, 1794838323))
            gj = t / "work" / "gamma" / "notes" / "project"
            gj.mkdir(parents=True)
            (gj / "STATUS.md").write_text("# Status\n\n```yaml\nupdated: 2026-10-01\n```\n", encoding="utf-8")
            (t / "work" / "bare").mkdir()
            mt = date.fromtimestamp(1794838323).isoformat()
            hdr = "| name | path | profile | tier | state | next milestone | next milestone date | remaining hours | kill criteria met (yes/no) | last touched |\r\n|---|---|---|---|---|---|---|---|---|---|\r\n"
            rows = ["| Alpha | C:\\Work\\alpha | skill-building | T2 | ACTIVE |  M2  | 2026-11-19 | unknown | unknown | 2026-11-09 |",
                    "| Bare | C:\\Work\\bare | other | T1 | PAUSED | M1 | 2026-10-07 | unknown | no | 2026-10-07 |",
                    "| Gamma | C:\\Work\\gamma | writing | T1 | ACTIVE | M1 | 2026-10-01 | unknown | no | 2099-01-01 |"]
            src = "# Portfolio\n\r\n## Projects\r\n\r\n" + hdr + "\r\n".join(rows) + "\r\n\r\n## Loose ends\r\n"
            P = t / "PORTFOLIO.md"
            P.write_bytes(b"\xef\xbb\xbf" + src.encode("utf-8"))
            maps = [("C:\\Work", str(t / "work"))]
            l1, c1 = portfolio_mode(str(P), maps, write=True, today=date(2026, 11, 17))
            got = P.read_bytes()
            bak = t / "PORTFOLIO.md.bak-2026-11-17"
            exp = b"\xef\xbb\xbf" + src.replace(rows[0], f"| Alpha | C:\\Work\\alpha | skill-building | T2 | ACTIVE |  M3  | 2026-12-03 | unknown | unknown | {mt} |").encode("utf-8")
            l2, c2 = portfolio_mode(str(P), maps, write=True, today=date(2026, 11, 17))
            (t / "Q.md").write_bytes(b"# Portfolio\n\n## Projects\n\n| name | path | profile |\n|---|---|---|\n| X\xe9 | unknown | other |\n")
            try:
                portfolio_mode(str(t / "Q.md"), maps, write=True, today=date(2026, 11, 17))
                strict = False
            except ParseError:
                strict = True
            ok = (got == exp and bak.is_file() and bak.read_bytes() == b"\xef\xbb\xbf" + src.encode("utf-8") and "no change" in l2
                  and not (t / "PORTFOLIO.md.bak-2026-11-17-2").exists() and c1 == 2 and c2 == 2 and strict
                  and any(x.startswith("Gamma: ") and "next_milestone" in x for x in l1)
                  and "Bare: unreachable (no STATUS.md or CHARTER.md under notes/project)" in l1
                  and (pj / "STATUS.md").read_text(encoding="utf-8") == blk)
            return ok, f"{l1} {l2}"
    attempt("R11b --portfolio --write: refreshes only next milestone, date and last touched from STATUS; keeps BOM, mixed line endings and cell padding; never moves last touched earlier; flags a block without next_milestone; refuses non-UTF-8; verified backup; second run writes nothing", r11b)

    # ---- metamorphic tests ----
    def meta_days():
        bad = []
        for wk in WEEKS:
            for a in (d(2026, 1, 1) + timedelta(i) for i in range(0, 120, 7)):
                for k in range(1, 30):
                    x = a + timedelta(k)
                    if x.weekday() not in WEEKS[wk] and wd_between(a, x, wk) != wd_between(a, x - timedelta(1), wk):
                        bad.append((wk, str(a), str(x)))
        return not bad, str(bad[:2])
    attempt("metamorphic: extending a range by a non-working day changes no working-day count (both week types, 17 x 29 ranges)", meta_days)
    def meta_var():
        var = lambda target, wk: int(ev("governed-t2", "2026-09-28", [sub("PLAN.md", "current_target_date: 2026-10-02", f"current_target_date: {target}")], wk)["variance_working_days"])
        # Friday 2026-10-09: non-working under sun-thu, working under mon-fri; Saturday 2026-10-10: non-working under both.
        return (var("2026-10-09", "sun-thu") == var("2026-10-08", "sun-thu") and var("2026-10-10", "sun-thu") == var("2026-10-09", "sun-thu") and
                var("2026-10-10", "mon-fri") == var("2026-10-09", "mon-fri") and var("2026-10-09", "mon-fri") == var("2026-10-08", "mon-fri") + 1), ""
    attempt("metamorphic: a day inserted before the target leaves the variance of the week type where it is not a working day unchanged, and moves the other", meta_var)
    def meta_raid():
        rows = ["| R1 | R | a | t | r | 2026-09-01 | n/a | n/a | WATCHING |", "| R2 | R | b | t | r | n/a | n/a | n/a | OPEN |", "| A1 | A | c | t | r | 2026-12-01 | 2026-09-01 | n/a | OPEN |",
                "| D1 | D | d | t | r | 2026-12-01 | n/a | 2026-09-10 | OPEN |", "| R3 | R | e | t | r | 2026-12-01 | n/a | n/a | CLOSED |"]
        hd = "| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |\n|---|---|---|---|---|---|---|---|---|\n"
        outs = []
        for order in (rows, rows[::-1], rows[2:] + rows[:2], rows[1::2] + rows[0::2]):
            outs.append({k: v[0] for k, v in ev("governed-t2", "2026-09-28", [put("RAID.md", "# RAID\n\n" + hd + "\n".join(order) + "\n")])["health"].items()})
        return all(o == outs[0] for o in outs) and outs[0]["risk"] == "red", str(outs[:2])
    attempt("metamorphic: reordering RAID rows changes no level (four orders, red from D1 either way)", meta_raid)
    def meta_raid2():
        rows = ["| R1 | R | a | t | r | 2026-09-01 | n/a | n/a | WATCHING |", "| R2 | R | b | t | r | n/a | n/a | n/a | OPEN |", "| A1 | A | c | t | r | 2026-12-01 | 2026-09-01 | n/a | OPEN |"]
        hd = "| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |\n|---|---|---|---|---|---|---|---|---|\n"
        a = ev("governed-t2", "2026-09-28", [put("RAID.md", hd + "\n".join(rows) + "\n")])["health"]["risk"]
        b = ev("governed-t2", "2026-09-28", [put("RAID.md", hd + "\n".join(rows[::-1]) + "\n")])["health"]["risk"]
        return a[0] == b[0] == "amber" and sorted(a[1].split(", ")) != [] , f"{a} {b}"
    attempt("metamorphic: reordering amber RAID rows changes no level", meta_raid2)

    # ---- fix round: one case per reviewer finding ----
    def stat_lines(tag, today="2026-10-01"):
        return [("position: hand" if x.startswith("position:") else "changed_since_last: hand" if x.startswith("changed_since_last:") else "blockers: none" if x.startswith("blockers:") else x.replace("last_change_record: none", f"last_change_record: {tag}"))
                for x in render(ev("governed-t2", today))]
    def f1():  # SEV1-1: reading and writing use the same span, fence line with trailing blank included
        r = ev("governed-t2", "2026-10-01")
        text = "# S\n\n```yaml \n" + "\n".join(stat_lines("CR-77")) + "\n```\n\n```yaml\n" + "\n".join(stat_lines("CR-99")) + "\n```\n"
        cur, new = parse_block(text), rewrite(text, r)
        sp = find_block(text.split("\n"))
        return (cur["last_change_record"] == "CR-77" and sp == (3, 3 + len(stat_lines("x"))) and "last_change_record: CR-99" in new and "CR-77" not in new
                and parse_block(new)["last_change_record"] == "none" and diffs(r, parse_block(new)) == []), f"{cur.get('last_change_record')} {sp}"
    attempt("fix SEV1-1: --write rewrites exactly the block parse_block reads (decoy fence with a trailing blank)", f1)
    def f2():  # SEV1-2: at T1 only the Status section is read or written
        text = fill()
        full = "```yaml\n" + "\n".join(stat_lines("CR-77")) + "\n```\n\n"
        dec = text.replace("## Plan\n", full + "## Plan\n", 1)
        r = evaluate(from_charter({**{n: None for n in FILES}, "CHARTER.md": dec}), d(2026, 11, 10))
        cur, new = parse_block(dec, True), rewrite(dec, r, True)
        nodec = text[:text.rindex("\n## Status")] + "\n## Notes\n\n" + full
        return (cur is not None and cur["updated"] == "2026-11-10" and cur.get("last_change_record") != "CR-77"
                and new.split("## Plan")[0] == dec.split("## Plan")[0] and new.rsplit("\n## Status", 1)[1] != dec.rsplit("\n## Status", 1)[1]
                and parse_block(nodec, True) is None and parse_block(nodec) is not None), str(cur and cur.get("last_change_record"))
    attempt("fix SEV1-2: at T1 the block is read and written only inside the Status section", f2)
    def f3():  # SEV2-3: no id is a parse error, never a traceback
        out = []
        for old, new in (("- id: M2\n  result_path", "- result_path"), ("(none)", "- date: 2026-09-25\n  milestone: M2\n  new_baseline: M2 2026-10-06\n")):
            try:
                ev("governed-t2", "2026-09-28", [sub("PLAN.md", old, new)])
                out.append("no error")
            except ParseError as e:
                out.append(bool(re.match(r"PLAN\.md:\d+: .*no id", str(e))))
        with tmpdir() as t:
            p = mkproj(t, sub("PLAN.md", "- id: M2\n  result_path", "- result_path")(fx("governed-t2")), "noid")
            code, o, e = cap(check_mode, str(p), d(2026, 9, 28), None, False)
        return out == [True, True] and code == 3 and "PLAN.md:" in e, f"{out} {code} {e}"
    attempt("fix SEV2-3: a milestone or change record without id is a parse error naming file and line (exit 3)", f3)
    def f4():  # SEV2-4 and SEV3-8: R7 empty forms and 'not applicable' needing ': <word>'
        e = lambda v: ev("governed-t2", "2026-09-28", [sub("PLAN.md", "  verified: 2026-09-14", f"  verified:{v}")])["checks"]
        want = ["CHECK: M1 DONE without verified date"]
        bad = [v for v in ("", " ''", ' ""', " not applicable.", " not applicable -", " not applicable (none)", " not applicable :", " not applicable:  ", " Not Applicable") if e(v) != want]
        good = [v for v in (" not applicable: x", " Not applicable : validated", ' "not applicable: reason"', " 2026-09-14") if e(v) != []]
        return not bad and not good, f"{bad} {good}"
    attempt("fix SEV2-4 and SEV3-8: R7 CHECK for '', \"\" and bare 'not applicable'; a reason needs ':' and a word", f4)
    def f5():  # SEV2-5: exact H2 titles at T1
        text = fill().replace("## Plan\n", "## Planning notes\n\nfree text\n\n## Plan\n", 1)
        f = from_charter({**{n: None for n in FILES}, "CHARTER.md": text})
        r = evaluate(f, d(2026, 11, 10))
        g = from_charter({**{n: None for n in FILES}, "CHARTER.md": fill().replace("## Plan\n", "## Planning\n", 1)})
        return r["health"]["schedule"] == ["green", "M1 ON TRACK"] and g["PLAN.md"] is None, str(r["health"]["schedule"])
    attempt("fix SEV2-5: '## Planning notes' is not the Plan; a charter whose only plan heading is '## Planning' has none", f5)
    def f6():  # SEV3-6
        out = []
        for v in ("3-5", "3 days", "soon", "~3", "-2", "2,5"):
            try:
                ev("governed-t2", "2026-09-28", [sub("PLAN.md", "  status: ON TRACK", f"  status: ON TRACK\n  remaining: {v}")])
                out.append(f"{v}: no error")
            except ParseError as e:
                out.append(bool(re.match(r"PLAN\.md:\d+: remaining must be a single number", str(e))) or str(e))
        ok = ev("governed-t2", "2026-09-28", [sub("PLAN.md", "  status: ON TRACK", "  status: ON TRACK\n  remaining: 2.5")])["milestones"][0]["forecast"]
        return out == [True] * 6 and ok.startswith("2026-10-01"), f"{out} {ok}"
    attempt("fix SEV3-6: remaining that is not a single number is a parse error naming the line", f6)
    def f7():  # SEV3-7
        out = lambda tg, rs: ev("governed-t2", "2026-09-28", [sub("BRIEF.md", "Measured at the readout", f"Measured at the readout\n- target: {tg}\nMeasured at the readout"), add("STATUS.md", f"\n## Notes\n- result: {rs} on 2026-11-13\n")])["health"]["outcome"]
        nc = ["amber", "result recorded, not comparable with target"]
        return (out(">= 0,5", "0.7") == nc and out(">= 5", "5,000") == nc and out(">= 5", "0,7") == nc and out(">= 5", "1e3") == nc and out(">= 5%", "5") == nc
                and out(">= 0.5", "0.7") == ["green", "result 0.7 meets target >= 0.5"]), str((out(">= 0,5", "0.7"), out(">= 5", "5,000")))
    attempt("fix SEV3-7: a decimal comma or any number not read whole is 'not comparable', never a partial parse", f7)
    def f9():  # SEV3-9
        with tmpdir() as t:
            (Path(t) / "P.md").write_text("# P\n\n## Projects\n\n| name | path | profile | tier | state | next milestone | next milestone date |\n|---|---|---|---|---|---|---|\n"
                                          "| A | unknown | Software | T2 | ACTIVE | unknown | unknown |\n| B | unknown | software | T2 | ACTIVE | unknown | unknown |\n", encoding="utf-8")
            lines, code = portfolio_mode(str(Path(t) / "P.md"), [])
        return "A: profile 'Software' is not a label" in lines and not any(x.startswith("B: profile") for x in lines) and code == 2, str(lines)
    attempt("fix SEV3-9: portfolio profile labels are case-sensitive", f9)
    def f10():  # SEV3-10
        text = fill()
        bad = text.replace("  status: ON TRACK\n", "  status: ON TRACK\n  remaining: soon\n", 1)
        want = next(i for i, x in enumerate(bad.split("\n"), 1) if x == "  remaining: soon")
        try:
            evaluate(from_charter({**{n: None for n in FILES}, "CHARTER.md": bad}), d(2026, 11, 10))
            m1 = "no error"
        except ParseError as e:
            m1 = str(e)
        bk = text.replace("health:\n", "health:\nnot a key value line\n", 1)
        want2 = next(i for i, x in enumerate(bk.split("\n"), 1) if x == "not a key value line")
        try:
            parse_block(bk, True)
            m2 = "no error"
        except ParseError as e:
            m2 = str(e)
        return m1.startswith(f"CHARTER.md:{want}: remaining") and m2.startswith(f"CHARTER.md:{want2}: line is not"), f"{m1} | {m2} | {want} {want2}"
    attempt("fix SEV3-10: T1 parse errors name CHARTER.md and the real line number", f10)
    def f11():  # SEV3-11
        out = []
        with tmpdir() as t:
            for nm, st in (("same", False), ("stale", True)):
                files = sub("PLAN.md", "  verified: 2026-09-14", "  verified:")(fx("governed-t2"))
                files["STATUS.md"] = "# S\n\n```yaml\n" + "\n".join(ev_lines(files, st)) + "\n```\n"
                p = mkproj(t, files, nm)
                before = snapshot(p)
                code, o, e = cap(write_mode, str(p), d(2026, 10, 1), None)
                out.append(code == 2 and "CHECK: M1 DONE without verified date" in o and snapshot(p) == before)
        return all(out), str(out)
    def ev_lines(files, stale):  # status lines as the rules give them for these (mutated) files: empty diff, or one stale value
        L = [x.replace("(not computed: writer prose)", "hand") for x in render(evaluate(files, d(2026, 10, 1)))]
        return [x.replace("last_change_record: none", "last_change_record: CR-99") for x in L] if stale else L
    attempt("fix SEV3-11: --write with CHECK lines prints them (empty or non-empty diff), exits 2 and writes nothing", f11)
    def f12():  # SEV3-12
        with tmpdir() as t:
            p = mkproj(t, fx("governed-t2"), "sym")
            real = Path(t) / "real_status.md"
            real.write_bytes(stale_status())
            (p / "STATUS.md").unlink()
            try:
                os.symlink(real, p / "STATUS.md")
            except OSError as x:  # Windows without Developer Mode or admin: WinError 1314
                return "SKIP", f"symlinks unavailable on this OS account: {x.__class__.__name__}"
            before = hashlib.md5(real.read_bytes()).hexdigest()
            code, o, e = cap(write_mode, str(p), TODAY, None)
            return (code == 3 and "symlink" in e and (p / "STATUS.md").is_symlink() and hashlib.md5(real.read_bytes()).hexdigest() == before
                    and not list(p.glob("STATUS.md.bak-*"))), f"{code} {e}"
    attempt("fix SEV3-12: --write on a symlinked STATUS.md refuses with exit 3 and the word symlink", f12)
    def f13():  # SEV3-13
        with tmpdir() as t:
            files = {**fx("governed-t2"), "CHARTER.md": fill()}
            p = mkproj(t, files, "both")
            present = ", ".join(n for n in T2 if files.get(n) is not None)
            code, o, e = cap(check_mode, str(p), d(2026, 9, 28), None, False)
            r = evaluate(files, d(2026, 9, 28))
        want = f"CHECK: both CHARTER.md and {present} present; T2 files used"
        return code == 2 and want in o and r["health"]["schedule"][1].startswith("M2"), f"{code} {want}"
    attempt("fix SEV3-13: CHARTER.md beside T2 files prints a CHECK line (exit 2) and the T2 files are used", f13)
    # ---- G2 to G4: registry notes, plan uplift, escaped pipes ----
    attempt("G2 registry(): paths with spaces and anchors, empty and not applicable entries skipped", lambda: (
        (o := registry("```yaml\nregistry:\n  brief: project/BRIEF.md\n  requirements:\n  plan: C:\\My Proj\\PLAN.md#milestones\n  decisions: not applicable: none\n```\n"))
        == [("brief", "project/BRIEF.md"), ("plan", "C:\\My Proj\\PLAN.md")], str(o)))
    attempt("F3 registry(): a second 'registry:' line after the first block ends it, so the second block is not read", lambda: (
        (o := registry("registry:\n  brief: BRIEF.md\nregistry:\n  risks: RAID.md\n"))
        == [("brief", "BRIEF.md")], str(o)))
    def g2():
        with tmpdir() as t:
            files = fx("governed-t2-decisions")
            a = cap(check_mode, str(mkproj(t, files, "full")), d(2026, 9, 28), None, False)
            b = cap(check_mode, str(mkproj(t, {**files, "DECISIONS.md": None, "RAID.md": None}, "part")), d(2026, 9, 28), None, False)
        want = ["registry: risks names project/RAID.md; RAID.md is not in the project folder, so risks is graded as absent",
                "registry: decisions names project/DECISIONS.md; DECISIONS.md is not in the project folder, so decisions is graded as absent"]
        return "registry:" not in a[1] and all(w in b[1] for w in want) and b[0] in (0, 2), f"{a[0]} {b[0]} {b[1][-400:]}"
    attempt("G2 registry files absent from the folder are named in the text report, which is not a parse error", g2)
    NOHIST = [sub("PLAN.md", "  actual_date: 2026-09-14", "  actual_date:"), sub("PLAN.md", "  status: DONE", "  status: ON TRACK")]
    PU = lambda v: (lambda f: {**f, "PLAN.md": f["PLAN.md"].replace("uplift: (no history)", f"uplift: {v}")})
    def g3():
        o1, o2 = fc("2026-09-10", NOHIST, 1), fc("2026-09-10", NOHIST + [PU("1.5")], 1)
        return o1.endswith("(forecast basis: none)") and "forecast basis" not in o2 and o2[:10] > o1[:10], f"{o1} | {o2}"
    attempt("G3 the plan's own uplift is used when the project has no DONE ratio, and the basis suffix goes", g3)
    def g3b():
        o1, o2 = fc("2026-09-28"), fc("2026-09-28", [PU("3")])
        return o1 == o2, f"{o1} | {o2}"
    attempt("G3 the plan's uplift does not replace this project's own median", g3b)
    attempt("G4 cells(): an escaped pipe stays inside its cell", lambda: ((o := cells("| A1 | north\\|south | x |")) == ["A1", "north|south", "x"], str(o)))
    R_PIPE = "| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |\n|---|---|---|---|---|---|---|---|---|\n| R1 | R | vendor north\\|south | test | resp | 2026-12-01 | n/a | n/a | OPEN |\n"
    attempt("G4 _set_cells() writes the indexed cell when an earlier cell holds an escaped pipe", lambda: (
        (o := _set_cells("| a\\|b | old | c |", {1: "new"})) == "| a\\|b | new | c |", o))
    attempt("G4 a RAID row with an escaped pipe parses (no exit 3)", lambda: (
        (o := ev("governed-t2", "2026-09-28", [put("RAID.md", R_PIPE)])["health"]["risk"]) == ["green", "1 live, none past review"], str(o)))

    # ---- F5: milestone ids other than M<number> ----
    def ren(files):  # the same plan with M1, M2 and M3 named G2, G2b and G3
        return {**files, "PLAN.md": re.sub(r"\bM([123])\b", lambda m: {"1": "G2", "2": "G2b", "3": "G3"}[m[1]], files["PLAN.md"])}
    def f5a():
        a, b = (ev("governed-t2", "2026-09-28", x) for x in ([], [ren]))
        fa, fb = ([m["forecast"] for m in r["milestones"]] for r in (a, b))
        return fa == fb and fb[1] == "2026-10-07", f"{fa} {fb}"
    attempt("F5 forecasts do not depend on how milestones are named", f5a)
    def f5b():
        done = lambda f: {**f, "PLAN.md": f["PLAN.md"].replace("  actual_date:\n", "  actual_date: 2026-09-28\n", 1).replace("  status: ON TRACK", "  status: DONE", 1)}
        o = ev("governed-t2", "2026-09-28", [ren, done])["per_done_milestone"]
        return o == "G2 1.2, G2b 1.25", o
    attempt("F5 a DONE milestone's ratio starts at its dependency's actual date, whatever the ids", f5b)
    def f5c():
        o = dep_ids(dict(id="G3", deps="G2b; G2 is not a dependency; D3; WP-1, G3"), id_rx(["G2", "G2b", "G3", "WP-1"]))
        return o == ["G2b", "WP-1"], str(o)
    attempt("F5 G2 is not read inside G2b, 'not a dependency' holds for any id, a RAID id is ignored", f5c)
    F5CR = CR.replace("M2", "G2b")
    SLIP = [ren, sub("PLAN.md", "current_target_date: 2026-10-02", "current_target_date: 2026-10-06")]
    def f5d():
        o = [ev("governed-t2", "2026-09-28", SLIP + x)["health"]["schedule"][0] for x in
             ([], [crs(F5CR)], [crs(F5CR.replace("new_baseline: ", "new_baseline: G2b "))])]
        return o == ["amber", "green", "green"], str(o)
    attempt("F5 an approved change record re-baselines a milestone named G2b, with or without the id before the date", f5d)
    def f5e():
        prose = "new_baseline: D6 OPEN, needed by "
        o = [parse_plan(f(fx("governed-t2"))["PLAN.md"])[1][0]["pairs"] for f in
             (lambda x: crs(F5CR.replace("new_baseline: ", prose))(ren(x)), crs(CR.replace("new_baseline: ", prose)))]
        return o == [[], [("M2", d(2026, 10, 6))]], str(o)
    attempt("F5 a date belonging to another item in the prose does not re-baseline G2b; an M<number> record reads as before", f5e)
    def f5f():
        o = [parse_plan(crs(F5CR.replace("new_baseline: ", f"new_baseline: {i} baseline "))(ren(fx("governed-t2")))["PLAN.md"])[1][0]["pairs"] for i in ("G3", "G2b")]
        return o == [[], [("G2b", d(2026, 10, 6))]], str(o)
    attempt("F5 a record for G2b whose new_baseline opens with G3's id re-baselines neither; with its own id it re-baselines G2b", f5f)

    if not nested:
        def f14():  # SEV3-14: absent fixtures and template are FAIL lines, never a crash
            code, o, e = cap(selftest, str(Path(root) / "no-such-fixture-root"), str(Path(root) / "no-such-template.md"), True)
            return code == 1 and "FAIL  R9 CHARTER.md at T1" in o and "FAIL  R10 at T1" in o and "selftest:" in o, f"{code} {o[-200:]}"
        attempt("fix SEV3-14: with fixtures and template absent the self-test reports FAIL lines and exits 1", f14)

    print(f"selftest: {res.count(True)} passed, {res.count(False)} failed" + (f", {len(skipped)} skipped" if skipped else ""))
    return 0 if all(res) else 1

if __name__ == "__main__":
    sys.exit(main())
