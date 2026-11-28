"""bin/claude-project: the project list, its checks, and a request's project."""

import csv
import json
import subprocess

import pytest

from conftest import load_script


@pytest.fixture
def proj(home):
    conf = home / ".config" / "claude-worksessions" / "config.env"
    log = home / "place.log"
    conf.write_text(conf.read_text() + 'CWS_PLACE_CMD="echo {{dir}} {{project}} {{title}} >> {}"\n'
                    'CWS_PROJECTS="contact360, new-data-sources"\nCWS_TYPES="data access"\n'.format(log))
    mod = load_script("claude-project")
    mod.init(apply=True)
    return mod


def request(home, folder="10-00-00_x", day="06", **meta):
    d = home / "work_sessions" / "2026" / "11" / day / folder
    d.mkdir(parents=True)
    (d / ".session.json").write_text(json.dumps(dict({"name": "x", "ticket": "Other"}, **meta)))
    return d


def meta(d):
    return json.loads((d / ".session.json").read_text())


def slugs(mod):
    return [p["slug"] for p in mod.read()["projects"]]


def test_init_seeds_from_the_config_with_ad_hoc_aliases(proj, capsys):
    reg = proj.read()
    assert slugs(proj) == ["contact360", "new-data-sources", "adhoc-data", "adhoc-access", "unsorted"]
    assert reg["fallback"] == "unsorted"
    by = {p["slug"]: p for p in reg["projects"]}
    assert by["new-data-sources"]["title"] == "New Data Sources" and by["contact360"]["title"] == "Contact360"
    assert by["adhoc-access"]["title"] == "Ad hoc Access" and by["adhoc-access"]["aliases"] == ["ad-hoc/access"]
    with pytest.raises(SystemExit, match="already has 5"):
        proj.init()


def test_init_dry_run_writes_nothing(home, capsys):
    mod = load_script("claude-project")
    mod.init()
    assert "Nothing written" in capsys.readouterr().out and mod.read()["projects"] == []
    mod.show(mod.read())
    assert "No projects yet" in capsys.readouterr().out


@pytest.mark.parametrize("title", ["ab", "1st thing", "x" * 41, "Data!", ""])
def test_add_rejects_bad_shapes(proj, title):
    with pytest.raises(SystemExit, match="3-40 characters"):
        proj.add(title)


@pytest.mark.parametrize("title,clash", [
    ("Contact 360", "Contact360"),            # separators don't count
    ("adhoc datas", "Ad hoc Data"),           # ad hoc spellings and a plural don't count
    ("Ad hoc Accesses", "Ad hoc Access"),     # nor a plural
    ("New Data Source", "New Data Sources"),
    ("Contakt360", "Contact360"),             # a close spelling
])
def test_add_stops_on_a_near_copy(proj, title, clash):
    with pytest.raises(SystemExit, match="did you mean {}".format(clash)):
        proj.add(title)


def test_add_same_slug_is_refused_even_with_force(proj):
    with pytest.raises(SystemExit, match="already Contact360"):
        proj.add("contact360", force=True)
    with pytest.raises(SystemExit, match="already Ad hoc Data"):
        proj.add("ad-hoc data", force=True)


def test_add_force_and_section(proj, capsys):
    assert proj.add("Contact360 Phase 2", force=True) == "contact360-phase-2"
    assert proj.add("Ad hoc Data Issues", section="Issues") == "adhoc-data-issues"
    assert {p["slug"]: p for p in proj.read()["projects"]}["adhoc-data-issues"]["section"] == "Issues"
    with pytest.raises(SystemExit, match="section must be"):
        proj.add("Something Else", section="Misc")


def test_add_respects_the_cap(proj, monkeypatch):
    monkeypatch.setitem(proj.CA.CONFIG, "CWS_PROJECTS_MAX", "5")
    with pytest.raises(SystemExit, match="5 active projects already"):
        proj.add("Brand New")
    monkeypatch.setitem(proj.CA.CONFIG, "CWS_PROJECTS_MAX", "junk")
    assert proj.cap() == 20


def test_rename_keeps_the_slug_and_checks(proj, capsys):
    proj.rename("new-data-sources", "Data Sources Onboarding")
    assert "slug new-data-sources unchanged" in capsys.readouterr().out
    assert {p["slug"]: p["title"] for p in proj.read()["projects"]}["new-data-sources"] == "Data Sources Onboarding"
    with pytest.raises(SystemExit, match="too close to Contact360"):
        proj.rename("adhoc-data", "Contact 360")
    with pytest.raises(SystemExit, match="3-40"):
        proj.rename("adhoc-data", "!")
    with pytest.raises(SystemExit, match="no project 'nope'"):
        proj.rename("nope", "Whatever")


def test_retire(proj, capsys):
    proj.retire("adhoc-access")
    proj.show(proj.read())
    out = capsys.readouterr().out
    assert "retired" in out and "fallback" in out and "4 active" in out
    with pytest.raises(SystemExit, match="fallback project"):
        proj.retire("unsorted")


def test_set_writes_the_project_and_tells_the_app(home, proj, capsys):
    d = request(home, ticket="BTPA-1", front="data")
    proj.main(["set", "contact360", "--dir", str(d)])
    assert meta(d)["project"] == "contact360" and "front" not in meta(d)
    assert "Project: Contact360" in capsys.readouterr().out
    assert (home / "place.log").read_text().split() == [str(d), "contact360", "Contact360"]
    proj.retire("adhoc-access")
    with pytest.raises(SystemExit, match="retired"):
        proj.set_project(str(d), "adhoc-access")


def test_a_failing_app_is_reported_not_fatal(home, proj, monkeypatch, capsys):
    monkeypatch.setitem(proj.CA.CONFIG, "CWS_PLACE_CMD", "exit 3")
    d = request(home)
    proj.set_project(str(d), "contact360")
    assert meta(d)["project"] == "contact360"
    assert "the app didn't take the change" in capsys.readouterr().err


def test_pick_order_hint_ticket_model_fallback(home, proj, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: asked.append(prompt) or "adhoc-access\n")
    a = request(home, "09-00-00_a", ticket="BTPA-1")
    proj.pick(str(a), "new-data-sources")                    # given: nobody asked
    assert meta(a)["project"] == "new-data-sources" and not asked
    b = request(home, "09-05-00_b", ticket="BTPA-1")
    proj.pick(str(b))                                        # the ticket's last project
    assert meta(b)["project"] == "new-data-sources" and not asked
    c = request(home, "09-10-00_c", name="grant access to the SP")
    proj.pick(str(c))                                        # the model, from the active list only
    assert meta(c)["project"] == "adhoc-access"
    assert "adhoc-access: Ad hoc Access" in asked[0] and "unsorted" not in asked[0] and "grant access" in asked[0]
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: "something new")
    d = request(home, "09-15-00_d")
    proj.pick(str(d))                                        # nothing fits: the fallback, and a hint
    assert meta(d)["project"] == "unsorted"
    assert "No project fits; it goes to Unsorted" in capsys.readouterr().out


def test_pick_never_fails(home, proj, monkeypatch):
    def boom(prompt, **kw):
        raise subprocess.SubprocessError("down")
    monkeypatch.setattr(proj.CA, "llm", boom)
    d = request(home)
    proj.pick(str(d))
    assert meta(d)["project"] == "unsorted"


def test_pick_without_a_list_leaves_the_request_alone(home):
    mod = load_script("claude-project")
    d = request(home)
    assert mod.pick(str(d)) is None and "project" not in meta(d)


def test_pick_with_a_broken_fallback(home, proj, monkeypatch):
    reg = proj.read()
    reg["fallback"] = "gone"
    proj.write(reg)
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: "none")
    d = request(home)
    assert proj.pick(str(d)) is None and "project" not in meta(d)


def test_from_model_with_only_the_fallback(home, proj):
    assert proj.from_model({}, {"fallback": "unsorted", "projects": [
        {"slug": "unsorted", "title": "Unsorted", "active": True}]}) == ""


def test_ticket_index_skips_non_tickets_and_retired(home, proj):
    proj.remember("Other", "contact360")
    proj.remember("BTPA-9", "adhoc-access")
    proj.retire("adhoc-access")
    assert proj.from_ticket("BTPA-9", proj.read()) == "" and proj.from_ticket("Other", proj.read()) == ""
    with open(proj.index_path(), "w") as fh:
        fh.write("[]")
    assert proj.from_ticket("BTPA-9", proj.read()) == ""
    proj.remember("BTPA-9", "contact360")                   # a broken index is started again
    assert proj.from_ticket("BTPA-9", proj.read()) == "contact360"


def test_old_ad_hoc_requests_resolve_through_their_alias(home, proj):
    old = {"project": "ad-hoc", "front": "access"}
    assert proj.CA.project_of(old)["slug"] == "adhoc-access"
    assert proj.CA.project_of({"project": "contact360"})["title"] == "Contact360"
    assert proj.CA.project_of({"project": "gone"}) is None and proj.CA.project_of({}) is None
    assert proj.CA.project_of("junk") is None


def test_merge_moves_requests_and_keeps_old_names(home, proj, capsys):
    a = request(home, "09-00-00_a", project="ad-hoc", front="data")
    b = request(home, "09-05-00_b", project="adhoc-data")
    c = request(home, "09-10-00_c", project="contact360")
    proj.merge("adhoc-data", "unsorted")
    assert "2 request(s) from Ad hoc Data to Unsorted" in capsys.readouterr().out and meta(a)["project"] == "ad-hoc"
    proj.main(["merge", "adhoc-data", "unsorted", "--apply"])
    out = capsys.readouterr().out
    assert meta(a)["project"] == meta(b)["project"] == "unsorted" and meta(c)["project"] == "contact360"
    by = {p["slug"]: p for p in proj.read()["projects"]}
    assert by["adhoc-data"]["active"] is False and by["adhoc-data"]["merged_into"] == "unsorted"
    assert set(by["unsorted"]["aliases"]) == {"adhoc-data", "ad-hoc/data"}
    assert proj.CA.project_of({"project": "adhoc-data"})["slug"] == "unsorted"     # an old value still resolves
    proj.set_project(str(c), "adhoc-data")                 # the old name lands where it was merged
    assert meta(c)["project"] == "unsorted"
    log = out.split("claude-project undo ")[1].strip()
    proj.undo(log)
    assert meta(a) == {"name": "x", "ticket": "Other", "project": "ad-hoc", "front": "data"}
    reg = proj.read()
    by = {p["slug"]: p for p in reg["projects"]}
    by["old"] = {"slug": "old", "title": "Old Retired", "aliases": [], "active": False}
    reg["projects"].append(by["old"])
    proj.write(reg)
    with pytest.raises(SystemExit, match="Old Retired is retired"):
        proj.set_project(str(c), "old")
    with pytest.raises(SystemExit, match="the same project"):
        proj.merge("unsorted", "adhoc-data")             # adhoc-data now means unsorted


def test_merge_moves_the_fallback_too(home, proj, capsys):
    proj.merge("unsorted", "adhoc-access", apply=True)
    assert proj.read()["fallback"] == "adhoc-access" and "Merged." in capsys.readouterr().out


def test_backfill_dry_run_then_apply(home, proj, capsys, tmp_path):
    a, b = request(home, "09-00-00_a"), request(home, "09-05-00_b")
    lst = tmp_path / "list.csv"
    with open(lst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["project", "folder"])
        w.writeheader()
        w.writerows([{"project": "contact360", "folder": str(a)}, {"project": "ad-hoc/access", "folder": str(b)},
                     {"project": "contact360", "folder": str(home / "gone")}])
    proj.main(["backfill", str(lst)])
    assert "Nothing changed" in capsys.readouterr().out and "project" not in meta(a)
    proj.backfill(str(lst), apply=True)
    assert meta(a)["project"] == "contact360" and meta(b)["project"] == "adhoc-access"
    assert "Set 2 request(s)" in capsys.readouterr().out


def test_main_lists_and_checks_arguments(home, proj, capsys):
    proj.main([])
    assert "Contact360" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        proj.main(["rename", "x"])
    d = request(home)
    proj.main(["add", "Brand", "New"])
    proj.main(["retire", "brand-new"])
    proj.main(["pick", "--dir", str(d), "--project", "contact360"])
    assert meta(d)["project"] == "contact360"
    proj.main(["rename", "contact360", "Contact", "Three", "Sixty"])
    with pytest.raises(SystemExit, match="not inside a request folder"):
        proj.request_dir(str(home))


def test_broken_files_read_as_empty(home, proj):
    d = request(home)
    (d / ".session.json").write_text("[]")
    assert proj.read_meta(str(d)) == {}
    (home / "work_sessions" / "_config" / "projects.json").write_text('{"projects": "x"}')
    assert proj.read()["projects"] == []
    (home / "work_sessions" / "_config" / "projects.json").write_text("{")
    assert proj.read()["projects"] == []


def test_load_audit_falls_back_to_local_bin(home, monkeypatch):
    mod = load_script("claude-project")
    real = mod.os.path.isfile
    monkeypatch.setattr(mod.os.path, "isfile", lambda p: False if p.endswith("bin/claude-audit") and "local" not in p else real(p))
    with pytest.raises((FileNotFoundError, OSError)):
        mod.load_audit()
