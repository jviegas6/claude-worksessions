"""bin/claude-paseo, the Paseo adapter: a fake paseo CLI that keeps its projects, workspaces and
agents in a JSON file and logs every call."""

import json
import os

import pytest

from conftest import load_script

FAKE = r'''#!/usr/bin/python3
import json, os, sys
state_path, log = os.environ["FAKE_STATE"], os.environ["FAKE_LOG"]
args = [a for a in sys.argv[1:] if a != "--json"]
open(log, "a").write(" ".join(args) + "\n")
try:
    st = json.load(open(state_path))
except Exception:
    st = {"projects": [], "workspaces": [], "agents": [], "n": 0}
def opt(name):
    return args[args.index(name) + 1] if name in args else None
def out(x):
    json.dump(st, open(state_path, "w")); print(json.dumps(x)); sys.exit(0)
if os.environ.get("FAKE_DOWN"):
    print(json.dumps({"error": {"code": "DAEMON_NOT_RUNNING", "message": "down"}})); sys.exit(1)
if os.environ.get("FAKE_ERROR") and args[0] == os.environ["FAKE_ERROR"]:
    print(json.dumps({"error": {"code": "X", "message": "it broke"}})); sys.exit(1)
st["n"] += 1
if args[:2] == ["project", "ls"]:
    out(st["projects"])
if args[:2] == ["project", "create"]:
    p = {"projectId": "prj_%d" % st["n"], "name": os.path.basename(args[2]), "path": args[2]}
    st["projects"].append(p); out(p)
if args[:2] == ["project", "rename"]:
    for p in st["projects"]:
        if p["projectId"] == args[2]:
            p["name"] = args[3]
    out({"ok": True})
if args[:2] == ["workspace", "ls"]:
    out(st["workspaces"])
if args[:2] == ["workspace", "create"]:
    pid = opt("--project")
    name = next((p["name"] for p in st["projects"] if p["projectId"] == pid), os.path.basename(opt("--path")))
    w = {"workspaceId": "wks_%d" % st["n"], "project": name, "name": opt("--title"), "cwd": opt("--path")}
    st["workspaces"].append(w); out(w)
if args[0] == "run":
    st["agents"].append({"workspace": opt("--workspace"), "provider": opt("--provider"), "prompt": args[-1]})
    out({"agentId": "a%d" % st["n"]})
if args[0] == "import":
    st["agents"].append({"imported": args[1], "provider": opt("--provider"), "cwd": opt("--cwd")})
    out({"agentId": "a%d" % st["n"]})
sys.stdout.write("garbage"); sys.exit(2)
'''

PROJECTS = {"version": 1, "fallback": "unsorted", "projects": [
    {"slug": "contact360", "title": "Contact360", "aliases": [], "active": True},
    {"slug": "unsorted", "title": "Unsorted", "aliases": [], "active": True}]}


@pytest.fixture
def pa(home, monkeypatch):
    fake = home / "paseo"
    fake.write_text(FAKE)
    fake.chmod(0o755)
    monkeypatch.setenv("FAKE_STATE", str(home / "paseo-state.json"))
    monkeypatch.setenv("FAKE_LOG", str(home / "paseo.log"))
    conf = home / ".config" / "claude-worksessions" / "config.env"
    conf.write_text(conf.read_text() + 'CWS_PASEO_BIN="{}"\nCWS_PASEO_DIR="{}"\n'.format(fake, home / "share"))
    cfg = home / "work_sessions" / "_config"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "projects.json").write_text(json.dumps(PROJECTS))
    mod = load_script("claude-paseo")
    opened = []
    monkeypatch.setattr(mod, "open_app", lambda: opened.append(True))
    mod.opened = opened
    return mod


def request(home, folder="10-00-00_x", **meta):
    d = home / "work_sessions" / "2026" / "11" / "28" / folder
    d.mkdir(parents=True)
    (d / ".session.json").write_text(json.dumps(dict({"name": "x", "ticket": "BS-1"}, **meta)))
    return d


def state(home):
    return json.loads((home / "paseo-state.json").read_text())


def test_open_makes_the_project_and_workspace_once_and_starts_the_kickoff(home, pa, capsys):
    d = request(home, project="contact360", goal="the report")
    pa.main(["--open", str(d)])
    st = state(home)
    assert [p["name"] for p in st["projects"]] == ["Contact360"]
    assert st["projects"][0]["path"] == os.path.join(str(home / "share"), "paseo", "contact360")
    w = st["workspaces"][0]
    assert (w["project"], w["name"], w["cwd"]) == ("Contact360", "BS-1 · x", os.path.realpath(str(d)))
    assert st["agents"][0]["provider"] == "claude" and "Goal: the report" in st["agents"][0]["prompt"]
    assert "Paseo: workspace BS-1 · x under Contact360" in capsys.readouterr().out and pa.opened
    # again: same project and workspace, no new agent without a prompt
    pa.main(["--open", str(d)])
    st = state(home)
    assert len(st["projects"]) == len(st["workspaces"]) == len(st["agents"]) == 1
    # with a prompt: a new agent in the same workspace, on the configured provider
    pa.CA.CONFIG["CWS_PASEO_PROVIDER"] = "codex/gpt-5.4"
    pa.open_request(str(d), "/weekly-review")
    a = state(home)["agents"][-1]
    assert (a["prompt"], a["provider"], a["workspace"]) == ("/weekly-review", "codex/gpt-5.4", w["workspaceId"])


def test_no_project_goes_to_the_fallback_and_ids_are_remembered(home, pa):
    pa.open_request(str(request(home, "10-00-00_a")))
    pa.open_request(str(request(home, "10-05-00_b", project="gone")))
    st = state(home)
    assert [p["name"] for p in st["projects"]] == ["Unsorted"] and len(st["workspaces"]) == 2
    assert pa.ids() == {"unsorted": st["projects"][0]["projectId"]}


def test_a_lost_id_is_found_again_by_folder_and_a_title_change_follows(home, pa):
    d = request(home, project="contact360")
    pa.open_request(str(d))
    os.remove(os.path.join(str(home / "share"), "paseo", "paseo.json"))
    reg = dict(PROJECTS, projects=[dict(PROJECTS["projects"][0], title="Contact 360 Programme"), PROJECTS["projects"][1]])
    (home / "work_sessions" / "_config" / "projects.json").write_text(json.dumps(reg))
    assert pa.ensure_project(reg["projects"][0]) == state(home)["projects"][0]["projectId"]
    assert state(home)["projects"][0]["name"] == "Contact 360 Programme" and len(state(home)["projects"]) == 1


def test_without_any_project_list_the_workspace_stands_alone(home, pa):
    (home / "work_sessions" / "_config" / "projects.json").unlink()
    pa.open_request(str(request(home)))
    st = state(home)
    assert st["projects"] == [] and st["workspaces"][0]["project"] == "10-00-00_x"


def test_place_reports_a_workspace_it_cannot_move(home, pa, capsys):
    d = request(home, project="unsorted")
    pa.open_request(str(d))
    pa.main(["--place", str(d)])
    assert capsys.readouterr().err == ""
    js = json.loads((d / ".session.json").read_text())
    js["project"] = "contact360"
    (d / ".session.json").write_text(json.dumps(js))
    pa.place(str(d))
    assert "stays under Unsorted (Paseo can't move a workspace); new requests go under Contact360" in capsys.readouterr().err


def test_resume_imports_the_session(home, pa):
    pa.main(["--resume", "abc", "--dir", str(home)])
    assert state(home)["agents"] == [{"imported": "abc", "provider": "claude", "cwd": os.path.realpath(str(home))}]
    assert pa.opened


def test_errors(home, pa, monkeypatch, capsys):
    d = request(home)
    monkeypatch.setenv("FAKE_DOWN", "1")
    with pytest.raises(SystemExit, match="daemon isn't running: paseo daemon start"):
        pa.open_request(str(d))
    monkeypatch.delenv("FAKE_DOWN")
    monkeypatch.setenv("FAKE_ERROR", "workspace")
    with pytest.raises(SystemExit, match="it broke"):
        pa.open_request(str(d))
    monkeypatch.delenv("FAKE_ERROR")
    with pytest.raises(SystemExit, match="paseo nonsense"):
        pa.paseo("nonsense")
    monkeypatch.setitem(pa.CA.CONFIG, "CWS_PASEO_BIN", "/nonexistent/paseo")
    with pytest.raises(SystemExit, match="paseo project"):
        pa.paseo("project", "ls")
    pa.main([])
    assert "usage: claude-paseo" in capsys.readouterr().out


def test_broken_files(home, pa):
    os.makedirs(os.path.join(str(home / "share"), "paseo"))
    with open(os.path.join(str(home / "share"), "paseo", "paseo.json"), "w") as fh:
        fh.write("[]")
    assert pa.ids() == {}
    d = request(home)
    (d / ".session.json").write_text("[]")
    assert pa.meta(str(d)) == {}


def test_paseo_bin_and_open_app(home, monkeypatch):
    mod = load_script("claude-paseo")
    monkeypatch.delitem(mod.CA.CONFIG, "CWS_PASEO_BIN", raising=False)
    monkeypatch.setattr(mod.shutil, "which", lambda n: None)
    assert mod.paseo_bin() == mod.APP_BIN
    calls = []
    monkeypatch.setattr(mod.subprocess, "call", lambda cmd: calls.append(cmd))
    monkeypatch.setattr(mod.sys, "platform", "darwin")
    mod.open_app()
    monkeypatch.setattr(mod.sys, "platform", "linux")
    mod.open_app()
    assert calls == [["open", "-a", "Paseo"]]
