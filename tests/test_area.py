"""bin/claude-area, the T3 adapter: real git in a throwaway HOME; t3 is stubbed."""

import json
import os
import subprocess

import pytest

from conftest import load_script

PROJECTS = {"version": 1, "fallback": "ad-hoc", "type_fallback": "investigation", "projects": [
    {"slug": "contact360", "title": "Contact360", "aliases": [], "active": True, "section": ""},
    {"slug": "ad-hoc", "title": "Ad hoc", "aliases": [], "active": True, "section": ""},
    {"slug": "old", "title": "Old one", "aliases": [], "active": False, "section": ""},
], "types": [
    {"slug": "data", "title": "Data", "aliases": [], "active": True},
    {"slug": "investigation", "title": "Investigation", "aliases": [], "active": True},
]}


@pytest.fixture
def area(home):
    stub = home / "t3-stub"
    stub.write_text('#!/bin/sh\necho "$*" >> "{}"\n[ -e "{}" ] && {{ cat "{}" >&2; exit 1; }}\nexit 0\n'.format(
        home / "t3.log", home / "t3-fail", home / "t3-fail"))
    stub.chmod(0o755)
    conf = home / ".config" / "claude-worksessions" / "config.env"
    conf.write_text(conf.read_text() + 'CWS_T3_BIN="{}"\n'.format(stub))
    cfg = home / "work_sessions" / "_config"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "projects.json").write_text(json.dumps(PROJECTS))
    return load_script("claude-area")


def request(home, name="10-00-00_x", day="06", **meta):
    d = home / "work_sessions" / "2026" / "11" / day / name
    d.mkdir(parents=True)
    (d / ".session.json").write_text(json.dumps(dict({"name": "x", "ticket": "Other"}, **meta)))
    return d


def remote(path):
    return subprocess.run(["git", "-C", str(path), "remote", "get-url", "origin"], capture_output=True,
                          text=True, check=True).stdout.strip()


def test_a_project_is_one_heading(home, area):
    a, b = request(home, "10-00-00_a"), request(home, "10-05-00_b")
    assert area.place(str(a), "contact360") == "sessions/contact360"
    area.place(str(b), "CONTACT360")                       # slugs match without case
    assert remote(a) == remote(b) == "https://sessions.invalid/sessions/contact360.git"


def test_project_and_type_make_the_heading(home, area):
    a = request(home)
    assert area.place(str(a), "ad-hoc", "data") == "ad-hoc/data"          # the same as before 4.0
    assert remote(a) == "https://sessions.invalid/ad-hoc/data.git"
    assert area.place(str(request(home, "10-05-00_b")), "contact360", "DATA") == "contact360/data"
    with pytest.raises(SystemExit, match="no type 'nope'"):
        area.place(str(a), "contact360", "nope")


def test_only_the_pointer_changes(home, area, capsys):
    d = request(home)
    (d / "work.txt").write_text("keep")
    before = (d / ".session.json").read_text()
    area.main(["--dir", str(d), "contact360"])
    assert "T3 heading: sessions/contact360" in capsys.readouterr().out
    area.main(["--dir", str(d), "ad-hoc", "data"])
    assert remote(d).endswith("/ad-hoc/data.git")
    assert (d / "work.txt").read_text() == "keep" and not (d / ".git.tmp").exists()
    assert (d / ".session.json").read_text() == before     # claude-project owns .session.json


def test_toplevel_stays_the_request_folder(home, area):
    a = request(home)
    area.place(str(a), "contact360")
    top = subprocess.run(["git", "-C", str(a), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
    assert os.path.realpath(top.stdout.strip()) == os.path.realpath(str(a))


def test_none_takes_it_out(home, area, capsys):
    d = request(home)
    area.place(str(d), "contact360")
    area.main(["--dir", str(d), "none"])
    assert not (d / ".git").exists() and "Taken out" in capsys.readouterr().out
    area.clear(str(d))          # already out: still fine


def test_unknown_project(home, area):
    with pytest.raises(SystemExit, match="no project 'nope'"):
        area.place(str(request(home)), "nope")


def test_a_real_repository_is_left_alone(home, area):
    d = request(home)
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    with pytest.raises(SystemExit, match="own .git"):
        area.place(str(d), "contact360")
    assert (d / ".git").is_dir()


def test_a_foreign_pointer_is_left_alone(home, area):
    d = request(home)
    (d / ".git").write_text("gitdir: /somewhere/else.git\n")
    with pytest.raises(SystemExit, match="own .git"):
        area.clear(str(d))
    assert (d / ".git").exists()


def test_the_exclude_list_keeps_noise_out_of_snapshots(home, area):
    d = request(home)
    area.place(str(d), "contact360")
    for f in (".scope.json", "big.parquet", "export.csv", "notes.md"):
        (d / f).write_text("x")
    out = subprocess.run(["git", "-C", str(d), "status", "--short"], capture_output=True, text=True, check=True).stdout
    assert "notes.md" in out and "parquet" not in out and "csv" not in out and "scope" not in out


def test_outside_a_request_folder(home, area):
    with pytest.raises(SystemExit, match="not inside a request folder"):
        area.request_dir(str(home))
    with pytest.raises(SystemExit, match="not inside a request folder"):
        area.request_dir(str(home / "work_sessions"))


def test_subfolder_finds_its_request(home, area):
    d = request(home)
    (d / "sub").mkdir()
    assert area.request_dir(str(d / "sub")) == os.path.realpath(str(d))


def test_gc(home, area, capsys):
    area.main(["--gc"])
    assert "Nothing stored" in capsys.readouterr().out
    area.place(str(request(home)), "ad-hoc", "data")
    area.main(["--gc"])
    assert "ad-hoc/data" in capsys.readouterr().out


def test_git_failure_is_reported(home, area):
    with pytest.raises(SystemExit, match="failed"):
        area.git("--git-dir", "/nonexistent", "gc")


def test_no_arguments_prints_usage(home, area, capsys):
    area.main([])
    assert "usage: claude-area" in capsys.readouterr().out


def test_first_use_adds_a_hidden_anchor_once_titled_by_the_project(home, area):
    area.place(str(request(home, "10-00-00_a")), "contact360")
    area.place(str(request(home, "10-05-00_b")), "contact360")
    folder = os.path.join(area.store(), "anchors", "sessions--contact360")
    assert (home / "t3.log").read_text().splitlines() == ["project add {} --title Contact360".format(folder)]
    assert remote(folder).endswith("/sessions/contact360.git")


def test_first_use_of_a_type_heading_is_titled_project_slash_type(home, area):
    area.place(str(request(home)), "contact360", "data")
    assert "--title Contact360 / Data" in (home / "t3.log").read_text()


def test_anchors_covers_every_heading_in_use(home, area):
    area.ensure_gitdir("ad-hoc/data")
    area.ensure_gitdir("contact360/investigation")
    (home / "t3-fail").write_text("ProjectAlreadyExistsError")
    area.main(["--anchors"])
    assert len((home / "t3.log").read_text().splitlines()) == 2
    assert os.path.exists(os.path.join(area.store(), "anchors", "ad-hoc--data", ".t3-added"))


def test_t3_failure_does_not_stop_it_and_is_retried(home, area, capsys):
    (home / "t3-fail").write_text("server down")
    d = request(home)
    area.place(str(d), "ad-hoc", "data")
    assert remote(d).endswith("/ad-hoc/data.git")
    assert "no T3 heading yet: server down" in capsys.readouterr().err
    (home / "t3-fail").unlink()
    area.place(str(d), "ad-hoc", "data")
    assert len((home / "t3.log").read_text().splitlines()) == 2


def test_t3_missing_is_only_a_warning(home, area, monkeypatch, capsys):
    monkeypatch.setattr(area, "t3_command", lambda: "/nonexistent/t3")
    area.ensure_anchor("ad-hoc/data")
    assert "no T3 heading yet" in capsys.readouterr().err


def test_t3_command_falls_back_to_its_home(home):
    mod = load_script("claude-area")
    assert mod.t3_command().endswith(os.path.join(".t3", "bin", "t3")) or mod.shutil.which("t3")
