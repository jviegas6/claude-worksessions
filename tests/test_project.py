"""bin/claude-project and bin/claude-type: the two lists, their checks, and a request's
project and type (its heading, project/type)."""

import csv
import json
import subprocess

import pytest

from conftest import load_script


@pytest.fixture
def proj(home):
    conf = home / ".config" / "claude-worksessions" / "config.env"
    log = home / "place.log"
    conf.write_text(conf.read_text() + 'CWS_PLACE_CMD="echo {{dir}} {{project}} [{{type}}] {{title}} >> {}"\n'
                    'CWS_PROJECTS="contact360, new-data-sources"\nCWS_TYPES="data access investigation"\n'.format(log))
    mod = load_script("claude-project")
    mod.init(apply=True)
    mod.K = mod.TYPE
    mod.init(apply=True)
    mod.K = mod.PROJECT
    return mod


@pytest.fixture
def typ(proj):
    """The same module working on the type list, as claude-type runs it."""
    proj.K = proj.TYPE
    yield proj
    proj.K = proj.PROJECT


def request(home, folder="10-00-00_x", day="06", **meta):
    d = home / "work_sessions" / "2026" / "11" / day / folder
    d.mkdir(parents=True)
    (d / ".session.json").write_text(json.dumps(dict({"name": "x", "ticket": "Other"}, **meta)))
    return d


def meta(d):
    return json.loads((d / ".session.json").read_text())


def slugs(mod, key="projects"):
    return [p["slug"] for p in mod.read()[key]]


def placed(home):
    return (home / "place.log").read_text().splitlines()


def test_init_seeds_both_lists_from_the_config(proj, capsys):
    reg = proj.read()
    assert slugs(proj) == ["contact360", "new-data-sources", "ad-hoc"] and reg["fallback"] == "ad-hoc"
    assert slugs(proj, "types") == ["data", "access", "investigation"] and reg["type_fallback"] == ""
    by = {p["slug"]: p for p in reg["projects"]}
    assert by["new-data-sources"]["title"] == "New Data Sources" and by["ad-hoc"]["title"] == "Ad hoc"
    assert {p["slug"]: p["title"] for p in reg["types"]}["access"] == "Access"
    with pytest.raises(SystemExit, match="already has 3 project"):
        proj.init()


def test_init_dry_run_writes_nothing(home, capsys, monkeypatch):
    mod = load_script("claude-project")
    mod.init()
    assert "Nothing written" in capsys.readouterr().out and mod.read()["projects"] == []
    mod.show(mod.read())
    assert "No projects yet" in capsys.readouterr().out
    mod.K = mod.TYPE
    mod.show(mod.read())
    assert "No types yet: claude-type init" in capsys.readouterr().out
    monkeypatch.delitem(mod.CA.CONFIG, "CWS_TYPES", raising=False)
    assert mod.first_list() == ([], "")


@pytest.mark.parametrize("title", ["ab", "1st thing", "x" * 41, "Data!", ""])
def test_add_rejects_bad_shapes(proj, title):
    with pytest.raises(SystemExit, match="3-40 characters"):
        proj.add(title)


@pytest.mark.parametrize("title,clash", [
    ("Contact 360", "Contact360"),            # separators don't count
    ("adhoc", "Ad hoc"),                      # nor ad hoc spellings
    ("New Data Source", "New Data Sources"),  # nor a plural
    ("Contakt360", "Contact360"),             # a close spelling
])
def test_add_stops_on_a_near_copy(proj, title, clash):
    with pytest.raises(SystemExit, match="did you mean {}".format(clash)):
        proj.add(title)


def test_add_same_slug_is_refused_even_with_force(proj):
    with pytest.raises(SystemExit, match="already Contact360"):
        proj.add("contact360", force=True)


def test_add_force_and_section(proj, capsys):
    assert proj.add("Contact360 Phase 2", force=True) == "contact360-phase-2"
    assert proj.add("Ad hoc Data Issues", section="Issues") == "adhoc-data-issues"
    assert {p["slug"]: p for p in proj.read()["projects"]}["adhoc-data-issues"]["section"] == "Issues"
    with pytest.raises(SystemExit, match="section must be"):
        proj.add("Something Else", section="Misc")


def test_add_respects_the_cap(proj, monkeypatch):
    monkeypatch.setitem(proj.CA.CONFIG, "CWS_PROJECTS_MAX", "3")
    with pytest.raises(SystemExit, match="3 active projects already"):
        proj.add("Brand New")
    monkeypatch.setitem(proj.CA.CONFIG, "CWS_PROJECTS_MAX", "junk")
    assert proj.cap() == 20


def test_types_have_their_own_checks_and_cap(typ, monkeypatch, capsys):
    assert typ.add("Job errors") == "job-errors"
    with pytest.raises(SystemExit, match="claude-type: did you mean Data"):
        typ.add("Datas")
    with pytest.raises(SystemExit, match="a type has no section"):
        typ.add("Networking", section="Issues")
    monkeypatch.setitem(typ.CA.CONFIG, "CWS_TYPES_MAX", "4")
    with pytest.raises(SystemExit, match="4 active types already .CWS_TYPES_MAX."):
        typ.add("Networking")
    monkeypatch.setitem(typ.CA.CONFIG, "CWS_TYPES_MAX", "x")
    assert typ.cap() == 12
    typ.show(typ.read())
    out = capsys.readouterr().out
    assert "section" not in out and "job-errors" in out and "fallback" not in out
    reg = typ.read()
    reg["type_fallback"] = "investigation"                   # one set by hand still holds
    typ.write(reg)
    with pytest.raises(SystemExit, match="fallback type"):
        typ.retire("investigation")
    assert slugs(typ) == ["contact360", "new-data-sources", "ad-hoc"]     # the projects are untouched


def test_rename_keeps_the_slug_and_checks(proj, capsys):
    proj.rename("new-data-sources", "Data Sources Onboarding")
    assert "slug new-data-sources unchanged" in capsys.readouterr().out
    assert {p["slug"]: p["title"] for p in proj.read()["projects"]}["new-data-sources"] == "Data Sources Onboarding"
    with pytest.raises(SystemExit, match="too close to Contact360"):
        proj.rename("ad-hoc", "Contact 360")
    with pytest.raises(SystemExit, match="3-40"):
        proj.rename("ad-hoc", "!")
    with pytest.raises(SystemExit, match="no project 'nope'"):
        proj.rename("nope", "Whatever")


def test_retire(proj, capsys):
    proj.retire("New Data Sources")                          # by its title
    proj.show(proj.read())
    out = capsys.readouterr().out
    assert "retired" in out and "fallback" in out and "2 active" in out
    with pytest.raises(SystemExit, match="fallback project"):
        proj.retire("ad-hoc")


def test_names_are_slugs_titles_or_aliases_in_any_case(proj):
    reg = proj.read()
    assert proj.find(reg, "Ad Hoc")["slug"] == proj.find(reg, "ad hoc")["slug"] == "ad-hoc"
    assert proj.find(reg, "NEW DATA SOURCES")["slug"] == "new-data-sources"
    assert proj.find(reg, "Access", proj.TYPE)["slug"] == "access"
    assert proj.lookup(reg, "") is None and proj.lookup(reg, None) is None
    with pytest.raises(SystemExit, match="claude-type: no type 'nope'. Types: data, access, investigation"):
        proj.find(reg, "nope", proj.TYPE)


def test_set_the_project_then_the_type_moves_the_heading(home, proj, capsys):
    d = request(home, ticket="BTPA-1", project="ad-hoc", front="data")
    proj.main(["set", "Contact360", "--dir", str(d)])
    assert meta(d)["project"] == "contact360" and meta(d)["front"] == "data"
    assert "Project: Contact360 (heading contact360/data)" in capsys.readouterr().out
    load_script("claude-type").main(["set", "access", "--dir", str(d)])
    assert meta(d)["front"] == "access"
    assert "Type: Access (heading contact360/access)" in capsys.readouterr().out
    assert placed(home) == ["{} contact360 [data] Contact360".format(d), "{} contact360 [access] Contact360".format(d)]
    assert proj.remembered("BTPA-1") == {"project": "contact360", "type": "access"}


def test_set_refuses_a_retired_one(home, proj):
    d = request(home)
    proj.retire("new-data-sources")
    with pytest.raises(SystemExit, match="New Data Sources is retired"):
        proj.set_value(str(d), "new-data-sources")


def test_a_request_without_a_project_is_not_placed(home, typ):
    d = request(home)
    typ.set_value(str(d), "data")
    assert meta(d)["front"] == "data" and not (home / "place.log").exists()


def test_a_failing_app_is_reported_not_fatal(home, proj, monkeypatch, capsys):
    monkeypatch.setitem(proj.CA.CONFIG, "CWS_PLACE_CMD", "exit 3")
    d = request(home)
    proj.set_value(str(d), "contact360")
    assert meta(d)["project"] == "contact360"
    assert "the app didn't take the change (exit); the request is still contact360" in capsys.readouterr().err


def test_pick_project_order_hint_ticket_model_fallback(home, proj, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: asked.append(prompt) or "new-data-sources\n")
    a = request(home, "09-00-00_a", ticket="BTPA-1")
    proj.pick(str(a), "Contact360", "data")                  # given: nobody asked
    assert (meta(a)["project"], meta(a)["front"]) == ("contact360", "data") and not asked
    b = request(home, "09-05-00_b", ticket="BTPA-1", front="access")
    proj.pick(str(b))                                        # the ticket's last project; the type asked
    assert (meta(b)["project"], meta(b)["front"]) == ("contact360", "access") and not asked
    assert "Heading: contact360/access" in capsys.readouterr().out
    c = request(home, "09-10-00_c", name="grant access to the SP", front="access")
    proj.pick(str(c))                                        # the model, for the project only
    assert (meta(c)["project"], meta(c)["front"]) == ("new-data-sources", "access")
    assert "contact360: Contact360" in asked[0] and "ad-hoc:" not in asked[0] and "grant access" in asked[0]
    assert "Types" not in asked[0] and "access: Access" not in asked[0]       # never the type
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: "something new")
    d = request(home, "09-15-00_d")
    proj.pick(str(d))                                        # nothing fits: the fallback; no type: told
    assert meta(d)["project"] == "ad-hoc" and "front" not in meta(d)
    out = capsys.readouterr().out
    assert "No project fits, so the fallback" in out and "No type: claude-type set" in out


def test_ask_type(home, typ, capsys):
    d = request(home, ticket="BTPA-1")
    answers = iter(["", "nope", "0", "2"])
    assert typ.ask(str(d), lambda prompt: next(answers)) == "access"   # no default: Enter re-asks
    out = capsys.readouterr().out
    assert "   1  Data" in out and "   3  Investigation" in out and "   +  a new type" in out
    assert out.count("Not one of the types") == 3 and meta(d)["front"] == "access"
    typ.remember("BTPA-1", type="investigation")
    e = request(home, "10-05-00_e", ticket="BTPA-1")
    seen = []
    assert typ.ask(str(e), lambda prompt: seen.append(prompt) or "") == "investigation"
    assert "Type (number, name or +, Enter for Investigation)" in seen[0]
    f = request(home, "10-10-00_f")
    assert typ.ask(str(f), lambda prompt: "data") == "data"             # by name
    g = request(home, "10-15-00_g")
    def eof(prompt):
        raise EOFError
    assert typ.ask(str(g), eof) == "" and "front" not in meta(g)


def test_ask_project_and_add_a_new_one(home, proj, capsys):
    d = request(home)
    answers = iter(["+", "Contact 360", "+", "Data Ingestion Programme"])
    assert proj.ask(str(d), lambda prompt: next(answers)) == "data-ingestion-programme"
    out = capsys.readouterr().out
    assert "   3  Ad hoc" in out and "   +  a new project" in out
    assert "claude-project: did you mean Contact360" in out                  # the checks of add
    assert meta(d)["project"] == "data-ingestion-programme" and "Data Ingestion Programme" in [
        p["title"] for p in proj.read()["projects"]]
    e = request(home, "10-05-00_e", project="ad-hoc")
    proj.pick(str(e))                                                        # pick keeps the answer
    assert meta(e)["project"] == "ad-hoc"
    f = request(home, "10-10-00_f")
    calls = []
    def plus_then_eof(prompt):                       # the input ends while asking for the title
        calls.append(prompt)
        if len(calls) > 1:
            raise EOFError
        return "+"
    assert proj.ask(str(f), plus_then_eof) == "" and "project" not in meta(f)


def test_ask_without_a_list(home, typ):
    reg = typ.read()
    reg["types"] = []
    typ.write(reg)
    assert typ.ask(str(request(home)), lambda prompt: "data") == ""


def test_pick_never_fails(home, proj, monkeypatch):
    def boom(prompt, **kw):
        raise subprocess.SubprocessError("down")
    monkeypatch.setattr(proj.CA, "llm", boom)
    d = request(home)
    proj.pick(str(d))
    assert meta(d)["project"] == "ad-hoc" and "front" not in meta(d)


def test_pick_without_a_list_leaves_the_request_alone(home):
    mod = load_script("claude-project")
    d = request(home)
    assert mod.pick(str(d)) is None and "project" not in meta(d)


def test_pick_without_types_sets_only_the_project(home, proj, monkeypatch, capsys):
    reg = proj.read()
    reg["types"] = []
    proj.write(reg)
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: "contact360")
    d = request(home)
    assert proj.pick(str(d)) == ("contact360", "")
    assert "front" not in meta(d) and placed(home) == ["{} contact360 [] Contact360".format(d)]
    assert "No type" not in capsys.readouterr().out


def test_pick_with_a_broken_fallback(home, proj, monkeypatch):
    reg = proj.read()
    reg["fallback"] = "gone"
    proj.write(reg)
    monkeypatch.setattr(proj.CA, "llm", lambda prompt, **kw: "none")
    d = request(home)
    assert proj.pick(str(d)) == ("", "") and "project" not in meta(d) and "front" not in meta(d)


def test_from_model_with_only_the_fallback(home, proj):
    reg = {"fallback": "ad-hoc", "projects": [{"slug": "ad-hoc", "title": "Ad hoc", "active": True}], "types": []}
    assert proj.from_model({}, reg) == ""


def test_ticket_index_skips_non_tickets_and_retired(home, proj):
    proj.remember("Other", project="contact360")
    proj.remember("BTPA-9", project="new-data-sources")
    proj.retire("new-data-sources")
    reg = proj.read()
    assert proj.from_ticket("BTPA-9", reg, proj.PROJECT) == "" and proj.from_ticket("Other", reg, proj.PROJECT) == ""
    with open(proj.index_path(), "w") as fh:
        fh.write("[]")
    assert proj.from_ticket("BTPA-9", reg, proj.PROJECT) == ""
    proj.remember("BTPA-9", project="contact360")           # a broken index is started again
    assert proj.from_ticket("BTPA-9", reg, proj.PROJECT) == "contact360"
    with open(proj.index_path(), "w") as fh:                # an index from before types: a slug
        json.dump({"BTPA-8": "contact360"}, fh)
    assert proj.remembered("BTPA-8") == {"project": "contact360"}
    proj.remember("BTPA-8", type="data")
    assert proj.remembered("BTPA-8") == {"project": "contact360", "type": "data"}
    with open(proj.index_path(), "w") as fh:
        fh.write("{")
    assert proj.remembered("BTPA-8") == {}


def test_requests_resolve_through_the_core(home, proj):
    CA = proj.CA
    assert CA.project_of({"project": "ad-hoc", "front": "access"})["slug"] == "ad-hoc"
    assert CA.type_of({"project": "ad-hoc", "front": "ACCESS"})["title"] == "Access"
    assert CA.type_of({"front": "gone"}) is None and CA.type_of({}) is None and CA.type_of("junk") is None
    assert CA.project_of({"project": "gone"}) is None and CA.project_of({}) is None
    assert CA.project_of("junk") is None
    # a list from the first 4.0 build: ad-hoc/<type> aliases still resolve
    reg = {"projects": [{"slug": "adhoc-data", "title": "Ad hoc Data", "aliases": ["ad-hoc/data"]}]}
    assert CA.project_of({"project": "ad-hoc", "front": "data"}, reg)["slug"] == "adhoc-data"


def test_kickoff_names_the_project_type_and_task_type(home, proj):
    text = proj.CA.kickoff_prompt("", {"ticket": "BS-1", "project": "contact360", "front": "data",
                                       "task_type": "permissions", "goal": "g"})
    assert "Ticket: BS-1 · Project: Contact360 · Type: Data · Task type: permissions" in text


def test_merge_moves_requests_and_keeps_old_names(home, proj, capsys):
    a = request(home, "09-00-00_a", project="new-data-sources", front="data")
    b = request(home, "09-05-00_b", project="contact360")
    proj.merge("new-data-sources", "ad-hoc")
    assert "1 request(s) from New Data Sources to Ad hoc" in capsys.readouterr().out
    assert meta(a)["project"] == "new-data-sources"
    proj.main(["merge", "new-data-sources", "ad-hoc", "--apply"])
    out = capsys.readouterr().out
    assert meta(a)["project"] == "ad-hoc" and meta(b)["project"] == "contact360"
    by = {p["slug"]: p for p in proj.read()["projects"]}
    assert by["new-data-sources"]["active"] is False and by["new-data-sources"]["merged_into"] == "ad-hoc"
    assert by["ad-hoc"]["aliases"] == ["new-data-sources"]
    assert proj.CA.project_of({"project": "new-data-sources"})["slug"] == "ad-hoc"    # an old value still resolves
    proj.set_value(str(b), "new-data-sources")             # the old name lands where it was merged
    assert meta(b)["project"] == "ad-hoc"
    log = out.split("claude-project undo ")[1].strip()
    proj.undo(log)
    assert meta(a) == {"name": "x", "ticket": "Other", "project": "new-data-sources", "front": "data"}
    reg = proj.read()
    reg["projects"].append({"slug": "old", "title": "Old Retired", "aliases": [], "active": False})
    proj.write(reg)
    with pytest.raises(SystemExit, match="Old Retired is retired"):
        proj.set_value(str(b), "old")
    with pytest.raises(SystemExit, match="the same project"):
        proj.merge("ad-hoc", "new-data-sources")


def test_merge_types_moves_the_fallback_too(home, typ, capsys):
    a = request(home, "09-00-00_a", project="contact360", front="investigation")
    reg = typ.read()
    reg["type_fallback"] = "investigation"
    typ.write(reg)
    typ.merge("investigation", "data", apply=True)
    assert typ.read()["type_fallback"] == "data" and meta(a)["front"] == "data"
    assert "Undo the moves: claude-type undo" in capsys.readouterr().out
    typ.merge("access", "data", apply=True)                 # nothing to move: no log
    assert capsys.readouterr().out.endswith("Merged.\n")


def test_backfill_dry_run_then_apply(home, proj, capsys, tmp_path):
    a, b = request(home, "09-00-00_a"), request(home, "09-05-00_b")
    lst = tmp_path / "list.csv"
    with open(lst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["project", "type", "folder"])
        w.writeheader()
        w.writerows([{"project": "contact360", "type": "data", "folder": str(a)},
                     {"project": "Ad hoc", "type": "access", "folder": str(b)},
                     {"project": "contact360", "type": "data", "folder": str(home / "gone")}])
    proj.main(["backfill", str(lst)])
    assert "Nothing changed" in capsys.readouterr().out and "project" not in meta(a)
    proj.backfill(str(lst), apply=True)
    assert meta(a)["project"] == "contact360" and meta(b)["project"] == "ad-hoc"
    assert "Set 2 request(s). Undo: claude-project undo" in capsys.readouterr().out
    proj.K = proj.TYPE
    proj.backfill(str(lst), apply=True)
    proj.K = proj.PROJECT
    assert meta(a)["front"] == "data" and meta(b)["front"] == "access"


def test_main_lists_and_checks_arguments(home, proj, capsys):
    proj.main([])
    assert "Contact360" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        proj.main(["rename", "x"])
    d = request(home)
    proj.main(["add", "Brand", "New"])
    proj.main(["retire", "brand-new"])
    proj.main(["pick", "--dir", str(d), "--project", "contact360", "--type", "data"])
    assert (meta(d)["project"], meta(d)["front"]) == ("contact360", "data")
    proj.main(["rename", "contact360", "Contact", "Three", "Sixty"])
    with pytest.raises(SystemExit, match="not inside a request folder"):
        proj.request_dir(str(home))
    load_script("claude-type").main([])
    assert "investigation" in capsys.readouterr().out
    e = request(home, "10-30-00_e")
    ct = load_script("claude-type")
    ct.CP.ask.__defaults__ = (lambda prompt: "1",)     # what `claude-type ask` reads from the terminal
    ct.main(["ask", "--dir", str(e)])
    assert meta(e)["front"] == "data"


def test_broken_files_read_as_empty(home, proj):
    d = request(home)
    (d / ".session.json").write_text("[]")
    assert proj.read_meta(str(d)) == {}
    cfg = home / "work_sessions" / "_config" / "projects.json"
    cfg.write_text('{"projects": "x"}')
    assert proj.read()["projects"] == [] and proj.read()["types"] == []
    cfg.write_text('{"projects": [], "types": "x"}')
    assert proj.read()["types"] == []
    cfg.write_text("{")
    assert proj.read()["projects"] == []


def test_load_audit_falls_back_to_local_bin(home, monkeypatch):
    mod = load_script("claude-project")
    real = mod.os.path.isfile
    monkeypatch.setattr(mod.os.path, "isfile", lambda p: False if p.endswith("bin/claude-audit") and "local" not in p else real(p))
    with pytest.raises((FileNotFoundError, OSError)):
        mod.load_audit()


def test_claude_type_falls_back_to_local_bin(home, monkeypatch):
    mod = load_script("claude-type")
    real = mod.os.path.isfile
    monkeypatch.setattr(mod.os.path, "isfile", lambda p: False if p.endswith("bin/claude-project") and "local" not in p else real(p))
    with pytest.raises((FileNotFoundError, OSError)):
        mod.load_project()
