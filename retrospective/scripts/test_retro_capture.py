"""Tests for retro_capture.py, run as the hook runs: a subprocess with JSON bytes on stdin."""

import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).with_name("retro_capture.py")


def run_hook(project, stdin: bytes, **env_extra):
    env = os.environ.copy()
    for name in ("RETRO_SLUG", "RETRO_ASK", "PYTHONUTF8", "PYTHONIOENCODING"):
        env.pop(name, None)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env.update(env_extra)
    done = subprocess.run([sys.executable, "-B", str(HOOK)], input=stdin, env=env,
                          capture_output=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stdout.decode("utf-8")


def turn(role, text):
    return {"type": role, "message": {"role": role, "content": text}}


def stop(project, turns, payload=None, **env):
    transcript = project / "transcript.jsonl"
    transcript.write_text("".join(json.dumps(t) + "\n" for t in turns), encoding="utf-8")
    data = {"session_id": "s1", "transcript_path": str(transcript), **(payload or {})}
    return run_hook(project, json.dumps(data, ensure_ascii=False).encode("utf-8"), **env)


def slug(project):
    return project.name.lower().replace(" ", "-")


def rows(project, kind="journal"):
    path = project / ".claude" / "retro-log" / kind / f"{slug(project)}.jsonl"
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def test_user_markers(tmp_path):
    stop(tmp_path, [turn("user", "DECISION: use uv | expect: faster installs\n"
                                 "EVENT: port started\nRESULT: tests pass\n"
                                 "FRICTION: slow push\nWIN: clean tree")])
    got = [(r["type"], r["txt"], r["expect"], r["slug"], r["sid"], r["src"]) for r in rows(tmp_path)]
    assert got == [
        (kind, txt, expect, slug(tmp_path), "s1", "hook")
        for kind, txt, expect in [
            ("decision", "use uv", "faster installs"), ("event", "port started", None),
            ("result", "tests pass", None), ("friction", "slow push", None),
            ("win", "clean tree", None)]
    ]


def test_bare_decision_blocks_once(tmp_path):
    turns = [turn("user", "DECISION: drop the old parser")]
    first = stop(tmp_path, turns)
    assert json.loads(first)["decision"] == "block"
    assert stop(tmp_path, turns) == ""
    assert rows(tmp_path) == []
    assert len(rows(tmp_path, "questions")) == 1


def test_bare_decision_queues_without_block_when_asking_is_off(tmp_path):
    assert stop(tmp_path, [turn("user", "DECISION: drop the old parser")], RETRO_ASK="0") == ""
    assert rows(tmp_path) == []
    assert len(rows(tmp_path, "questions")) == 1


def test_decision_completed_later_is_written_once(tmp_path):
    turns = [turn("user", "DECISION: drop the old parser")]
    stop(tmp_path, turns)
    turns += [turn("user", "DECISION: drop the old parser | expect: fewer bugs"),
              turn("user", "DECISION: drop the old parser | expect: no bugs by May")]
    stop(tmp_path, turns)
    stop(tmp_path, turns)
    assert [(r["txt"], r["expect"]) for r in rows(tmp_path)] == [
        ("drop the old parser", "no bugs by May")]


def test_assistant_markers(tmp_path):
    text = "DECISION: rewrite it | expect: less code\nEVENT: e0\nRESULT: r0\nFRICTION: f0\nWIN: w0\n"
    text += "".join(f"EVENT: e{i}\n" for i in range(1, 8))
    stop(tmp_path, [turn("assistant", text)])
    got = rows(tmp_path)
    assert len(got) == 8
    assert {r["type"] for r in got} == {"event", "result", "friction", "win"}
    assert {r["src"] for r in got} == {"hook-assistant"}


def test_rerun_adds_nothing_and_later_marker_is_captured(tmp_path):
    turns = [turn("user", "EVENT: first thing happened")]
    stop(tmp_path, turns)
    stop(tmp_path, turns)
    assert len(rows(tmp_path)) == 1
    stop(tmp_path, turns + [turn("user", "WIN: second thing happened")])
    assert [r["type"] for r in rows(tmp_path)] == ["event", "win"]


def test_twenty_lines_per_session(tmp_path):
    turns = [turn("user", "".join(f"EVENT: user {i}\n" for i in range(30)))]
    stop(tmp_path, turns)
    assert len(rows(tmp_path)) == 20
    stop(tmp_path, turns + [turn("assistant", "WIN: one more from the assistant")])
    assert len(rows(tmp_path)) == 20


@pytest.mark.parametrize("in_transcript", [False, True])
def test_last_assistant_message_written_once(tmp_path, in_transcript):
    message = "RESULT: all cases pass"
    turns = [turn("user", "please run the tests now")]
    if in_transcript:
        turns.append(turn("assistant", message))
    stop(tmp_path, turns, {"last_assistant_message": message})
    assert [r["txt"] for r in rows(tmp_path)] == ["all cases pass"]


def test_zero_extract_logged_once(tmp_path):
    turns = [turn("user", "nothing here carries any marker")]
    stop(tmp_path, turns)
    stop(tmp_path, turns)
    log = (tmp_path / ".claude" / "retro-log" / "capture-errors.log").read_text(encoding="utf-8")
    assert log.count("zero-extract") == 1
    assert rows(tmp_path) == []


@pytest.mark.parametrize("stdin", [b"{not json", b"[1, 2]"])
def test_bad_input(tmp_path, stdin):
    assert run_hook(tmp_path, stdin) == ""
    assert not (tmp_path / ".claude").exists()


def test_stop_hook_active(tmp_path):
    assert stop(tmp_path, [turn("user", "EVENT: would be captured")], {"stop_hook_active": True}) == ""
    assert rows(tmp_path) == []


def test_missing_transcript(tmp_path):
    data = {"session_id": "s1", "transcript_path": str(tmp_path / "absent.jsonl")}
    assert run_hook(tmp_path, json.dumps(data).encode("utf-8")) == ""
    assert rows(tmp_path) == []


@pytest.mark.parametrize("recent_retro", [False, True])
def test_cadence_question(tmp_path, recent_retro):
    now = datetime.datetime.now(datetime.timezone.utc)
    # the hook counts lines newer than the 7-day cutoff when no retro exists
    seeded = [{"ts": (now - datetime.timedelta(days=1)).isoformat(), "type": "event",
               "txt": f"old {i}", "sid": "s0"} for i in range(10)]
    if recent_retro:
        seeded.append({"ts": now.isoformat(), "type": "event", "txt": "retro-marker r1", "sid": "s0"})
    journal = tmp_path / ".claude" / "retro-log" / "journal" / f"{slug(tmp_path)}.jsonl"
    journal.parent.mkdir(parents=True)
    journal.write_text("".join(json.dumps(r) + "\n" for r in seeded), encoding="utf-8")
    out = stop(tmp_path, [turn("user", "EVENT: something new today")])
    assert ("cadence" in out) is not recent_retro


def test_utf8_stdin_is_read_as_utf8(tmp_path):
    text = "the café label ends in a curly quote \u201d"
    stop(tmp_path, [turn("user", "please record the result")],
         {"last_assistant_message": f"RESULT: {text}"})
    assert [r["txt"] for r in rows(tmp_path)] == [text]
