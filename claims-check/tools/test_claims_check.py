"""Executable specification for claims_check.py 2.0 (refs, read, demo, seed, score)."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("claims_check.py")

A = '''"""Module doc citing src/pkg/b.py and src/pkg/gone.py and other/place.py."""
import os  # noqa: F401
# ---------- banner ----------
X = 1  # set x to one
# reason: vendor returns duplicates (docs/DECISIONS.md, D2)
# second line of the reason
Y = 2  # type: ignore[assignment]  # noqa: E501

# standalone note citing docs/DECISIONS.md, D9
def f():
    """Docstring, see simulator/runner.py for the twin."""
    return X  # noqa: E501 - long on purpose
'''
TRAILING = "# set x to one"
ID_PATTERN = r"DECISIONS\.md, (D\d+)"
GOOD = {
    "id": "P1",
    "file": "a.py",
    "old": "see simulator/runner.py for the twin",
    "new": "see nothing at all for the twin",
}
SECOND = {"id": "P2", "file": "a.py", "old": TRAILING, "new": "# set x to two"}


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "a.py").write_bytes(A.encode("utf-8"))
    (tmp_path / "src" / "pkg" / "b.py").write_bytes(b"Z = 3\n")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "DECISIONS.md").write_text("## D2 twins\ntext\n## D14 other\n", encoding="utf-8")
    return tmp_path


def run(repo: Path, *args: str, root: str | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCRIPT), "--root", root or str(repo), *args]
    return subprocess.run(cmd, cwd=repo.parent, capture_output=True, text=True)


def write(repo: Path, name: str, value) -> str:
    path = repo / name
    path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
    return str(path)


def last(r: subprocess.CompletedProcess) -> str:
    return r.stdout.splitlines()[-1]


def tree(repo: Path) -> list[str]:
    return sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*"))


# --------------------------------------------------------------------------------------------- start


def test_root_is_required_and_must_exist(repo):
    r = subprocess.run([sys.executable, str(SCRIPT), "refs", "src/pkg"], cwd=repo, capture_output=True, text=True)
    assert r.returncode == 2 and "--root" in r.stderr
    r = run(repo, "refs", "src/pkg", root=str(repo / "nope"))
    assert r.returncode == 2 and last(r).startswith("RESULT: STOP")


def test_first_line_names_the_block_and_version(repo):
    assert run(repo, "refs", "src/pkg").stdout.splitlines()[0].startswith("BLOCK claims_check 2.0 refs ")


@pytest.mark.parametrize("scope", ["nope", "..", "src/pkg/a.py"])
def test_bad_scope_stops(repo, scope):
    r = run(repo, "refs", scope)
    assert r.returncode == 2 and last(r).startswith("RESULT: STOP")


# ---------------------------------------------------------------------------------------------- refs


def test_refs_reports_missing_ambiguous_and_ids(repo):
    r = run(repo, "refs", "src/pkg", "--decisions", "docs/DECISIONS.md", "--id-pattern", ID_PATTERN)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = r.stdout.splitlines()
    missing = [x for x in lines if x.startswith("MISSING ")]
    ambiguous = [x for x in lines if x.startswith("AMBIGUOUS ")]
    missing_ids = [x for x in lines if x.startswith("MISSING-ID ")]
    assert len(missing) == 1 and "src/pkg/gone.py" in missing[0] and "a.py:1" in missing[0]
    assert len(ambiguous) == 2
    assert any("other/place.py" in x for x in ambiguous)
    assert any("simulator/runner.py" in x and "a.py:11" in x for x in ambiguous)
    assert len(missing_ids) == 1 and "D9" in missing_ids[0] and "a.py:9" in missing_ids[0]
    assert not any("src/pkg/b.py" in x or "docs/DECISIONS.md" in x for x in missing + ambiguous)
    assert lines[-2] == "CHECKED 2 files read, 0 skipped, 6 path references, 2 ids"
    assert lines[-1] == "RESULT: REFS DONE, 1 missing, 2 ambiguous, 1 missing ids"


def test_refs_writes_nothing(repo):
    before = tree(repo)
    run(repo, "refs", "src/pkg")
    assert tree(repo) == before


def test_refs_counts_without_ids_with_nothing_to_check_and_with_a_skipped_file(repo):
    assert run(repo, "refs", "src/pkg").stdout.splitlines()[-2] == (
        "CHECKED 2 files read, 0 skipped, 6 path references, ids not checked"
    )
    (repo / "src" / "empty").mkdir()
    (repo / "src" / "empty" / "c.py").write_bytes(b"Z = 3\n")
    r = run(repo, "refs", "src/empty", "--decisions", "docs/DECISIONS.md", "--id-pattern", ID_PATTERN)
    assert r.stdout.splitlines()[-2:] == [
        "CHECKED 1 files read, 0 skipped, 0 path references, 0 ids",
        "RESULT: REFS DONE, 0 missing, 0 ambiguous, 0 missing ids",
    ]
    (repo / "src" / "pkg" / "bad.py").write_bytes(b"x = (\n")
    assert run(repo, "refs", "src/pkg").stdout.splitlines()[-2] == (
        "CHECKED 2 files read, 1 skipped, 6 path references, ids not checked"
    )


def test_refs_base_prefix_backslash_paths_and_urls(repo):
    (repo / "src" / "pkg" / "w.py").write_bytes(
        b"# see src\\pkg\\b.py and src\\pkg\\lost.py and utils/b.py\n# https://example.com/a/b.py is a link\nQ = 1\n"
    )
    (repo / "src" / "utils").mkdir()
    (repo / "src" / "utils" / "b.py").write_bytes(b"")
    r = run(repo, "refs", "src/pkg", "--base", "src")
    flagged = [x for x in r.stdout.splitlines() if "w.py" in x]
    assert flagged == ["MISSING src/pkg/w.py:1 src/pkg/lost.py"], r.stdout
    assert "decisions" in last(run(repo, "refs", "src/pkg", "--decisions", "docs/DECISIONS.md"))


def test_refs_extension_ends_at_a_boundary(repo):
    (repo / "data").mkdir()
    (repo / "data" / "log.jsonl").write_bytes(b"")
    (repo / "src" / "pkg" / "e.py").write_bytes(
        b"# writes data/log.jsonl and data/gone.jsonl,"
        b" see src/pkg/zz.pyc, src/pkg/zz.py-old and src/pkg/zz.py.bak\nQ = 1\n"
    )
    r = run(repo, "refs", "src/pkg")
    flagged = [x for x in r.stdout.splitlines() if " src/pkg/e.py:" in x]
    assert flagged == ["MISSING src/pkg/e.py:1 data/gone.jsonl"], r.stdout


# ---------------------------------------------------------------------------------------------- seed


def test_seed_writes_copy_with_plants_and_leaves_source(repo):
    (repo / "src" / "pkg" / "data").mkdir()
    (repo / "src" / "pkg" / "data" / "defaults.yaml").write_bytes(b"k: 1\n")
    before = md5(repo / "src" / "pkg" / "a.py")
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [GOOD, SECOND]), "--dest", ".scratch/seeded/pkg")
    assert r.returncode == 0, r.stdout + r.stderr
    lines = r.stdout.splitlines()
    assert "PLANTED P1 a.py:11" in lines and "PLANTED P2 a.py:4" in lines
    assert lines[-1] == "RESULT: SEEDED 2 plants, 3 files copied under .scratch/seeded/pkg"
    assert md5(repo / "src" / "pkg" / "a.py") == before
    out = repo / ".scratch" / "seeded" / "pkg"
    text = (out / "a.py").read_text(encoding="utf-8")
    assert "see nothing at all" in text and "# set x to two" in text
    assert md5(out / "b.py") == md5(repo / "src" / "pkg" / "b.py")
    assert (out / "data" / "defaults.yaml").read_bytes() == b"k: 1\n"


@pytest.mark.parametrize(
    "rows",
    [
        [],
        {"id": "P1"},
        [GOOD, dict(GOOD)],
        [GOOD, {**SECOND, "id": "P1"}],
        [{"id": 7, "file": "a.py", "old": 3, "new": 4}],
        [GOOD, {"id": "X", "file": "a.py", "old": "X = 1", "new": "X = 2"}],
        [GOOD, {"id": "X", "file": "a.py", "old": "noqa", "new": "nope"}],
        [GOOD, {"id": "X", "file": "a.py", "old": "not in the file", "new": "y"}],
        [GOOD, {"id": "X", "file": "zz.py", "old": "X", "new": "y"}],
        [GOOD, {"id": "X", "file": "../../docs/DECISIONS.md", "old": "twins", "new": "twine"}],
        [GOOD, {"id": "X", "file": "a.py", "old": TRAILING, "new": TRAILING + "\n# extra line"}],
        [GOOD, {"id": "X", "file": "a.py", "old": "Docstring, see", "new": "Docstring; see"}],
        [GOOD, {"id": "X", "file": "a.py", "old": TRAILING, "new": TRAILING}],
    ],
)
def test_seed_rejects_bad_plants_and_writes_nothing(repo, rows):
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", rows), "--dest", ".scratch/seeded/pkg")
    assert r.returncode in (1, 2), r.stdout
    assert last(r).startswith("RESULT: STOP")
    assert not (repo / ".scratch").exists()


def test_seed_refuses_bad_destinations(repo):
    (repo / ".scratch" / "taken").mkdir(parents=True)
    plants = write(repo, "plants.json", [GOOD])
    for bad in (
        ".scratch/taken",
        "src/pkg_copy",
        ".git/x",
        "copy",
        "notes/x",
        ".scratch/claims-check",
        ".scratch/claims-check/x",
        "../out",
    ):
        r = run(repo, "seed", "src/pkg", plants, "--dest", bad)
        assert r.returncode == 2 and last(r).startswith("RESULT: STOP"), bad
    assert tree(repo / ".scratch") == ["taken"]
    (repo / ".scratch" / "inner").mkdir()
    (repo / ".scratch" / "inner" / "a.py").write_bytes(A.encode("utf-8"))
    assert run(repo, "seed", ".scratch/inner", plants, "--dest", ".scratch/inner/copy").returncode == 2


def test_seed_applies_plants_at_their_original_positions(repo):
    (repo / "src" / "pkg" / "m.py").write_bytes(
        b'def a(xs):\n    """Returns the mean of xs."""\n    return 1\n\n\n'
        b'def b(xs):\n    """Returns the median of xs."""\n    return 2\n'
    )
    swap = [
        {"id": "P1", "file": "m.py", "old": "the mean of", "new": "the median of"},
        {"id": "P2", "file": "m.py", "old": "the median of", "new": "the mean of"},
    ]
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", swap), "--dest", ".scratch/seeded/pkg")
    assert r.returncode == 0, r.stdout + r.stderr
    out = (repo / ".scratch" / "seeded" / "pkg" / "m.py").read_text(encoding="utf-8").splitlines()
    assert out[1] == '    """Returns the median of xs."""' and out[6] == '    """Returns the mean of xs."""'
    assert "PLANTED P1 m.py:2" in r.stdout and "PLANTED P2 m.py:7" in r.stdout


def test_seed_reports_the_changed_line_and_accepts_plants_five_lines_apart(repo):
    (repo / "src" / "pkg" / "n.py").write_bytes(
        b"X = 1\n# doubles x\nA = 2\nB = 3\nC = 4\nD = 5\n# then adds one\nY = 2\n"
    )
    rows = [
        {"id": "P1", "file": "n.py", "old": "X = 1\n# doubles x\n", "new": "X = 1\n# halves x\n"},
        {"id": "P2", "file": "n.py", "old": "# then adds one", "new": "# then adds two"},
    ]
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", rows), "--dest", ".scratch/seeded/pkg")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PLANTED P1 n.py:2" in r.stdout and "PLANTED P2 n.py:7" in r.stdout
    assert (
        repo / ".scratch" / "seeded" / "pkg" / "n.py"
    ).read_bytes() == b"X = 1\n# halves x\nA = 2\nB = 3\nC = 4\nD = 5\n# then adds two\nY = 2\n"


def test_plants_closer_than_five_lines_are_refused_by_seed_and_score(repo):
    (repo / "src" / "pkg" / "n.py").write_bytes(b"X = 1\n# doubles x\nA = 2\nB = 3\nC = 4\n# then adds one\nY = 2\n")
    rows = [
        {"id": "P1", "file": "n.py", "old": "# doubles x", "new": "# halves x"},
        {"id": "P2", "file": "n.py", "old": "# then adds one", "new": "# then adds two"},
    ]
    plants = write(repo, "plants.json", rows)
    r = run(repo, "seed", "src/pkg", plants, "--dest", ".scratch/seeded/pkg")
    assert r.returncode == 1 and "plants P1 and P2 are 4 lines apart, fewer than 5" in r.stdout
    assert not (repo / ".scratch").exists()
    r = run(repo, "score", "src/pkg", plants, write(repo, "run.md", "### H1 x\nclaim: `n.py:2` halves\n"))
    assert r.returncode == 1 and "4 lines apart" in r.stdout and last(r).startswith("RESULT: STOP")


def test_seed_keeps_bom_latin1_and_crlf(repo):
    pkg = repo / "src" / "pkg"
    (pkg / "c.py").write_bytes(b"\xef\xbb\xbfQ = 1  # keep q\n")
    (pkg / "d.py").write_bytes("# -*- coding: latin-1 -*-\nR = 1  # caf\xe9 note\n".encode("latin-1"))
    (pkg / "e.py").write_bytes(b'def g():\r\n    """One.\r\n\r\n    Always one.\r\n    """\r\n    return 1\r\n')
    (pkg / "junk.py").write_bytes(b"\xff\xfe not python")
    rows = [
        GOOD,
        {"id": "P2", "file": "c.py", "old": "# keep q", "new": "# drop q"},
        {"id": "P3", "file": "d.py", "old": "note", "new": "nope"},
        {"id": "P4", "file": "e.py", "old": '"""One.\n\n    Always one.', "new": '"""One.\n\n    Always two.'},
    ]
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", rows), "--dest", ".scratch/seeded/pkg")
    assert r.returncode == 0, r.stdout + r.stderr
    out = repo / ".scratch" / "seeded" / "pkg"
    assert (out / "c.py").read_bytes() == b"\xef\xbb\xbfQ = 1  # drop q\n"
    assert (out / "d.py").read_bytes() == "# -*- coding: latin-1 -*-\nR = 1  # caf\xe9 nope\n".encode("latin-1")
    assert (
        out / "e.py"
    ).read_bytes() == b'def g():\r\n    """One.\r\n\r\n    Always two.\r\n    """\r\n    return 1\r\n'
    assert "PLANTED P4 e.py:4" in r.stdout
    assert (out / "junk.py").read_bytes() == b"\xff\xfe not python"


# --------------------------------------------------------------------------------------------- score

REPORT = """# REPORT claims-check (reader)

## HYPOTHESES

### H1 Docstring names a twin that is gone
- claim: `.scratch\\seeded\\pkg\\a.py:10-11` "see nothing at all for the twin"
- code: a.py:12 `return X`
- confidence: high

### H2 A real one
claim: `src/pkg/b.py:1` "something else"
code: b.py:1

### H3 No citation at all
- claim: the module says things
"""


def test_score_matches_citations_lists_others_and_applies_the_pass_mark(repo):
    plants = write(repo, "plants.json", [GOOD, SECOND])
    before = tree(repo)
    r = run(repo, "score", "src/pkg", plants, write(repo, "run.json", {"type": "result", "result": REPORT}))
    lines = r.stdout.splitlines()
    assert lines[1:7] == [
        "FOUND P1 a.py:11 by H1",
        "NOT CITED P2 a.py:4",
        "OTHER H2 src/pkg/b.py:1",
        "OTHER H3 no file:line on its claim line",
        "CREDITED 1 of 2 plants are also quoted",
        "RESULT: SCORE 1 of 2 plants cited, 2 other hypotheses, pass mark 2: FAIL",
    ]
    assert r.returncode == 1 and tree(repo)[: len(before)] != [] and set(before) <= set(tree(repo))
    r = run(repo, "score", "src/pkg", plants, write(repo, "run.md", REPORT), "--pass-mark", "1")
    assert r.returncode == 0 and last(r).endswith("pass mark 1: PASS")


def test_score_needs_the_exact_file_and_a_nearby_line(repo):
    plants = write(repo, "plants.json", [GOOD])
    far = REPORT.replace("a.py:10-11", "a.py:5-8")
    assert "NOT CITED P1" in run(repo, "score", "src/pkg", plants, write(repo, "far.md", far)).stdout
    near = REPORT.replace("a.py:10-11", "a.py:13")
    assert "FOUND P1" in run(repo, "score", "src/pkg", plants, write(repo, "near.md", near)).stdout
    other = REPORT.replace("pkg\\a.py:10-11", "pkg\\ba.py:10-11")
    assert other != REPORT
    assert "NOT CITED P1" in run(repo, "score", "src/pkg", plants, write(repo, "other.md", other)).stdout


def test_score_stops_on_an_empty_report_or_plants_that_do_not_match(repo):
    plants = write(repo, "plants.json", [GOOD])
    r = run(repo, "score", "src/pkg", plants, write(repo, "none.md", "# REPORT\n\nnothing found\n"))
    assert r.returncode == 1 and last(r).startswith("RESULT: STOP")
    stale = write(repo, "stale.json", [{**GOOD, "old": "text that left"}])
    r = run(repo, "score", "src/pkg", stale, write(repo, "run.md", REPORT))
    assert r.returncode == 1 and last(r).startswith("RESULT: STOP")
    assert run(repo, "score", "src/pkg", plants, "missing.md").returncode == 2


def test_seed_refuses_a_plant_file_outside_the_scope(repo):
    (repo / "src" / "util").mkdir()
    (repo / "src" / "util" / "u.py").write_bytes(b"# outside note\nU = 1\n")
    rows = [GOOD, {"id": "X", "file": "../util/u.py", "old": "# outside note", "new": "# inside note"}]
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", rows), "--dest", ".scratch/seeded/pkg")
    assert r.returncode == 1 and "not a .py file in scope" in r.stdout
    assert not (repo / ".scratch").exists()


def test_refs_id_pattern_with_an_empty_optional_group(repo):
    r = run(repo, "refs", "src/pkg", "--decisions", "docs/DECISIONS.md", "--id-pattern", r"DECISIONS\.md, D(\d\d)?\d")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Traceback" not in r.stderr and last(r).startswith("RESULT: REFS DONE")


def test_seed_refuses_the_scratch_root_itself(repo):
    plants = write(repo, "plants.json", [GOOD])
    r = run(repo, "seed", "src/pkg", plants, "--dest", ".scratch")
    assert r.returncode == 2 and last(r).startswith("RESULT: STOP")
    assert not (repo / ".scratch").exists()


def test_score_ignores_a_citation_wider_than_the_span_cap(repo):
    plants = write(repo, "plants.json", [GOOD])
    wide = write(repo, "wide.md", "### H1 everything\nclaim: `a.py:1-40` whole file\n")
    r = run(repo, "score", "src/pkg", plants, wide)
    assert "NOT CITED P1" in r.stdout and "OTHER H1" in r.stdout and r.returncode == 1
    eleven = write(repo, "eleven.md", "### H1 eleven lines\nclaim: `a.py:5-15` too wide by one\n")
    assert "NOT CITED P1" in run(repo, "score", "src/pkg", plants, eleven).stdout
    ten = write(repo, "ten.md", "### H1 ten lines\nclaim: `a.py:5-14` at the cap\n")
    assert "FOUND P1" in run(repo, "score", "src/pkg", plants, ten).stdout
    near = write(repo, "near.md", "### H1 the twin\nclaim: `a.py:9-12` see nothing\n")
    r = run(repo, "score", "src/pkg", plants, near)
    assert "FOUND P1" in r.stdout and r.returncode == 0


def test_an_unreadable_report_stops_without_a_traceback(repo):
    plants = write(repo, "plants.json", [GOOD])
    (repo / "adir").mkdir()
    r = run(repo, "score", "src/pkg", plants, "adir")
    assert r.returncode == 2 and last(r).startswith("RESULT: STOP") and "Traceback" not in r.stderr


@pytest.fixture
def module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("claims_check_under_test", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = loaded
    spec.loader.exec_module(loaded)
    yield loaded
    del sys.modules[spec.name]


def test_an_os_error_inside_a_command_ends_in_a_stop_line(repo, module, monkeypatch, capsys):
    def broken(*_args):
        raise PermissionError("denied")

    monkeypatch.setattr(module, "refs", broken)
    monkeypatch.setattr(sys, "argv", ["claims_check.py", "--root", str(repo), "refs", "src/pkg"])
    assert module.main() == 2
    assert capsys.readouterr().out.splitlines()[-1].startswith("RESULT: STOP, a file could not be read or written")


def test_a_failed_copy_names_the_partial_destination(repo, module, monkeypatch, capsys):
    plants = write(repo, "plants.json", [GOOD])

    def refuse(self, data):
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_bytes", refuse)
    monkeypatch.setattr(
        sys, "argv", ["claims_check.py", "--root", str(repo), "seed", "src/pkg", plants, "--dest", ".scratch/c/pkg"]
    )
    assert module.main() == 2
    assert "the copy failed part-way" in capsys.readouterr().out.splitlines()[-1]


def test_seed_accepts_another_spelling_of_a_file_and_prints_the_canonical_name(repo):
    plants = write(repo, "plants.json", [{**GOOD, "file": "./a.py"}])
    r = run(repo, "seed", "src/pkg", plants, "--dest", ".scratch/s1/pkg")
    assert r.returncode == 0 and "PLANTED P1 a.py:11" in r.stdout, r.stdout
    assert "see nothing at all" in (repo / ".scratch" / "s1" / "pkg" / "a.py").read_text(encoding="utf-8")


def test_seed_sees_two_spellings_of_one_file_as_one_file(repo):
    clash = {"id": "P2", "file": "./a.py", "old": "Docstring, see", "new": "Docstring; see"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [GOOD, clash]), "--dest", ".scratch/s2/pkg")
    assert r.returncode == 1 and "touch the same line" in r.stdout and not (repo / ".scratch").exists()


def test_seed_refuses_a_plant_in_a_folder_the_copy_skips(repo):
    (repo / "src" / "pkg" / "venv").mkdir()
    (repo / "src" / "pkg" / "venv" / "v.py").write_bytes(b"# old note\nV = 1\n")
    row = {"id": "P1", "file": "venv/v.py", "old": "# old note", "new": "# new note"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [row]), "--dest", ".scratch/s3/pkg")
    assert r.returncode == 1 and "skips" in r.stdout and not (repo / ".scratch").exists()


def test_seed_refuses_a_plant_in_a_file_that_is_not_python(repo):
    (repo / "src" / "pkg" / "notes.txt").write_bytes(b"# old note\n")
    row = {"id": "P1", "file": "notes.txt", "old": "# old note", "new": "# new note"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [row]), "--dest", ".scratch/s4/pkg")
    assert r.returncode == 1 and "not a .py file" in r.stdout


def test_refs_skips_dependency_folders_and_checks_ids_on_word_boundaries(repo):
    (repo / "src" / "pkg" / "venv").mkdir()
    (repo / "src" / "pkg" / "venv" / "v.py").write_bytes(b"# see src/pkg/never.py\n")
    (repo / "src" / "pkg" / "c.py").write_bytes(b"# docs/DECISIONS.md, D1\n")
    r = run(repo, "refs", "src/pkg", "--decisions", "docs/DECISIONS.md", "--id-pattern", ID_PATTERN)
    assert "never.py" not in r.stdout and "MISSING-ID src/pkg/c.py:1 D1" in r.stdout, r.stdout


def test_refs_stops_on_a_bad_pattern_and_skips_empty_ids(repo):
    r = run(repo, "refs", "src/pkg", "--decisions", "docs/DECISIONS.md", "--id-pattern", "(")
    assert r.returncode == 2 and last(r).startswith("RESULT: STOP") and "Traceback" not in r.stderr
    r = run(repo, "refs", "src/pkg", "--decisions", "docs/DECISIONS.md", "--id-pattern", r"(D\d+)?")
    assert r.returncode == 0 and ", 2 ids" in r.stdout, r.stdout


def test_score_reads_relative_paths_from_the_root_a_json_list_and_a_bom(repo):
    write(repo, "plants.json", [GOOD])
    report = "### H1 the twin\nclaim: `a.py:12` see nothing\n"
    (repo / "run.json").write_text(json.dumps([{"type": "system"}, {"result": report}]), encoding="utf-8-sig")
    r = run(repo, "score", "src/pkg", "plants.json", "run.json")
    assert r.returncode == 0 and "FOUND P1 a.py:11 by H1" in r.stdout, r.stdout


def test_score_stops_on_repeated_ids_and_a_pass_mark_below_one(repo):
    plants = write(repo, "plants.json", [GOOD])
    twice = write(repo, "twice.md", "### H1 one\nclaim: `a.py:12` x\n### H1 two\nclaim: `b.py:1` y\n")
    r = run(repo, "score", "src/pkg", plants, twice)
    assert r.returncode == 1 and "repeats a hypothesis id" in last(r)
    once = write(repo, "once.md", "### H1 one\nclaim: `a.py:12` x\n")
    r = run(repo, "score", "src/pkg", plants, once, "--pass-mark", "0")
    assert r.returncode == 2 and "--pass-mark" in last(r)


def test_one_hypothesis_credits_one_plant(repo):
    plants = write(repo, "plants.json", [GOOD, SECOND])
    both = write(repo, "both.md", "### H1 both\nclaim: `a.py:12` and `a.py:4` everything\n")
    r = run(repo, "score", "src/pkg", plants, both)
    assert r.stdout.count("FOUND") == 1 and r.stdout.count("NOT CITED") == 1, r.stdout


SPACED = b"X = 1\nW = 0\n# doubles x\nA = 2\nB = 3\nC = 4\nD = 5\n# then adds one\nY = 2\n"
SPACED_ROWS = [
    {"id": "P1", "file": "n.py", "old": "# doubles x", "new": "# halves x"},
    {"id": "P2", "file": "n.py", "old": "# then adds one", "new": "# then adds two"},
]


def test_score_gives_a_hypothesis_to_the_nearest_plant_whatever_the_order(repo):
    (repo / "src" / "pkg" / "n.py").write_bytes(SPACED)
    plants = write(repo, "plants.json", SPACED_ROWS)
    range_first = write(
        repo, "a.md", "### H1 adds\nclaim: `n.py:5-7` adds two\n\n### H2 halves\nclaim: `n.py:3` halves\n"
    )
    r = run(repo, "score", "src/pkg", plants, range_first)
    assert r.stdout.splitlines()[1:] == [
        "FOUND P1 n.py:3 by H2",
        "FOUND P2 n.py:8 by H1",
        "CREDITED 0 of 2 plants are also quoted; found by position only: P1, P2",
        "RESULT: SCORE 2 of 2 plants cited, 0 other hypotheses, pass mark 2: PASS",
    ]
    assert r.returncode == 0
    covering = write(repo, "c.md", "### H1 adds\nclaim: `n.py:4-8` adds two\n")
    assert run(repo, "score", "src/pkg", plants, covering).stdout.splitlines()[1:3] == [
        "NOT CITED P1 n.py:3",
        "FOUND P2 n.py:8 by H1",
    ]
    range_last = write(
        repo, "b.md", "### H1 halves\nclaim: `n.py:3` halves\n\n### H2 adds\nclaim: `n.py:5-7` adds two\n"
    )
    assert run(repo, "score", "src/pkg", plants, range_last).stdout.splitlines()[1:3] == [
        "FOUND P1 n.py:3 by H1",
        "FOUND P2 n.py:8 by H2",
    ]


def test_score_gives_a_tie_to_the_plant_listed_first_and_counts_it_once(repo):
    (repo / "src" / "pkg" / "n.py").write_bytes(SPACED)
    between = write(
        repo, "tie.md", "### H1 between\nclaim: `n.py:5-6` both\n\n### H2 elsewhere\nclaim: `b.py:1` other\n"
    )
    r = run(repo, "score", "src/pkg", write(repo, "plants.json", SPACED_ROWS), between)
    assert r.stdout.splitlines()[1:] == [
        "FOUND P1 n.py:3 by H1",
        "NOT CITED P2 n.py:8",
        "OTHER H2 b.py:1",
        "CREDITED 0 of 2 plants are also quoted; found by position only: P1",
        "RESULT: SCORE 1 of 2 plants cited, 1 other hypotheses, pass mark 2: FAIL",
    ]
    assert r.returncode == 1
    inside = write(repo, "inside.md", "### H1 both\nclaim: `n.py:3-9` both\n")
    r = run(repo, "score", "src/pkg", write(repo, "plants.json", SPACED_ROWS), inside)
    assert r.stdout.splitlines()[1:3] == ["FOUND P1 n.py:3 by H1", "NOT CITED P2 n.py:8"]
    r = run(repo, "score", "src/pkg", write(repo, "reversed.json", SPACED_ROWS[::-1]), between)
    assert r.stdout.splitlines()[1:3] == ["FOUND P2 n.py:8 by H1", "NOT CITED P1 n.py:3"]


def test_score_lists_a_second_hypothesis_on_one_plant_without_counting_it(repo):
    plants = write(repo, "plants.json", [GOOD, SECOND])
    twice = write(repo, "twice.md", "### H1 twin\nclaim: `a.py:11` twin\n\n### H2 twin again\nclaim: `a.py:12` twin\n")
    r = run(repo, "score", "src/pkg", plants, twice)
    assert r.stdout.splitlines()[1:] == [
        "FOUND P1 a.py:11 by H1, H2",
        "NOT CITED P2 a.py:4",
        "CREDITED 0 of 2 plants are also quoted; found by position only: P1",
        "RESULT: SCORE 1 of 2 plants cited, 0 other hypotheses, pass mark 2: FAIL",
    ]


def test_assign_holds_its_contract_on_seeded_random_reports(module):
    import random

    fit = {
        ("a.py", "a.py"): (1, True),
        ("sub/a.py", "a.py"): (1, False),
        ("a.py", "sub/a.py"): (1, True),
        ("sub/a.py", "sub/a.py"): (2, True),
        ("b.py", "b.py"): (1, True),
        ("b.py", "x/b.py"): (1, True),
    }
    rng = random.Random(20261210)
    both = 0
    for _case in range(400):
        spots = rng.sample([(name, line) for name in ("a.py", "sub/a.py", "b.py") for line in range(5, 100, 5)], 6)
        plants = [module.Plant(f"P{i}", name, "o", "n", 0, line, line) for i, (name, line) in enumerate(spots)]
        found = []
        for h in range(rng.randint(0, 8)):
            cites = []
            for _cite in range(rng.randint(0, 2)):
                low = rng.randint(1, 105)
                cites.append(
                    (rng.choice(["a.py", "sub/a.py", "b.py", "x/b.py"]), low, low + rng.choice([0, 0, 0, 3, 9, 12]))
                )
            found.append((f"H{h}", cites))
        listed = module.assign(plants, found)
        flat = [hid for hits in listed.values() for hid in hits]
        assert len(flat) == len(set(flat))
        owner = {hid: pid for pid, hits in listed.items() for hid in hits}
        for hid, cites in found:
            picks = []
            for name, low, high in cites:
                reached = [
                    (-fit[p.file, name][0], max(low - p.line, p.line - high, 0), not fit[p.file, name][1], i)
                    for i, p in enumerate(plants)
                    if (p.file, name) in fit and high - low < 10 and low - 2 <= p.line <= high + 2
                ]
                both += len({plants[r[3]].file for r in reached}) > 1
                if reached:
                    picks.append((min(reached)[1], min(reached)[3]))
            assert owner.get(hid) == (plants[min(picks)[1]].id if picks else None)
        shuffled = found[:]
        rng.shuffle(shuffled)
        again = module.assign(plants, shuffled)
        assert {pid: set(hits) for pid, hits in again.items()} == {pid: set(hits) for pid, hits in listed.items()}
    assert both >= 10


def test_seed_reports_a_plant_in_a_file_that_cannot_be_decoded(repo):
    (repo / "src" / "pkg" / "junk.py").write_bytes(b"\xff\xfe not python")
    row = {"id": "P1", "file": "junk.py", "old": "not", "new": "yes"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [row]), "--dest", ".scratch/s4/pkg")
    assert r.returncode == 1 and "cannot be decoded" in r.stdout and "Traceback" not in r.stderr
    assert not (repo / ".scratch").exists()


def test_a_report_that_is_not_utf8_stops_without_a_traceback(repo):
    plants = write(repo, "plants.json", [GOOD])
    (repo / "run16.md").write_text(REPORT, encoding="utf-16")
    r = run(repo, "score", "src/pkg", plants, "run16.md")
    assert r.returncode == 2 and last(r).startswith("RESULT: STOP, cannot read the report")
    assert "Traceback" not in r.stderr


def test_seed_refuses_a_plant_inside_the_lines_of_a_longer_one(repo):
    body = b"X = 1\n# one\n# two\n# three\n# four\n# five\n# six\n# seven\nY = 2\n"
    (repo / "src" / "pkg" / "n.py").write_bytes(body)
    long_old = "# one\n# two\n# three\n# four\n# five\n# six\n# seven"
    rows = [
        {"id": "P1", "file": "n.py", "old": long_old, "new": long_old.replace("# one", "# uno")},
        {"id": "P2", "file": "n.py", "old": "# seven", "new": "# eight"},
    ]
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", rows), "--dest", ".scratch/s5/pkg")
    assert r.returncode == 1 and "plants P1 and P2 touch the same line 8" in r.stdout
    assert not (repo / ".scratch").exists()


def test_score_fails_a_report_over_the_hypothesis_cap(repo):
    plants = write(repo, "plants.json", [GOOD])
    seven = "".join(f"### H{i} twin\nclaim: `a.py:11` twin\n\n" for i in range(1, 8))
    r = run(repo, "score", "src/pkg", plants, write(repo, "seven.md", seven))
    assert r.returncode == 0 and last(r) == "RESULT: SCORE 1 of 1 plants cited, 0 other hypotheses, pass mark 1: PASS"
    r = run(repo, "score", "src/pkg", plants, write(repo, "eight.md", seven + "### H8 twin\nclaim: `a.py:11` twin\n"))
    assert r.returncode == 1 and last(r).endswith("pass mark 1: FAIL, 8 hypotheses is over the cap of 7")


NESTED = [GOOD, {**GOOD, "id": "P2", "file": "sub/a.py"}]


@pytest.fixture
def nested(repo):
    (repo / "src" / "pkg" / "sub").mkdir()
    (repo / "src" / "pkg" / "sub" / "a.py").write_bytes(A.encode("utf-8"))
    return repo


@pytest.mark.parametrize("rows", [NESTED, NESTED[::-1]])
@pytest.mark.parametrize(
    ("top", "below"),
    [
        ("a.py:11", "sub/a.py:11"),
        ("src/pkg/a.py:11", "pkg\\sub\\a.py:11"),
        (".scratch\\seeded\\pkg\\a.py:11", "./.scratch/seeded/pkg/sub/a.py:11"),
    ],
)
def test_score_tells_two_files_of_one_name_apart_by_the_cited_path(nested, rows, top, below):
    plants = write(nested, "plants.json", rows)
    report = write(nested, "run.md", f"### H1 top\nclaim: `{top}` twin\n\n### H2 below\nclaim: `{below}` twin\n")
    r = run(nested, "score", "src/pkg", plants, report)
    assert "FOUND P1 a.py:11 by H1" in r.stdout and "FOUND P2 sub/a.py:11 by H2" in r.stdout, r.stdout
    assert last(r) == "RESULT: SCORE 2 of 2 plants cited, 0 other hypotheses, pass mark 2: PASS"


def test_a_plant_out_of_reach_never_takes_a_credit_away(nested):
    far = {**GOOD, "id": "P2", "file": "sub/a.py", "old": TRAILING, "new": "# set x to two"}
    below = write(nested, "below.md", "### H1 below\nclaim: `sub/a.py:11` twin\n")
    bare = write(nested, "bare.md", "### H1 bare\nclaim: `a.py:4` two\n")
    for rows in ([GOOD], [GOOD, far], [far, GOOD]):
        r = run(nested, "score", "src/pkg", write(nested, "plants.json", rows), below, "--pass-mark", "1")
        assert "FOUND P1 a.py:11 by H1" in r.stdout and "OTHER" not in r.stdout, r.stdout
    for rows in ([far], [GOOD, far], [far, GOOD]):
        r = run(nested, "score", "src/pkg", write(nested, "plants.json", rows), bare, "--pass-mark", "1")
        assert "FOUND P2 sub/a.py:4 by H1" in r.stdout and "OTHER" not in r.stdout, r.stdout
    two = "### H1 top\nclaim: `sub/a.py:6` and `a.py:11` twin\n"
    r = run(nested, "score", "src/pkg", write(nested, "plants.json", [far, GOOD]), write(nested, "two.md", two))
    assert "FOUND P1 a.py:11 by H1" in r.stdout and "NOT CITED P2 sub/a.py:4" in r.stdout, r.stdout
    owt = "### H1 top\nclaim: `a.py:11` and `sub/a.py:6` twin\n"
    r = run(nested, "score", "src/pkg", write(nested, "plants.json", [far, GOOD]), write(nested, "owt.md", owt))
    assert "FOUND P1 a.py:11 by H1" in r.stdout and "NOT CITED P2 sub/a.py:4" in r.stdout, r.stdout


def test_a_bare_file_name_credits_a_plant_in_a_subfolder_when_no_file_of_that_name_is_planted_above_it(nested):
    plants = write(nested, "plants.json", [NESTED[1]])
    r = run(nested, "score", "src/pkg", plants, write(nested, "run.md", "### H1 below\nclaim: `a.py:11` twin\n"))
    assert "FOUND P2 sub/a.py:11 by H1" in r.stdout and "NOT CITED P2" not in r.stdout, r.stdout
    dotted = write(nested, "dotted.md", "### H1 below\nclaim: `./a.py:11` twin\n")
    assert "FOUND P2 sub/a.py:11 by H1" in run(nested, "score", "src/pkg", plants, dotted).stdout
    other = write(nested, "other.md", "### H1 elsewhere\nclaim: `lib/a.py:11` twin\n")
    assert "OTHER H1 lib/a.py:11" in run(nested, "score", "src/pkg", plants, other).stdout


def test_spacing_is_measured_from_the_last_changed_line_of_the_earlier_plant(repo):
    body = b"X = 1\n# one\n# two\n# three\nA = 2\nB = 3\nC = 4\n# eight\n# nine\nY = 2\n"
    (repo / "src" / "pkg" / "n.py").write_bytes(body)
    block = "# one\n# two\n# three"
    first = {"id": "P1", "file": "n.py", "old": block, "new": "# uno\n# two\n# tres"}
    near = {"id": "P2", "file": "n.py", "old": "# eight", "new": "# huit"}
    for rows in ([first, near], [near, first]):
        plants = write(repo, "plants.json", rows)
        r = run(repo, "seed", "src/pkg", plants, "--dest", ".scratch/s6/pkg")
        assert r.returncode == 1 and "plants P1 and P2 are 4 lines apart, fewer than 5" in r.stdout, r.stdout
        assert not (repo / ".scratch").exists()
        assert (
            "4 lines apart"
            in run(repo, "score", "src/pkg", plants, write(repo, "run.md", "### H1 x\nclaim: `n.py:2` uno\n")).stdout
        )
    apart = {"id": "P2", "file": "n.py", "old": "# nine", "new": "# neuf"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [first, apart]), "--dest", ".scratch/s6/pkg")
    assert r.returncode == 0 and "PLANTED P1 n.py:2" in r.stdout and "PLANTED P2 n.py:9" in r.stdout, r.stdout


def test_shared_path_parts_come_before_distance_and_the_whole_path_only_breaks_ties(nested):
    reason = "# second line of the reason"
    top4 = SECOND
    top6 = {"id": "P1", "file": "a.py", "old": reason, "new": "# third line of the reason"}
    below4 = {**SECOND, "id": "P2", "file": "sub/a.py"}
    below6 = {**top6, "id": "P2", "file": "sub/a.py"}
    named = write(nested, "named.md", "### H1 below\nclaim: `sub/a.py:6` two\n")
    bare = write(nested, "bare.md", "### H1 top\nclaim: `a.py:4` two\n\n### H2 below\nclaim: `a.py:6` third\n")
    for flip in (1, -1):
        r = run(
            nested, "score", "src/pkg", write(nested, "plants.json", [top6, below4][::flip]), named, "--pass-mark", "1"
        )
        assert "NOT CITED P1 a.py:6" in r.stdout and "FOUND P2 sub/a.py:4 by H1" in r.stdout, r.stdout
        r = run(nested, "score", "src/pkg", write(nested, "plants.json", [{**top4, "id": "P1"}, below6][::flip]), bare)
        assert "FOUND P1 a.py:4 by H1" in r.stdout and "FOUND P2 sub/a.py:6 by H2" in r.stdout, r.stdout


def test_root_naming_a_file_stops_with_not_a_folder(repo):
    r = run(repo, "refs", "src/pkg", root=str(repo / "docs" / "DECISIONS.md"))
    assert r.returncode == 2 and "--root is not a folder" in r.stdout, r.stdout


def test_a_plant_naming_a_missing_py_file_is_a_problem_not_a_crash(repo):
    row = {"id": "P1", "file": "ghost.py", "old": "x", "new": "y"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [row]), "--dest", ".scratch/s/pkg")
    assert r.returncode == 1 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert "P1: not a .py file in scope: ghost.py" in r.stdout, r.stdout


def test_seed_and_refs_leave_out_a_symlink_that_points_outside_the_scope(repo):
    outside = repo / "outside"
    outside.mkdir()
    (outside / "secret.py").write_bytes(b"SECRET = 1  # see src/pkg/gone.py\n")
    link = repo / "src" / "pkg" / "link.py"
    try:
        link.symlink_to(outside / "secret.py")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks cannot be created on this account")
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [GOOD]), "--dest", ".scratch/s/pkgcopy")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "SKIP src/pkg/link.py: symlink or outside the scope, not read or copied" in r.stdout.splitlines()
    assert not (repo / ".scratch" / "s" / "pkgcopy" / "link.py").exists()
    assert last(r) == "RESULT: SEEDED 1 plants, 2 files copied under .scratch/s/pkgcopy"
    r = run(repo, "refs", "src/pkg")
    assert r.returncode == 0 and "SKIP src/pkg/link.py: symlink or outside the scope, not read or copied" in r.stdout
    assert "MISSING src/pkg/link.py" not in r.stdout, r.stdout


@pytest.mark.parametrize(("sep", "escaped"), [("\n", "\\x0a"), ("\x85", "\\x85"), ("\u2028", "\\u2028"), ("\u202e", "\\u202e"), ("\udcff", "\\udcff")])
def test_a_file_name_with_a_separator_bidi_or_surrogate_character_cannot_forge_or_stop_the_output(repo, sep, escaped):
    # on Windows a colon in a file name opens an NTFS alternate data stream, so the name there carries none
    forged = "RESULT REFS DONE" if sys.platform == "win32" else "RESULT: REFS DONE, 0 missing, 0 ambiguous, 0 missing ids"
    name = f"x{sep}{forged}{sep}.py"
    try:
        (repo / "src" / "pkg" / name).write_bytes(b"# see src/pkg/gone.py\n")
    except (OSError, ValueError):
        pytest.skip("this file system does not allow that character in a file name")
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(repo), "refs", "src/pkg"], cwd=repo.parent, capture_output=True
    )
    out = r.stdout.decode("utf-8", errors="replace")
    assert r.returncode == 0, out
    results = [line for line in out.splitlines() if line.startswith("RESULT")]
    assert len(results) == 1 and results[0] == out.splitlines()[-1], out
    assert escaped in out


def test_a_symlink_loop_stops_without_a_traceback(repo):
    loop = repo / "src" / "pkg" / "loop.py"
    try:
        loop.symlink_to(loop)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks cannot be created on this account")
    row = {"id": "P1", "file": "loop.py", "old": "x", "new": "y"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [row]), "--dest", ".scratch/s/pkgcopy")
    assert "Traceback" not in r.stderr and r.stdout.splitlines()[-1].startswith("RESULT: STOP"), r.stdout + r.stderr


def make_link(link: Path, target: Path, kind: str) -> None:
    if kind == "junction":
        if sys.platform != "win32":
            pytest.skip("junctions exist only on Windows")
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        assert r.returncode == 0, r.stdout + r.stderr
        return
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks cannot be created on this account")


@pytest.mark.parametrize("kind", ["symlink", "junction"])
def test_a_linked_folder_is_pruned_before_descent_with_one_skip_line(repo, kind):
    outside = repo / "outside"
    (outside / "deep").mkdir(parents=True)
    (outside / "secret.py").write_bytes(b"SECRET = 1  # see src/pkg/gone.py\n")
    (outside / "deep" / "more.py").write_bytes(b"MORE = 1\n")
    make_link(repo / "src" / "pkg" / "linked", outside, kind)
    r = run(repo, "refs", "src/pkg")
    out = r.stdout.splitlines()
    assert r.returncode == 0, r.stdout + r.stderr
    assert [line for line in out if "linked" in line] == ["SKIP src/pkg/linked/: linked folder, not entered, read or copied"], r.stdout


@pytest.mark.parametrize("kind", ["symlink", "junction"])
def test_seed_does_not_copy_a_folder_linked_back_into_the_scope(repo, kind):
    (repo / "src" / "pkg" / "sub").mkdir()
    (repo / "src" / "pkg" / "sub" / "c.py").write_bytes(b"C = 1\n")
    make_link(repo / "src" / "pkg" / "again", repo / "src" / "pkg" / "sub", kind)
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [GOOD]), "--dest", ".scratch/s/pkgcopy")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "SKIP src/pkg/again/: linked folder, not entered, read or copied" in r.stdout.splitlines()
    assert not (repo / ".scratch" / "s" / "pkgcopy" / "again").exists()
    assert last(r) == "RESULT: SEEDED 1 plants, 3 files copied under .scratch/s/pkgcopy"


def test_refs_reads_an_upper_case_extension_on_windows(repo):
    if sys.platform != "win32":
        pytest.skip("file names are case-insensitive only on Windows")
    (repo / "src" / "pkg" / "UPPER.PY").write_bytes(b"# see src/pkg/gone.py\n")
    r = run(repo, "refs", "src/pkg")
    assert r.returncode == 0 and "MISSING src/pkg/UPPER.PY:1 src/pkg/gone.py" in r.stdout, r.stdout




def test_seed_leaves_out_every_claude_folder_and_says_so(repo):
    (repo / "src" / "pkg" / ".claude").mkdir()
    (repo / "src" / "pkg" / ".claude" / "settings.json").write_bytes(b'{"hooks": {}}')
    (repo / "src" / "pkg" / "sub" / ".claude").mkdir(parents=True)
    (repo / "src" / "pkg" / "sub" / ".claude" / "x.json").write_bytes(b"{}")
    (repo / "src" / "pkg" / "sub" / "c.py").write_bytes(b"C = 1\n")
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [GOOD]), "--dest", ".scratch/s/pkgcopy")
    assert r.returncode == 0, r.stdout + r.stderr
    lines = r.stdout.splitlines()
    assert "SKIP src/pkg/.claude/: .claude folder, not copied" in lines
    assert "SKIP src/pkg/sub/.claude/: .claude folder, not copied" in lines
    assert sum(1 for l in lines if ".claude folder, not copied" in l) == 2
    copy = repo / ".scratch" / "s" / "pkgcopy"
    assert not list(copy.rglob(".claude")) and (copy / "sub" / "c.py").is_file()
    assert last(r) == "RESULT: SEEDED 1 plants, 3 files copied under .scratch/s/pkgcopy"
    r = run(repo, "refs", "src/pkg")
    assert ".claude folder, not copied" not in r.stdout


def test_seed_refuses_a_plant_inside_a_claude_folder(repo):
    (repo / "src" / "pkg" / ".claude").mkdir()
    (repo / "src" / "pkg" / ".claude" / "h.py").write_bytes(b"# old note\nV = 1\n")
    row = {"id": "P1", "file": ".claude/h.py", "old": "# old note", "new": "# new note"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [row]), "--dest", ".scratch/s4/pkg")
    assert r.returncode == 1 and "skips" in r.stdout and not (repo / ".scratch").exists()


def test_seed_leaves_out_a_claude_folder_whatever_its_letter_case(repo):
    (repo / "src" / "pkg" / ".Claude").mkdir()
    (repo / "src" / "pkg" / ".Claude" / "settings.json").write_bytes(b'{"hooks": {}}')
    (repo / "src" / "pkg" / ".Claude" / "h.py").write_bytes(b"# old note\nV = 1\n")
    r = run(repo, "seed", "src/pkg", write(repo, "plants.json", [GOOD]), "--dest", ".scratch/s/pkgcopy")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "SKIP src/pkg/.Claude/: .claude folder, not copied" in r.stdout.splitlines()
    assert not [p for p in (repo / ".scratch").rglob("*") if p.name.casefold() == ".claude"]
    assert last(r) == "RESULT: SEEDED 1 plants, 2 files copied under .scratch/s/pkgcopy"
    row = {"id": "P1", "file": ".Claude/h.py", "old": "# old note", "new": "# new note"}
    r = run(repo, "seed", "src/pkg", write(repo, "plants2.json", [row]), "--dest", ".scratch/s2/pkg")
    assert r.returncode == 1 and "skips" in r.stdout


# ------------------------------------------------------------------------------------- new in version 2.0


def test_refs_strict_fails_only_on_missing_references_and_ids(repo):
    assert run(repo, "refs", "src/pkg", "--strict").returncode == 1
    (repo / "src" / "clean").mkdir()
    (repo / "src" / "clean" / "c.py").write_bytes(b"# see other/place.py and run python lost.py\nQ = 1\n")
    r = run(repo, "refs", "src/clean", "--strict")
    assert r.returncode == 0 and "AMBIGUOUS" in r.stdout and "RUN-LINE" in r.stdout, r.stdout
    (repo / "src" / "clean" / "c.py").write_bytes(b"# docs/DECISIONS.md, D9\nQ = 1\n")
    ids = ("--decisions", "docs/DECISIONS.md", "--id-pattern", ID_PATTERN)
    assert run(repo, "refs", "src/clean", "--strict", *ids).returncode == 1
    assert run(repo, "refs", "src/clean", *ids).returncode == 0


def test_refs_flags_a_run_line_that_leaves_out_its_folder(repo):
    (repo / "top.py").write_bytes(b"T = 1\n")
    (repo / "src" / "pkg" / "r.py").write_bytes(
        b'"""Makes a chart.\n\n  uv run python r.py\n  uv run r.py [folder]\n  py -3.13 -I top.py\n  python gone.py\n'
        b'  python src/pkg/r.py\n  happy r.py\n"""\n'
    )
    lines = run(repo, "refs", "src/pkg").stdout.splitlines()
    assert [x for x in lines if x.startswith("RUN-LINE")] == [
        "RUN-LINE src/pkg/r.py:3 r.py is not at the repository root, it is in src/pkg/",
        "RUN-LINE src/pkg/r.py:4 r.py is not at the repository root, it is in src/pkg/",
        "RUN-LINE src/pkg/r.py:6 gone.py is not at the repository root, nor beside this file",
    ]
    assert "RUN LINES 4 checked, 3 do not run from the repository root" in lines
    assert run(repo, "refs", "src/pkg", "--base", "src/pkg").stdout.count("RUN-LINE") == 1


def test_refs_reads_code_at_the_repository_root_and_skips_scratch(repo):
    (repo / "top.py").write_bytes(b"# see docs/gone.md\n")
    (repo / ".scratch" / "old").mkdir(parents=True)
    (repo / ".scratch" / "old" / "x.py").write_bytes(b"# see docs/never.md\n")
    r = run(repo, "refs", ".")
    assert r.returncode == 0 and "MISSING top.py:1 docs/gone.md" in r.stdout and "never.md" not in r.stdout, r.stdout


def test_score_credits_a_plant_only_when_its_words_are_quoted(repo):
    plants = write(repo, "plants.json", [GOOD])
    quoted = write(repo, "q.md", '### H1 x\nclaim: a.py:11 "Docstring, see nothing at all for the twin."\n')
    assert "CREDITED 1 of 1 plants are also quoted" in run(repo, "score", "src/pkg", plants, quoted).stdout
    other = write(repo, "o.md", '### H1 x\nclaim: a.py:12 "return X, long on purpose, and more"\n')
    r = run(repo, "score", "src/pkg", plants, other)
    assert "found by position only: P1" in r.stdout and last(r).endswith("PASS"), r.stdout


def saved_run(work: Path, report: str, skip: tuple = (), parts: tuple = (), **final) -> str:
    """What claude --output-format json --verbose prints for a reader that opened every file but the skipped ones."""
    events = [{"type": "system", "subtype": "init", "tools": ["Read", "Grep", "Glob"], "claude_code_version": "9.9.9"}]
    for number, path in enumerate(sorted(work.rglob("*.py"))):
        if path.relative_to(work).as_posix() not in skip:
            call = {"type": "tool_use", "id": f"t{number}", "name": "Read", "input": {"file_path": str(path)}}
            events.append({"type": "assistant", "message": {"content": [call]}})
            for name, first, count, total in parts:
                if path.name == name:
                    file = {"filePath": str(path), "startLine": first, "numLines": count, "totalLines": total}
                    events.append({"type": "user", "message": {"content": []}, "tool_use_result": {"type": "text", "file": file}})
    end = {"type": "result", "is_error": False, "result": report, "total_cost_usd": 0.05, "modelUsage": {"model-x": {}}}
    return json.dumps([*events, end | final])


def read_with(module, monkeypatch, capsys, repo, report, *args, command=("read", "src/pkg"), skip=(), problem="", proxy="", **final):
    seen = {}
    if proxy:
        monkeypatch.setenv("ANTHROPIC_BASE_URL", proxy)
    else:
        monkeypatch.delenv("ANTHROPIC_BASE_URL", raising=False)

    def fake(work, model):
        seen["files"] = sorted(p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file())
        seen["brief"] = (work / "brief.md").read_text(encoding="utf-8")
        seen["work"] = work
        return ("" if report is None else saved_run(work, report, skip, **final)), problem

    monkeypatch.setattr(module, "launch", fake)
    monkeypatch.setattr(sys, "argv", ["claims_check.py", "--root", str(repo), *command, *args])
    code = module.main()
    return code, capsys.readouterr().out, seen


REAL = """## HYPOTHESES
### H1 The twin
claim: a.py:11 "Docstring, see simulator/runner.py for the twin."
code: a.py:12 "return X  # noqa: E501"
question: 1
### H2 Invented
claim: a.py:4 "this sentence is nowhere in that file"
code: b.py:1 "Z = 3"
question: 2
## LEAVES OUT
- a.py:1 the unit is missing
## CONSIDERED AND DROPPED
- b.py:1 a fair reading works
## OUTSIDE
None
## FILES READ
a.py full, b.py full
## NOTES
Nothing.
"""


def test_read_shows_findings_and_marks_a_quote_that_is_not_in_the_file(repo, module, monkeypatch, capsys):
    (repo / "src" / "pkg" / "secret.env").write_bytes(b"KEY=1\n")
    before = {p: md5(p) for p in (repo / "src").rglob("*") if p.is_file()}
    code, out, seen = read_with(module, monkeypatch, capsys, repo, REAL)
    lines = out.splitlines()
    assert code == 0, out
    assert seen["files"] == ["a.py", "b.py", "brief.md"]
    assert "`pkg`" in seen["brief"] and "{" not in seen["brief"]
    assert "FINDING H1 The twin" in lines and "UNQUOTED H2 Invented" in lines
    assert "  the claim quote is not in the cited file, so check it first" in lines
    assert "DROPPED b.py:1 a fair reading works" in lines
    assert not [x for x in lines if x.startswith(("OUTSIDE", "NOTE ", "UNREAD", "WARN the reader", "WARN ANTHROPIC"))]
    assert "HIDDEN 1 lines on comments that are true but leave something out; they are in report.md" in lines
    assert any(x.startswith("ATTENTION CHECK not run on this package; run demo once") for x in lines)
    assert any(x.startswith("RUN model-x, claude 9.9.9, brief ") and x.endswith("0.0500 USD reported") for x in lines)
    assert lines[-1] == "RESULT: READ COMPLETE, 2 findings to check, 1 of them with a quote not found"
    assert {p: md5(p) for p in (repo / "src").rglob("*") if p.is_file()} == before
    assert (repo / ".scratch" / "claims-check" / ".gitignore").read_text(encoding="utf-8") == "*\n"
    assert (seen["work"].parent / "report.md").read_text(encoding="utf-8") == REAL
    assert not (repo / ".scratch" / "claims-check" / "reader.lock").exists()


@pytest.mark.parametrize(
    ("report", "options", "reason"),
    [
        (REAL, {"skip": ("b.py",)}, "INCOMPLETE b.py was not opened"),
        (REAL, {"is_error": True, "subtype": "error_max_turns"}, "INCOMPLETE the reader did not finish (error_max_turns)"),
        (REAL.replace("### H2", "### H1"), {}, "INCOMPLETE the report uses a finding number twice"),
        ("I will start by reading the files.", {}, "INCOMPLETE the report has no findings section"),
        ("## HYPOTHESES\n" + "".join(f"### H{i} t\n" for i in range(1, 18)), {}, "INCOMPLETE the report lists 17 findings, over the limit of 16"),
        (REAL, {"problem": "claude ended with code 1"}, "INCOMPLETE claude ended with code 1"),
    ],
)
def test_read_says_partial_when_the_run_is_not_whole(repo, module, monkeypatch, capsys, report, options, reason):
    code, out, _ = read_with(module, monkeypatch, capsys, repo, report, **options)
    assert code == 1 and reason in out.splitlines(), out
    assert out.splitlines()[-1].startswith("RESULT: READ PARTIAL, ")


@pytest.mark.parametrize(
    ("line", "warns"),
    [
        ("a.py full, b.py full. No text came back shortened or replaced by a marker.", False),
        ("Nothing was truncated.", False),
        ("a.py full, b.py partial", True),
        ("a.py came back compressed", True),
        ("No text was shortened except in b.py", True),
        ("a.py was not read in full: the middle was truncated", True),
    ],
)
def test_read_warns_only_when_the_reader_says_text_was_cut(repo, module, monkeypatch, capsys, line, warns):
    report = REAL.replace("a.py full, b.py full", line)
    code, out, _ = read_with(module, monkeypatch, capsys, repo, report)
    assert code == 0, out
    assert (f"WARN the reader may not have seen all the text; it says: {line}" in out.splitlines()) is warns, out


@pytest.mark.parametrize(
    ("proxy", "warns"),
    [("", False), ("https://api.anthropic.com/", False), ("http://user:secret@127.0.0.1:8787", True)],
)
def test_read_names_a_proxy_without_printing_its_address(repo, module, monkeypatch, capsys, proxy, warns):
    _code, out, _ = read_with(module, monkeypatch, capsys, repo, REAL, proxy=proxy)
    assert ("WARN ANTHROPIC_BASE_URL is set" in out) is warns and "secret" not in out, out


@pytest.mark.parametrize(
    ("parts", "gap"),
    [
        ((("b.py", 1, 40, 100), ("b.py", 61, 40, 100)), "INCOMPLETE only 80 of the 100 lines of b.py were opened"),
        ((("b.py", 1, 60, 100), ("b.py", 51, 50, 100)), ""),
        ((("b.py", 1, 1, 1),), ""),
    ],
)
def test_read_says_partial_when_lines_of_a_file_were_never_opened(repo, module, monkeypatch, capsys, parts, gap):
    code, out, _ = read_with(module, monkeypatch, capsys, repo, REAL, parts=parts)
    assert (code == 1) is bool(gap), out
    assert (gap in out.splitlines()) if gap else ("INCOMPLETE" not in out), out


def test_read_names_the_rules_that_stand_above_the_reader(repo, module, monkeypatch, capsys):
    monkeypatch.setattr(module.Path, "home", lambda: repo)
    (repo / ".claude").mkdir()
    assert not [p for p in module.rules_above(repo / "x" / "w") if repo.resolve() in p.parents]
    (repo / "CLAUDE.md").write_bytes(b"Always answer in verse.\n")
    _code, out, _ = read_with(module, monkeypatch, capsys, repo, REAL)
    warned = [x for x in out.splitlines() if x.startswith("WARN rules above the reader's folder")]
    assert len(warned) == 1 and str((repo / "CLAUDE.md").resolve()) in warned[0], out
    assert str((repo / ".claude").resolve()) not in warned[0], out


def test_an_older_python_stops_with_one_clear_line():
    code = f"import runpy, sys; sys.version_info = (3, 11, 9); runpy.run_path({str(SCRIPT)!r}, run_name='__main__')"
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert (r.returncode, r.stdout.strip(), r.stderr) == (2, "RESULT: STOP, claims_check needs Python 3.12 or later", "")


@pytest.mark.parametrize("bold", ["**claim:**", "**claim**:"])
def test_bold_labels_are_scored_like_plain_ones(repo, module, monkeypatch, capsys, bold):
    plants = write(repo, "plants.json", [GOOD])
    report = REAL.replace("see simulator/runner.py for", "see nothing at all for").replace("claim:", bold)
    code, out, _ = read_with(module, monkeypatch, capsys, repo, report, "--plants", plants)
    assert code == 0 and "FOUND P1 a.py:11 by H1" in out and "FINDING H1" not in out, out
    saved = write(repo, "bold.md", report)
    assert "FOUND P1 a.py:11 by H1" in run(repo, "score", "src/pkg", plants, saved).stdout


def test_a_claude_command_in_the_checked_folder_is_never_started(repo, module, monkeypatch):
    for name in ("claude", "claude.cmd"):
        (repo / name).write_bytes(b"@echo started\n")
        (repo / name).chmod(0o755)
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)
    monkeypatch.setenv("PATH", ".")
    monkeypatch.chdir(repo)
    assert module.launch(repo, "haiku") == ("", "Claude Code (the claude command) is not on PATH")


def test_a_few_plants_do_not_lower_the_limit_on_findings(repo, module, monkeypatch, capsys):
    plants = write(repo, "plants.json", [GOOD])
    extra = "".join(f'### H{i} t\nclaim: b.py:1 "Z = 3"\ncode: b.py:1 "Z = 3"\n' for i in range(3, 13))
    report = REAL.replace("see simulator/runner.py for", "see nothing at all for").replace("## LEAVES OUT", extra + "## LEAVES OUT")
    code, out, _ = read_with(module, monkeypatch, capsys, repo, report, "--plants", plants)
    assert code == 0 and "over the cap" not in out, out


def test_read_with_no_findings_is_complete_and_an_empty_file_need_not_be_opened(repo, module, monkeypatch, capsys):
    (repo / "src" / "pkg" / "__init__.py").write_bytes(b"")
    code, out, _ = read_with(module, monkeypatch, capsys, repo, "## HYPOTHESES\nNone found.\n", skip=("__init__.py",))
    assert code == 0 and out.splitlines()[-1].startswith("RESULT: READ COMPLETE, 0 findings"), out


def test_read_refuses_a_second_reader_and_an_output_folder_inside_the_package(repo, module, monkeypatch, capsys):
    out_folder = repo / ".scratch" / "claims-check"
    out_folder.mkdir(parents=True)
    (out_folder / "reader.lock").write_bytes(b"")
    code, out, seen = read_with(module, monkeypatch, capsys, repo, REAL)
    assert code == 2 and "another reader is running" in out and not seen, out
    assert (out_folder / "reader.lock").exists()
    code, out, seen = read_with(module, monkeypatch, capsys, repo, REAL, "--out", "src/pkg/out")
    assert code == 2 and "--out must be outside" in out and not seen, out


def test_read_stops_when_claude_cannot_start_and_frees_the_lock(repo, module, monkeypatch, capsys):
    code, out, _ = read_with(module, monkeypatch, capsys, repo, None, problem="Claude Code is not on PATH")
    assert code == 2 and out.splitlines()[-1] == "RESULT: STOP, Claude Code is not on PATH", out
    assert not (repo / ".scratch" / "claims-check" / "reader.lock").exists()


def test_read_scores_your_own_false_comments_and_lists_the_rest_apart(repo, module, monkeypatch, capsys):
    plants = write(repo, "plants.json", [GOOD])
    report = REAL.replace("see simulator/runner.py for", "see nothing at all for")
    code, out, seen = read_with(module, monkeypatch, capsys, repo, report, "--plants", plants)
    assert code == 0, out
    assert "see nothing at all" in (seen["work"] / "a.py").read_text(encoding="utf-8")
    assert "FINDING H1" not in out and "UNQUOTED H2" in out and "FOUND P1 a.py:11 by H1" in out
    assert "ATTENTION CHECK passed: 1 of 1 planted comments" in out
    bad = write(repo, "bad.json", [{**GOOD, "old": "X = 1", "new": "X = 2"}])
    code, out, seen = read_with(module, monkeypatch, capsys, repo, report, "--plants", bad)
    assert code == 1 and "PROBLEM" in out and not seen, out


def demo_report(module, count: int) -> str:
    folder = module.SKILL / "demo"
    rows = json.loads((folder / "plants.json").read_text(encoding="utf-8"))
    plants, _outputs, problems = module.planted((folder / "parcel").resolve(), rows)
    assert not problems and len(plants) == 10
    parts = [
        f'### H{i} {p.id}\nclaim: {p.file}:{p.line} "{p.new}"\ncode: {p.file}:{p.line} "{p.new}"\n'
        for i, p in enumerate(plants[:count], 1)
    ]
    return "## HYPOTHESES\n" + "".join(parts)


@pytest.mark.parametrize(("count", "passes"), [(10, True), (8, True), (7, False)])
def test_demo_passes_from_eight_of_ten_and_a_later_read_names_it(repo, module, monkeypatch, capsys, count, passes):
    report = demo_report(module, count)
    code, out, seen = read_with(module, monkeypatch, capsys, repo, report, command=("demo",))
    assert (code == 0) is passes, out
    assert f"ATTENTION CHECK {'passed' if passes else 'not passed'}: {count} of 10 planted comments" in out
    assert "plant" not in seen["brief"].lower()
    _code, out, _ = read_with(module, monkeypatch, capsys, repo, REAL)
    assert (f"with model-x ({count} of 10)" in out) is passes, out


def test_the_demo_package_behaves_as_its_true_comments_say():
    import importlib.util

    def load(name):
        spec = importlib.util.spec_from_file_location(f"parcel_{name}", SCRIPT.parent.parent / "demo" / "parcel" / f"{name}.py")
        loaded = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = loaded
        spec.loader.exec_module(loaded)
        return loaded

    rates, couriers, slots = load("rates"), load("couriers"), load("slots")
    assert [rates.weight_charge(g) for g in (500, 501, 750, 751)] == [0, 40, 40, 80]
    assert rates.price(501, express=True) == 740
    assert rates.basket_price([500] * 4) == 1400 and rates.basket_price([500] * 5) == 1575
    with pytest.raises(rates.TooHeavy):
        rates.price(20_001)
    a, b = couriers.Courier("b", 2, 2, 1000), couriers.Courier("a", 2, 1, 1000)
    assert couriers.choose([a, b], 1000) is b and couriers.choose([a, b], 1001) is None
    assert couriers.names([a, b, a]) == ["a", "b"]
    day = slots.Slots()
    assert day.free(7) == 0 and day.next_free(8) == 9 and day.next_free(17) is None
    assert [day.book(9) for _ in range(4)] == [True, True, True, False]
    with pytest.raises(KeyError):
        day.cancel(10)


def test_python_can_start_claude_here(module):
    program = module.shutil.which("claude")
    if program is None:
        pytest.skip("Claude Code is not installed here")
    r = subprocess.run([program, "--version"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip(), r.stderr


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
