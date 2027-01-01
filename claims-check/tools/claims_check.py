"""claims_check: mechanical checks for the claims a codebase makes about itself.

  python claims_check.py --root REPO refs src/pkg [--strict] [--base PREFIX ...] [--decisions FILE --id-pattern REGEX]
  python claims_check.py --root REPO read src/pkg [--package NAME] [--model haiku] [--plants plants.json]
  python claims_check.py --root REPO demo [--model haiku]
  python claims_check.py --root REPO seed src/pkg plants.json --dest .scratch/claims-b/pkg
  python claims_check.py --root REPO score src/pkg plants.json run.json

refs   lists path references, run lines and decision ids in comments and docstrings that do not resolve. Read-only.
read   copies the Python files of one package, has one Claude Code reader compare its comments with its code, and
       checks every quote in the report. The code goes to the model provider of your Claude Code login.
demo   the same run on the small package shipped with this skill, which holds 10 false comments with a known answer.
seed   copies a package and applies planted false claims to the copy. The source is never written.
score  matches a reader's report against the plants and lists the remaining hypotheses. Read-only.

Standard library only. Once its arguments parse, every command prints a BLOCK line first and a RESULT line last.
Exit codes: 0 done, 1 refused, failed on content or only partly read, 2 cannot start or a file could not be read or
written. refs exits 0 whatever it finds, or 1 with --strict when a reference or an id is missing.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import io
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tokenize
import warnings
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

if sys.version_info < (3, 12):
    print("RESULT: STOP, claims_check needs Python 3.12 or later")
    sys.exit(2)

VERSION = "2.0"
SEED_DEST_ROOT = ".scratch"
READER_OUT = ".scratch/claims-check"
SKIP_DIRS = {".git", ".scratch", ".venv", "venv", "node_modules", "__pycache__"}
PLANT_FIELDS = ("id", "file", "old", "new")
CITE_SLACK = 2
CITE_SPAN_CAP = 10
EXTRA_HYPOTHESES = 6
MAX_FINDINGS = 16
MIN_QUOTE = 20
MAX_TURNS = 120
TIMEOUT_SECONDS = 1800
READER_TOOLS = ("Read", "Grep", "Glob")
READER_PROMPT = "Read brief.md in your working directory and carry it out."
SKILL = Path(__file__).resolve().parent.parent
PATH_REF = re.compile(
    r"(?<![\w/\\.-])((?:[\w.-]+[/\\])+[\w.-]+\."
    r"(?:py|pyi|md|json|jsonl|toml|yaml|yml|txt|csv|ps1|sh|cfg|ini)(?![\w-]|\.\w))(?::\d+)?"
)
RUN_LINE = re.compile(
    r"(?<![\w./\\-])(?:uv[ \t]+run|python3?(?:\.\d+)?|py)(?:[ \t]+(?:python3?(?:\.\d+)?|py|-\S+))*"
    r"[ \t]+([\w-][\w.-]*\.py)(?![\w/\\-]|\.\w)"
)
HYPOTHESIS = re.compile(r"^#{2,4}\s*(H\d+)\b", re.MULTILINE)
CLAIM_LINE = re.compile(r"^[\s>*-]*claim:(.*)$", re.MULTILINE | re.IGNORECASE)
CODE_LINE = re.compile(r"^[\s>*-]*code:(.*)$", re.MULTILINE | re.IGNORECASE)
CUT_TEXT = re.compile(r"compress|shorten|truncat|partial", re.IGNORECASE)
NOTHING_CUT = re.compile(r"\b(?:no|none|nothing|not|never|without)\b[^.;:,]*(?:compress|shorten|truncat|partial)\w*", re.IGNORECASE)
CITATION = re.compile(r"([\w./\\-]+\.py)`?:(\d+)(?:\s*-\s*(\d+))?")
TOKEN_ERRORS = (tokenize.TokenError, SyntaxError, UnicodeDecodeError, LookupError, ValueError)


@dataclass(frozen=True)
class Plant:
    id: str
    file: str
    old: str
    new: str
    start: int
    line: int
    last: int


def stop(message: str, code: int = 2) -> int:
    print(f"RESULT: STOP, {message}")
    return code


def decode(data: bytes) -> tuple[str, str]:
    encoding = tokenize.detect_encoding(io.BytesIO(data).readline)[0]
    return data.decode(encoding), encoding


def shown(text: str) -> str:
    """Text as printed: control, line-separator and bidi characters, U+FEFF and lone surrogates escaped, so a name cannot forge or reorder an output line or stop the print."""

    def esc(m: re.Match[str]) -> str:
        code = ord(m[0])
        return f"\\x{code:02x}" if code < 0x100 else f"\\u{code:04x}"

    return re.sub("[\x00-\x1f\x7f-\x9f\u200e\u200f\u2028-\u202e\u2066-\u2069\ufeff\ud800-\udfff]", esc, text)


def inside(scope: Path, path: Path) -> bool:
    """True for a regular file that is no symlink and whose real location is under the scope."""
    if path.is_symlink():
        return False
    try:
        return scope in path.resolve().parents
    except (OSError, RuntimeError):
        return False


def linked_folder(path: str) -> bool:
    """True for a folder symlink or a Windows junction, which a walk must not enter."""
    isjunction = getattr(os.path, "isjunction", None)
    return os.path.islink(path) or bool(isjunction and isjunction(path))


def scope_walk(scope: Path, suffix: str) -> tuple[list[Path], list[Path]]:
    """Files under the scope ending in suffix, and the linked folders pruned before descent."""
    found: list[Path] = []
    pruned: list[Path] = []
    for folder, dirs, files in os.walk(scope, followlinks=False):
        keep = []
        for name in dirs:
            if name in SKIP_DIRS:
                continue
            if linked_folder(os.path.join(folder, name)):
                pruned.append(Path(folder, name))
            else:
                keep.append(name)
        dirs[:] = keep
        found += [Path(folder, name) for name in files if os.path.normcase(name).endswith(suffix) and name not in SKIP_DIRS]
    return sorted(found), sorted(pruned)


def claude_folders(scope: Path) -> list[Path]:
    """Folders named .claude (any letter case, as NTFS does not tell them apart) under the scope, not entered through links. A reader started in a copy loads the hooks of
    a .claude/settings.json there, so seed leaves them out; refs does not use this."""
    found: list[Path] = []
    for folder, dirs, _ in os.walk(scope, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not linked_folder(os.path.join(folder, d))]
        found += [Path(folder, d) for d in dirs if d.casefold() == ".claude"]
        dirs[:] = [d for d in dirs if d.casefold() != ".claude"]
    return sorted(found)


def scope_files(scope: Path, suffix: str = ".py") -> list[Path]:
    return [path for path in scope_walk(scope, suffix)[0] if path.is_file() and inside(scope, path)]


def print_links(scope: Path, root: Path, suffix: str = ".py") -> int:
    """One SKIP line per linked folder, symlink or file outside the scope that scope_files leaves out."""
    found, pruned = scope_walk(scope, suffix)
    for path in pruned:
        print(f"SKIP {shown(path.relative_to(root).as_posix())}/: linked folder, not entered, read or copied")
    links = [path for path in found if not inside(scope, path)]
    for path in links:
        print(f"SKIP {shown(path.relative_to(root).as_posix())}: symlink or outside the scope, not read or copied")
    return len(pruned) + len(links)


def resolve_scope(root: Path, scope_arg: str, whole: bool = False) -> Path | None:
    """The scope folder, or None. With whole, the repository root itself is allowed."""
    scope = (root / scope_arg).resolve()
    return scope if scope.is_dir() and (root in scope.parents or (whole and scope == root)) else None


# ------------------------------------------------------------------------------------------------ refs


def collect_texts(path: Path) -> list[tuple[int, str]]:
    """Return (physical line, text) for every comment and every docstring line of one file."""
    data = path.read_bytes()
    text, _ = decode(data)
    lines = text.split("\n")
    items = [
        (tok.start[0], tok.string)
        for tok in tokenize.tokenize(io.BytesIO(data).readline)
        if tok.type == tokenize.COMMENT
    ]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(data)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) or not node.body:
            continue
        first = node.body[0]
        if not (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)):
            continue
        if not isinstance(first.value.value, str):
            continue
        end = first.value.end_lineno or first.value.lineno
        items += [(n, lines[n - 1]) for n in range(first.value.lineno, end + 1) if n <= len(lines)]
    return items


def basenames_under(root: Path) -> set[str]:
    names: set[str] = set()
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not linked_folder(os.path.join(folder, d))]
        names.update(files)
    return names


def ref_exists(root: Path, ref: str, bases: list[str]) -> bool:
    try:
        return any((root / prefix / ref).exists() for prefix in ["", *bases])
    except OSError:
        return False


def file_refs(path: Path, pattern: re.Pattern[str] | None) -> list[tuple[int, str, str]]:
    found: set[tuple[int, str, str]] = set()
    for line, text in collect_texts(path):
        found.update((line, "ref", m.group(1).replace("\\", "/")) for m in PATH_REF.finditer(text))
        found.update((line, "run", m.group(1)) for m in RUN_LINE.finditer(text))
        if pattern is not None:
            found.update(
                (line, "id", (m.group(1) if pattern.groups else None) or m.group(0)) for m in pattern.finditer(text)
            )
    return sorted(found)


def refs(
    root: Path, scope_arg: str, decisions: str | None, id_pattern: str | None, bases: list[str], strict: bool = False
) -> int:
    scope = resolve_scope(root, scope_arg, whole=True)
    if scope is None:
        return stop(f"scope is not a folder inside the repository: {scope_arg}")
    if bool(decisions) != bool(id_pattern):
        return stop("--decisions and --id-pattern must be given together")
    pattern, decision_text = None, ""
    if id_pattern and decisions:
        try:
            pattern = re.compile(id_pattern)
            decision_text = (root / decisions).read_text(encoding="utf-8")
        except (re.error, OSError, UnicodeDecodeError) as error:
            return stop(f"cannot use --decisions or --id-pattern ({error})")
    bases = [b.strip("/\\").replace("\\", "/") for b in bases]
    names: set[str] | None = None
    counts: Counter[str] = Counter()
    print_links(scope, root)
    for path in scope_files(scope):
        rel = shown(path.relative_to(root).as_posix())
        try:
            found = file_refs(path, pattern)
        except TOKEN_ERRORS as error:
            counts["skipped"] += 1
            print(f"SKIP {rel}: cannot be parsed ({error})")
            continue
        counts["files"] += 1
        for line, kind, value in found:
            if kind == "id" and not value:
                continue
            if kind == "id":
                counts["ids_checked"] += 1
                if not re.search(rf"(?<!\w){re.escape(value)}(?!\w)", decision_text):
                    counts["ids"] += 1
                    print(f"MISSING-ID {rel}:{line} {value}")
                continue
            if kind == "run":
                counts["runs_checked"] += 1
                if not ref_exists(root, value, bases):
                    counts["runs"] += 1
                    folder = path.parent.relative_to(root).as_posix()
                    note = f"it is in {shown(folder)}/" if (path.parent / value).is_file() else "nor beside this file"
                    print(f"RUN-LINE {rel}:{line} {value} is not at the repository root, {note}")
                continue
            counts["refs_checked"] += 1
            if ref_exists(root, value, bases):
                continue
            if (root / value.split("/")[0]).is_dir():
                counts["missing"] += 1
                print(f"MISSING {rel}:{line} {value}")
                continue
            counts["ambiguous"] += 1
            if names is None:
                names = basenames_under(root)
            note = " (basename exists elsewhere)" if value.rsplit("/", 1)[-1] in names else ""
            print(f"AMBIGUOUS {rel}:{line} {value}{note}")
    if counts["runs_checked"]:
        print(f"RUN LINES {counts['runs_checked']} checked, {counts['runs']} do not run from the repository root")
    ids_note = f"{counts['ids_checked']} ids" if pattern is not None else "ids not checked"
    print(
        f"CHECKED {counts['files']} files read, {counts['skipped']} skipped, "
        f"{counts['refs_checked']} path references, {ids_note}"
    )
    print(
        f"RESULT: REFS DONE, {counts['missing']} missing, {counts['ambiguous']} ambiguous, {counts['ids']} missing ids"
    )
    return 1 if strict and (counts["missing"] or counts["ids"]) else 0


# ------------------------------------------------------------------------------------- plants (seed, score)


def code_shape(text: str) -> str:
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            value = first.value if isinstance(first, ast.Expr) else None
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                value.value = ""
    return ast.dump(tree)


def read_plants(root: Path, plants_arg: str) -> list[dict[str, str]] | str:
    path = Path(plants_arg) if Path(plants_arg).is_absolute() else root / plants_arg
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return f"cannot read the plants file ({error})"
    usable = isinstance(rows, list) and rows
    if not usable or not all(
        isinstance(row, dict) and all(isinstance(row.get(key), str) and row[key] for key in PLANT_FIELDS)
        for row in rows
    ):
        return "the plants file must be a non-empty list of objects with string id, file, old and new"
    if len({row["id"] for row in rows}) != len(rows):
        return "plant ids must be unique"
    return rows


def locate(scope: Path, rows: list[dict[str, str]]) -> tuple[list[Plant], dict[str, tuple[str, str]], list[str]]:
    """Find every plant in the original text. Returns plants, decoded files and problems."""
    plants: list[Plant] = []
    decoded: dict[str, tuple[str, str]] = {}
    problems: list[str] = []
    last_changed: dict[str, int] = {}
    for row in rows:
        pid, name = row["id"], row["file"].replace("\\", "/")
        path = (scope / name).resolve()
        if not name.endswith(".py") or scope not in path.parents or not path.is_file():
            problems.append(f"{pid}: not a .py file in scope: {name}")
            continue
        name = path.relative_to(scope).as_posix()
        if SKIP_DIRS & set(path.relative_to(scope).parts) or ".claude" in {x.casefold() for x in path.relative_to(scope).parts}:
            problems.append(f"{pid}: {name} is in a folder the copy skips")
            continue
        if name not in decoded:
            try:
                decoded[name] = decode(path.read_bytes())
            except TOKEN_ERRORS as error:
                problems.append(f"{pid}: {name} cannot be decoded ({error})")
                continue
        text = decoded[name][0]
        old, new = row["old"], row["new"]
        if "\r\n" in text:
            old, new = (re.sub(r"\r?\n", "\r\n", part) for part in (old, new))
        if text.count(old) != 1:
            problems.append(f"{pid}: old text occurs {text.count(old)} times in {name}, expected 1")
            continue
        if old.count("\n") != new.count("\n") or old == new:
            problems.append(f"{pid}: new text must differ and keep the number of lines")
            continue
        start = text.index(old)
        first = text[:start].count("\n") + 1
        changed = [i for i, (a, b) in enumerate(zip(old.split("\n"), new.split("\n"), strict=True)) if a != b]
        last = first + old.rstrip("\r\n").count("\n")
        plants.append(Plant(pid, name, old, new, start, first + changed[0], last))
        last_changed[pid] = first + changed[-1]
    by_file: dict[str, list[Plant]] = {}
    for plant in plants:
        by_file.setdefault(plant.file, []).append(plant)
    for name, group in by_file.items():
        group.sort(key=lambda plant: plant.start)
        for earlier, later in itertools.pairwise(group):
            first_line = decoded[name][0][: later.start].count("\n") + 1
            if first_line <= earlier.last:
                problems.append(f"{name}: plants {earlier.id} and {later.id} touch the same line {first_line}")
            elif later.line - last_changed[earlier.id] <= 2 * CITE_SLACK:
                problems.append(
                    f"{name}: plants {earlier.id} and {later.id} are {later.line - last_changed[earlier.id]} lines "
                    f"apart, fewer than {2 * CITE_SLACK + 1}, so one citation could stand for either"
                )
    return plants, decoded, problems


def seeded_text(text: str, plants: list[Plant]) -> str:
    for plant in sorted(plants, key=lambda plant: -plant.start):
        text = text[: plant.start] + plant.new + text[plant.start + len(plant.old) :]
    return text


def planted(scope: Path, rows: list[dict[str, str]]) -> tuple[list[Plant], dict[str, bytes], list[str]]:
    """Returns the plants, the changed files' new bytes and the problems, one of which is a plant that changes code."""
    plants, decoded, problems = locate(scope, rows)
    outputs: dict[str, bytes] = {}
    for name, (text, encoding) in decoded.items():
        seeded = seeded_text(text, [plant for plant in plants if plant.file == name])
        try:
            if code_shape(seeded) != code_shape(text):
                problems.append(f"{name}: a plant changed code, only docstrings and comments may change")
        except (SyntaxError, ValueError) as error:
            problems.append(f"{name}: cannot be parsed ({error})")
        outputs[name] = seeded.encode(encoding)
    return plants, outputs, problems


def seed(root: Path, scope_arg: str, plants_arg: str, dest_arg: str) -> int:
    scope = resolve_scope(root, scope_arg)
    if scope is None:
        return stop(f"scope is not a folder strictly inside the repository: {scope_arg}")
    dest = (root / dest_arg).resolve()
    if root not in dest.parents or dest.exists():
        return stop(f"--dest must be a new folder inside the repository: {dest_arg}")
    reader_out = (root / READER_OUT).resolve()
    parts = dest.relative_to(root).parts
    if parts[0] != SEED_DEST_ROOT or len(parts) < 2 or dest == reader_out or reader_out in dest.parents:
        return stop(f"--dest must be a folder under {SEED_DEST_ROOT} and outside {READER_OUT}: {dest_arg}")
    if dest == scope or scope in dest.parents or dest in scope.parents:
        return stop("--dest and the scope must not contain each other")
    rows = read_plants(root, plants_arg)
    if isinstance(rows, str):
        return stop(rows)
    plants, outputs, problems = planted(scope, rows)
    if problems:
        for problem in problems:
            print(f"PROBLEM {shown(problem)}")
        return stop(f"{len(problems)} problems, nothing written", 1)
    print_links(scope, root, "")
    claude = claude_folders(scope)
    for folder in claude:
        print(f"SKIP {shown(folder.relative_to(root).as_posix())}/: .claude folder, not copied")
    files = [path for path in scope_files(scope, "") if not any(folder in path.parents for folder in claude)]
    try:
        for path in files:
            name = path.relative_to(scope).as_posix()
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(outputs.get(name, path.read_bytes()))
    except OSError as error:
        return stop(
            f"the copy failed part-way ({error}); remove {dest.relative_to(root).as_posix()} if it exists before another run"
        )
    for plant in plants:
        print(f"PLANTED {shown(plant.id)} {shown(plant.file)}:{plant.line}")
    print(f"RESULT: SEEDED {len(plants)} plants, {len(files)} files copied under {dest.relative_to(root).as_posix()}")
    return 0


def plain_labels(report: str) -> str:
    """The report with bold claim and code labels turned into the plain ones that the parsers look for."""
    return re.sub(r"\*\*(claim|code)(:?)\*\*(:?)", r"\1:", report, flags=re.IGNORECASE)


def report_text(path: Path) -> str:
    raw = path.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(raw)
    except ValueError:
        return raw
    if isinstance(data, list):
        data = next((item for item in reversed(data) if isinstance(item, dict) and "result" in item), {})
    result = data.get("result") if isinstance(data, dict) else None
    return result if isinstance(result, str) else raw


def hypotheses(report: str) -> list[tuple[str, list[tuple[str, int, int]]]]:
    """Return (id, citations on the claim line) for each hypothesis heading in a reader report."""
    marks = list(HYPOTHESIS.finditer(report))
    found = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(report)
        block = report[mark.end() : end]
        claim = CLAIM_LINE.search(block)
        cites = [
            (m.group(1).replace("\\", "/"), int(m.group(2)), int(m.group(3) or m.group(2)))
            for m in CITATION.finditer(claim.group(1) if claim else "")
        ]
        found.append((mark.group(1), cites))
    return found


def path_fit(plant_file: str, name: str) -> tuple[int, bool]:
    """How fully a cited path names a plant's file: the trailing path parts they share, and whether those
    parts are the whole of the plant's path. (0, False) when neither path ends with the other."""
    parts = plant_file.split("/")
    cited = [part for part in name.split("/") if part not in ("", ".")]
    shared = min(len(parts), len(cited))
    if not shared or parts[-shared:] != cited[-shared:]:
        return 0, False
    return shared, shared == len(parts)


def cites_plant(plant: Plant, cites: list[tuple[str, int, int]]) -> bool:
    """True when a citation names the plant's file and a line within CITE_SLACK of its changed line.

    A citation spanning more than CITE_SPAN_CAP lines credits nothing: a wide range would cover several plants.
    """
    for name, low, high in cites:
        if high - low + 1 > CITE_SPAN_CAP:
            continue
        if path_fit(plant.file, name)[0] and low - CITE_SLACK <= plant.line <= high + CITE_SLACK:
            return True
    return False


def assign(plants: list[Plant], found: list[tuple[str, list[tuple[str, int, int]]]]) -> dict[str, list[str]]:
    """Give each hypothesis to the one plant its claim line cites most closely.

    Among the plants one citation reaches, the one sharing most trailing path parts with it comes first, then the
    nearest line, then the one whose whole path it names: with plants at line 12 of `a.py` and of `sub/a.py`,
    `sub/a.py:12` goes to the second and `a.py:12` to the first.
    Returns plant id to hypothesis ids in report order. Where two plants are equally close, the one listed
    first in the plants file takes the hypothesis. A hypothesis that cites no plant is in no list.
    """
    credited: dict[str, list[str]] = {}
    for hid, cites in found:
        best: tuple[int, int] | None = None
        for cite in cites:
            reached = []
            for index, plant in enumerate(plants):
                if cites_plant(plant, [cite]):
                    shared, whole = path_fit(plant.file, cite[0])
                    reached.append((-shared, max(cite[1] - plant.line, plant.line - cite[2], 0), not whole, index))
            if reached:
                _shared, gap, _whole, index = min(reached)
                if best is None or (gap, index) < best:
                    best = (gap, index)
        if best is not None:
            credited.setdefault(plants[best[1]].id, []).append(hid)
    return credited


def plain(text: str) -> str:
    """Text without quote marks, backslashes, hash signs and line breaks, so a quote can be found across comment lines."""
    return re.sub(r"\s+", " ", re.sub(r"[`'\"\\#]", "", text)).strip()


def quotes_plant(claim: str, plant: Plant) -> bool:
    """True when the claim line repeats at least MIN_QUOTE characters of the planted line, changed words included."""
    for old, new in zip(plant.old.split("\n"), plant.new.split("\n"), strict=True):
        if old == new:
            continue
        was, now = plain(old), plain(new)
        edits = [op for op in difflib.SequenceMatcher(None, was, now, autojunk=False).get_opcodes() if op[0] != "equal"]
        low, high = (edits[0][3], max(edits[-1][4], edits[0][3] + 1)) if edits else (0, len(now))
        need = min(MIN_QUOTE, len(now))
        blocks = difflib.SequenceMatcher(None, plain(claim), now, autojunk=False).get_matching_blocks()
        return any(b.size >= max(need, 1) and b.b < high and b.b + b.size > low for b in blocks)
    return False


def claim_lines(report: str) -> dict[str, str]:
    marks = list(HYPOTHESIS.finditer(report))
    ends = [mark.start() for mark in marks[1:]] + [len(report)]
    found = {}
    for mark, end in zip(marks, ends, strict=True):
        claim = CLAIM_LINE.search(report[mark.end() : end])
        found[mark.group(1)] = claim.group(1) if claim else ""
    return found


def score_lines(plants: list[Plant], report: str, pass_mark: int | None, least_cap: int = 0) -> tuple[int, int]:
    """Print the FOUND, NOT CITED, OTHER, CREDITED and RESULT lines. Returns the exit code and the credited count."""
    found = hypotheses(report)
    claims = claim_lines(report)
    listed = assign(plants, found)
    matched = {hid for hits in listed.values() for hid in hits}
    cited = len(listed)
    for plant in plants:
        hits = listed.get(plant.id, [])
        by = f" by {', '.join(hits)}" if hits else ""
        print(f"{'FOUND' if hits else 'NOT CITED'} {shown(plant.id)} {shown(plant.file)}:{plant.line}{shown(by)}")
    others = [(hid, cites) for hid, cites in found if hid not in matched]
    for hid, cites in others:
        where = ", ".join(f"{name}:{low}" for name, low, _high in cites) or "no file:line on its claim line"
        print(f"OTHER {shown(str(hid))} {shown(str(where))}")
    unquoted = [p.id for p in plants if p.id in listed and not any(quotes_plant(claims[h], p) for h in listed[p.id])]
    note = f"; found by position only: {shown(', '.join(unquoted))}" if unquoted else ""
    print(f"CREDITED {cited - len(unquoted)} of {len(plants)} plants are also quoted{note}")
    mark = pass_mark if pass_mark is not None else math.ceil(0.8 * len(plants))
    cap = max(len(plants) + EXTRA_HYPOTHESES, least_cap)
    over = f", {len(found)} hypotheses is over the cap of {cap}" if len(found) > cap else ""
    verdict = "PASS" if cited >= mark and not over else "FAIL"
    summary = f"{cited} of {len(plants)} plants cited, {len(others)} other hypotheses"
    print(f"RESULT: SCORE {summary}, pass mark {mark}: {verdict}{over}")
    return (0 if verdict == "PASS" else 1), cited - len(unquoted)


def score(root: Path, scope_arg: str, plants_arg: str, report_arg: str, pass_mark: int | None) -> int:
    scope = resolve_scope(root, scope_arg)
    if scope is None:
        return stop(f"scope is not a folder strictly inside the repository: {scope_arg}")
    rows = read_plants(root, plants_arg)
    if isinstance(rows, str):
        return stop(rows)
    plants, _decoded, problems = locate(scope, rows)
    if problems:
        for problem in problems:
            print(f"PROBLEM {shown(problem)}")
        return stop(f"{len(problems)} problems, the plants do not match the scope", 1)
    report_path = Path(report_arg) if Path(report_arg).is_absolute() else root / report_arg
    try:
        report = plain_labels(report_text(report_path))
        found = hypotheses(report)
    except (OSError, UnicodeDecodeError) as error:
        return stop(f"cannot read the report ({error})")
    if not found:
        return stop("the report holds no hypothesis heading of the form '### H1 ...'", 1)
    ids = [hid for hid, _cites in found]
    if len(set(ids)) != len(ids):
        return stop("the report repeats a hypothesis id; each heading needs its own H number", 1)
    if pass_mark is not None and pass_mark < 1:
        return stop("--pass-mark must be at least 1")
    return score_lines(plants, report, pass_mark)[0]


# ------------------------------------------------------------------------------------------------ read


def launch(work: Path, model: str) -> tuple[str, str]:
    """Run one reader in the work folder with read tools only. Returns its output and a problem, or ''."""
    # Windows looks in the current folder first, and that can be the repository being checked. Search PATH only.
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    folders = [folder for folder in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(folder)]
    program = shutil.which("claude", path=os.pathsep.join(folders))
    if program is None:
        return "", "Claude Code (the claude command) is not on PATH"
    command = [program, "-p", READER_PROMPT, "--model", model, "--max-turns", str(MAX_TURNS), "--restricted"]
    command += ["--tools", ",".join(READER_TOOLS), "--disable-slash-commands", "--strict-mcp-config"]
    command += ["--disallowedTools", "mcp__*", "--output-format", "json", "--verbose"]
    try:
        done = subprocess.run(command, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return "", f"the reader ran longer than {TIMEOUT_SECONDS // 60} minutes and was stopped"
    output = done.stdout.decode("utf-8", errors="replace")
    errors = done.stderr.decode("utf-8", errors="replace").strip()
    return output, "" if done.returncode == 0 else f"claude ended with code {done.returncode} {errors[-300:]}".rstrip()


def rules_above(work: Path) -> list[Path]:
    """Claude Code rules in the folders above the reader's, which may steer it. The user's own ~/.claude is left out."""
    found = [folder / name for folder in work.resolve().parents for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude")]
    return [path for path in found if path.exists() and path != Path.home() / ".claude"]


def run_facts(output: str, work: Path) -> dict:
    """What the saved run says about itself: report, cost, models, version, files opened and anything unexpected."""
    facts: dict = {"report": "", "cost": None, "models": [], "version": "unknown", "opened": set(), "warn": [], "error": ""}
    facts |= {"seen": {}, "lines": {}}
    try:
        data = json.loads(output)
    except ValueError:
        return facts | {"error": "the output is not JSON"}
    events = [x for x in (data if isinstance(data, list) else [data]) if isinstance(x, dict)]
    final = next((x for x in reversed(events) if "result" in x), {})
    facts["report"] = final["result"] if isinstance(final.get("result"), str) else ""
    facts["cost"], facts["models"] = final.get("total_cost_usd"), sorted(final.get("modelUsage") or {})
    if final.get("is_error") or not facts["report"]:
        facts["error"] = f"the reader did not finish ({final.get('subtype') or 'no result'})"
    start = next((x for x in events if x.get("type") == "system" and x.get("subtype") == "init"), {})
    facts["version"] = start.get("claude_code_version") or "unknown"
    extra = [t for t in start.get("tools") or [] if t not in (*READER_TOOLS, "EndConversation")]
    extra += [name for name in ("skills", "slash_commands", "mcp_servers") if start.get(name)]
    if extra:
        facts["warn"].append(f"the reader also had {', '.join(map(str, extra))}")
    calls: dict = {}
    failed = set()
    for event in events:
        detail = event.get("tool_use_result")
        part_read = detail.get("file") if isinstance(detail, dict) else None
        if isinstance(part_read, dict) and all(isinstance(part_read.get(k), int) for k in ("startLine", "numLines", "totalLines")):
            path = (work / str(part_read.get("filePath", ""))).resolve()
            if work in path.parents:
                name, first = path.relative_to(work).as_posix(), part_read["startLine"]
                facts["seen"].setdefault(name, set()).update(range(first, first + part_read["numLines"]))
                facts["lines"][name] = part_read["totalLines"]
        message = event.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for part in content if isinstance(content, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Read":
                calls[part.get("id")] = str((part.get("input") or {}).get("file_path", ""))
            elif isinstance(part, dict) and part.get("type") == "tool_result" and part.get("is_error"):
                failed.add(part.get("tool_use_id"))
    for call, name in calls.items():
        path = (work / name).resolve()
        if call not in failed and work in path.parents:
            facts["opened"].add(path.relative_to(work).as_posix())
    return facts


def section(report: str, title: str) -> list[str]:
    """The non-empty lines under one '## TITLE' heading, up to the next heading of that level."""
    found = re.search(rf"^##[ \t]*{re.escape(title)}\b[^\n]*\n(.*?)(?=^##[ \t]|\Z)", report, re.M | re.S | re.I)
    lines = [line.strip() for line in found.group(1).splitlines()] if found else []
    return [line for line in lines if line and not re.fullmatch(r"[\s*-]*(none|nothing)( found)?\.?", line, re.I)]


def quote_found(line: str, texts: dict[str, str], names: list[str]) -> bool:
    """True when the longest quoted piece of the line, or most of it, stands in a file that the line cites."""
    parts = [a or b for a, b in re.findall(r'"([^"]+)"|`([^`]+)`', line)]
    parts = [part for part in parts if not re.fullmatch(r"[\w./\\-]+\.py(?::[\d,\s-]+)?", part.strip())]
    parts = parts or [CITATION.sub(" ", line)]
    quote = max((plain(x) for part in parts for x in re.split(r"\.\.\.|\u2026", part)), key=len, default="")
    for text in (text for name, text in texts.items() if any(path_fit(name, cited)[0] for cited in names)):
        if quote and quote in text:
            return True
        if len(quote) >= 8:
            match = difflib.SequenceMatcher(None, quote, text, autojunk=False).find_longest_match()
            if match.size >= 0.6 * len(quote):
                return True
    return False


def findings(report: str, texts: dict[str, str]) -> list[dict]:
    """Every finding in the report with the quotes that are not in the file they cite."""
    marks = list(HYPOTHESIS.finditer(report))
    rows = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(report)
        block = re.split(r"^##[ \t]", report[mark.end() : end], maxsplit=1, flags=re.MULTILINE)[0]
        row = {"id": mark.group(1), "title": block.split("\n", 1)[0].strip(" .:*"), "absent": []}
        names: list[str] = []
        for key, pattern in (("claim", CLAIM_LINE), ("code", CODE_LINE)):
            hit = pattern.search(block)
            row[key] = hit.group(1).strip() if hit else ""
            names = [m.group(1).replace("\\", "/") for m in CITATION.finditer(row[key])] or names
            if not quote_found(row[key], texts, names):
                row["absent"].append(key)
        rows.append(row)
    return rows


def says_cut(line: str) -> bool:
    """True when a line of the report says that text was shortened or read in part, and not that nothing was."""
    if not re.search(r"\b(?:except|apart|besides|only|some|but|and)\b", line, re.IGNORECASE):
        line = NOTHING_CUT.sub("", line)
    return bool(CUT_TEXT.search(line))


def show_report(facts: dict, texts: dict[str, str], hidden_ids: set[str]) -> tuple[list[dict], list[str]]:
    """Print the findings and everything the reader set aside. Returns the findings shown and what is incomplete."""
    report = plain_labels(facts["report"])
    rows = findings(report, texts)
    gaps = [facts["error"]] if facts["error"] else []
    if not re.search(r"^##[ \t]*HYPOTHESES", report, re.MULTILINE | re.IGNORECASE):
        gaps.append("the report has no findings section")
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        gaps.append("the report uses a finding number twice")
    if len(rows) > MAX_FINDINGS:
        gaps.append(f"the report lists {len(rows)} findings, over the limit of {MAX_FINDINGS}")
    for row in rows:
        if row["id"] in hidden_ids:
            continue
        label = "UNQUOTED" if row["absent"] else "FINDING"
        print(f"{label} {row['id']} {shown(row['title'])}")
        print(f"  claim: {shown(row['claim'])}")
        print(f"  code:  {shown(row['code'])}")
        if row["absent"]:
            print(f"  the {' and the '.join(row['absent'])} quote is not in the cited file, so check it first")
    for title, label in (
        ("CONSIDERED AND DROPPED", "DROPPED"),
        ("OUTSIDE", "OUTSIDE"),
        ("NOTES", "NOTE"),
        ("FINDINGS", "NOTE"),
        ("BRIEF DEFECTS", "NOTE"),
    ):
        for line in section(report, title):
            print(f"{label} {shown(line.lstrip('*- '))}")
    silent = section(report, "LEAVES OUT")
    if silent:
        print(f"HIDDEN {len(silent)} lines on comments that are true but leave something out; they are in report.md")
    for name in sorted(name for name, text in texts.items() if text and name not in facts["opened"]):
        print(f"UNREAD {shown(name)}")
        gaps.append(f"{shown(name)} was not opened")
    for name in sorted(name for name, text in texts.items() if text and name in facts["opened"] and name in facts["lines"]):
        total = facts["lines"][name]
        got = len(facts["seen"][name] & set(range(1, total + 1)))
        if got < total:
            gaps.append(f"only {got} of the {total} lines of {shown(name)} were opened")
    cut = [x for x in section(report, "FILES READ") + section(report, "COVERAGE") if says_cut(x)]
    if cut:
        facts["warn"].append(f"the reader may not have seen all the text; it says: {cut[0].lstrip('*- ')}")
    for text in facts["warn"]:
        print(f"WARN {shown(text)}")
    return [row for row in rows if row["id"] not in hidden_ids], gaps


def read(
    root: Path, scope: Path, package: str, rows: list[dict[str, str]] | None, out_arg: str, model: str, demo: bool = False
) -> int:
    if not re.fullmatch(r"[A-Za-z0-9._\[\]-]+", model):
        return stop(f"not a model name: {model}")
    brief_path = Path(__file__).resolve().with_name("reader-brief.md")
    brief = brief_path.read_text(encoding="utf-8").replace("{PACKAGE}", shown(package))
    files = scope_files(scope)
    if not files:
        return stop("the scope holds no Python file")
    plants, outputs, problems = planted(scope, rows) if rows else ([], {}, [])
    if problems:
        for problem in problems:
            print(f"PROBLEM {shown(problem)}")
        return stop(f"{len(problems)} problems, the reader was not started", 1)
    out = (root / out_arg).resolve()
    if out == scope or (scope in out.parents and ".scratch" not in out.relative_to(scope).parts):
        return stop("--out must be outside the package that is read")
    out.mkdir(parents=True, exist_ok=True)
    if out_arg == READER_OUT and not (out / ".gitignore").exists():
        (out / ".gitignore").write_text("*\n", encoding="utf-8")
    lock = out / "reader.lock"
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        return stop(f"another reader is running; if none is, delete {lock}")
    try:
        run = out / f"{re.sub(r'[^A-Za-z0-9.-]', '-', package) or 'package'}-{datetime.now():%Y%m%d-%H%M%S}"
        work = run / "w"
        work.mkdir(parents=True)
        texts = {}
        for path in files:
            name = path.relative_to(scope).as_posix()
            data = outputs.get(name, path.read_bytes())
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            (work / name).write_bytes(data)
            try:
                texts[name] = plain(decode(data)[0])
            except TOKEN_ERRORS:
                texts[name] = plain(data.decode("utf-8", errors="replace"))
        (work / "brief.md").write_text(brief, encoding="utf-8", newline="\n")
        print(f"READING {len(files)} Python files of {shown(package)} with {model}; their text goes to the model provider")
        if (os.environ.get("ANTHROPIC_BASE_URL") or "https://api.anthropic.com").rstrip("/") != "https://api.anthropic.com":
            print("WARN ANTHROPIC_BASE_URL is set, so the text also passes another server, which may shorten what the reader sees")
        steering = rules_above(work)
        if steering:
            print(f"WARN rules above the reader's folder may steer it: {shown(', '.join(map(str, steering)))}")
        sys.stdout.flush()
        output, problem = launch(work, model)
        (run / "run.json").write_text(output, encoding="utf-8", newline="\n")
        if problem and not output.strip():
            return stop(problem)
        facts = run_facts(output, work.resolve())
        (run / "report.md").write_text(facts["report"], encoding="utf-8", newline="\n")
    finally:
        lock.unlink(missing_ok=True)
    if problem and not facts["error"]:
        facts["error"] = problem
    report = plain_labels(facts["report"])
    on_plants = {hid for hits in assign(plants, hypotheses(report)).values() for hid in hits} if plants else set()
    shown_rows, gaps = show_report(facts, texts, on_plants)
    credited, passed = 0, True
    if plants:
        for plant in plants:
            print(f"PLANTED {shown(plant.id)} {shown(plant.file)}:{plant.line}")
        code, credited = score_lines(plants, report, None, MAX_FINDINGS)
        passed = code == 0 and not gaps and credited >= math.ceil(0.8 * len(plants))
    last_pass = out / "demo-passed.json"
    models = ", ".join(facts["models"]) or model
    if demo and passed:
        record = {"date": f"{datetime.now():%Y-%m-%d}", "models": models, "credited": f"{credited} of {len(plants)}"}
        last_pass.write_text(json.dumps(record), encoding="utf-8")
    if plants:
        print(f"ATTENTION CHECK {'passed' if passed else 'not passed'}: {credited} of {len(plants)} planted comments")
    else:
        try:
            old = json.loads(last_pass.read_text(encoding="utf-8"))
            note = f"the demo last passed on {old['date']} with {old['models']} ({old['credited']})"
        except (OSError, ValueError, KeyError, TypeError):
            note = "run demo once to see whether this reader notices false comments"
        print(f"ATTENTION CHECK not run on this package; {shown(note)}")
    cost = facts["cost"]
    price = f"{cost:.4f} USD reported" if isinstance(cost, (int, float)) else "cost not reported"
    digest = hashlib.md5(brief_path.read_bytes()).hexdigest()[:8]
    print(f"RUN {models}, claude {shown(str(facts['version']))}, brief {digest}, {price}")
    print(f"SAVED {run}")
    for gap in gaps:
        print(f"INCOMPLETE {shown(gap)}")
    unquoted = sum(bool(row["absent"]) for row in shown_rows)
    state = "PARTIAL" if gaps else "COMPLETE"
    print(f"RESULT: READ {state}, {len(shown_rows)} findings to check, {unquoted} of them with a quote not found")
    return 1 if gaps or not passed else 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", required=True, help="repository root")
    sub = parser.add_subparsers(dest="command", required=True)
    rf = sub.add_parser("refs")
    rf.add_argument("scope")
    rf.add_argument("--decisions")
    rf.add_argument("--id-pattern")
    rf.add_argument("--base", nargs="+", action="extend", default=[])
    rf.add_argument("--strict", action="store_true", help="exit 1 when a reference or an id is missing")
    rd = sub.add_parser("read")
    rd.add_argument("scope")
    rd.add_argument("--package", help="name shown to the reader, by default the folder's name")
    rd.add_argument("--plants", help="your own false comments; the reader is scored on them")
    dm = sub.add_parser("demo")
    for reader in (rd, dm):
        reader.add_argument("--model", default="haiku")
        reader.add_argument("--out", default=READER_OUT)
    sd = sub.add_parser("seed")
    sd.add_argument("scope")
    sd.add_argument("plants_json")
    sd.add_argument("--dest", required=True)
    sc = sub.add_parser("score")
    sc.add_argument("scope")
    sc.add_argument("plants_json")
    sc.add_argument("report")
    sc.add_argument("--pass-mark", type=int)
    args = parser.parse_args()
    print(f"BLOCK claims_check {VERSION} {args.command} {datetime.now():%Y%m%d-%H%M%S}")
    root = Path(args.root).resolve()
    if not root.is_dir():
        return stop(f"--root is not a folder: {args.root}")
    try:
        if args.command == "refs":
            return refs(root, args.scope, args.decisions, args.id_pattern, args.base, args.strict)
        if args.command == "demo":
            rows = read_plants(root, str(SKILL / "demo" / "plants.json"))
            if isinstance(rows, str):
                return stop(rows)
            return read(root, SKILL / "demo" / "parcel", "parcel", rows, args.out, args.model, demo=True)
        if args.command == "read":
            scope = resolve_scope(root, args.scope, whole=True)
            if scope is None:
                return stop(f"scope is not a folder inside the repository: {args.scope}")
            rows = read_plants(root, args.plants) if args.plants else None
            if isinstance(rows, str):
                return stop(rows)
            print_links(scope, root)
            return read(root, scope, args.package or scope.name, rows, args.out, args.model)
        if args.command == "seed":
            return seed(root, args.scope, args.plants_json, args.dest)
        return score(root, args.scope, args.plants_json, args.report, args.pass_mark)
    except (OSError, RuntimeError) as error:
        return stop(f"a file could not be read or written ({error})")


if __name__ == "__main__":
    sys.exit(main())
