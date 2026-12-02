import base64
import copy
import datetime
import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "doosan-dt-tasks" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import dt_codec as dt  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
# Files written by the Task Editor itself.
EDITOR_EXPORTS = ["kitchen-sink.dt", "kitchen-sink-defaults.dt", "Task_20261201_212714.dt",
                  "codec-demo-reexported.dt"]
# The same plus a file edited by hand outside the editor.
ALL_FILES = EDITOR_EXPORTS + ["test2-added-block.dt"]

LISTED_TYPES = """move movej movel movec moveb movesx movesj movejx move_spiral move_periodic stop mwait
if elseif else repeat continue break exit wait sub callsub sub_task call_sub_task thread thread_run
thread_stop folder set define tp_popup tp_log tp_get_user_input add_signal get_signal set_signal
delete_signal compliance force weightMeasure wait_manual_guide wait_nudge custom_code""".split()


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "dt_codec.py"), *map(str, args)],
                          capture_output=True, text=True)


def errors(doc, **kw):
    return [p for p in dt.check(doc, **kw) if p.startswith("error:")]


# ---- container --------------------------------------------------------------------------
@pytest.mark.parametrize("name", ALL_FILES)
def test_roundtrip_is_byte_exact(name):
    raw = (FIX / name).read_bytes()
    assert dt.encode(dt.decode(raw)) == raw


def test_decode_accepts_str_and_surrounding_whitespace():
    raw = (FIX / "Task_20261201_212714.dt").read_bytes()
    assert dt.decode(raw.decode("ascii") + "\n") == dt.decode(raw)


@pytest.mark.parametrize("bad", [
    b"not base64 at all!",
    base64.b64encode(b"plain text, not json"),
    base64.b64encode(b'{"application":"task-editor"}'),
    base64.b64encode(b"[1,2,3]"),
])
def test_decode_rejects_other_content(bad):
    with pytest.raises(ValueError):
        dt.decode(bad)


def test_encode_keeps_non_ascii_text():
    doc = dt.new_task("unicode")
    dt.add(dt.main(doc), dt.comment("température 25 °C, 한국어"))
    assert dt.find(dt.decode(dt.encode(doc)), "tp_log")[0]["properties"]["comment"] == "température 25 °C, 한국어"
    assert "°C".encode("utf-8") in base64.b64decode(dt.encode(doc))


# ---- reading ----------------------------------------------------------------------------
def test_kitchen_sink_has_every_listed_type():
    types = {b["type"] for b in dt.walk(dt.load(FIX / "kitchen-sink.dt"))}
    assert not set(LISTED_TYPES) - types
    assert len(list(dt.walk(dt.load(FIX / "kitchen-sink.dt")))) == 60


def test_values_read_from_kitchen_sink():
    doc = dt.load(FIX / "kitchen-sink.dt")
    mj = dt.find(doc, "movej")[0]["properties"]
    assert [mj["joint"][f"j{i}"] for i in range(1, 7)] == [10, 5, 80, 0, 95, 15]
    assert mj["radius"] == 5 and mj["speed"]["tabIndex"] == 1
    assert mj["speed"]["local"]["linear"]["velocity"]["valueNumField"] == 45
    assert dt.find(doc, "movel", blendingMode="override")
    assert dt.find(doc, "callsub", subroutineName="ks_sub")
    assert dt.find(doc, "stop", stopMode="SSTOP")
    out = dt.find(doc, "set_signal")[0]["defaultProperties"]["digitalData"]["doItems"][0]
    assert out["gpioIndex"] == 2 and out["signalOn"] is True
    assert [b["type"] for b in dt.find(doc, "if")[0]["childrens"]] == ["elseif", "else", "endif"]


def test_outline_lists_every_block_with_editor_line_numbers():
    doc = dt.load(FIX / "kitchen-sink.dt")
    lines = dt.outline(doc).splitlines()
    assert lines[0].startswith("kitchen-sink  (M0609")
    assert len(lines) == 61
    for line, block in zip(lines[1:], dt.walk(doc)):
        assert int(line.split()[0]) == block["renderIndex"]
        assert line.split()[1] == block["type"]
    assert any("Digital_Out[3]=On" in line for line in lines)
    assert any("subroutineName=ks_sub" in line for line in lines)


# ---- tree links -------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["kitchen-sink.dt", "kitchen-sink-defaults.dt"])
def test_relink_is_a_noop_on_consistent_editor_exports(name):
    raw = (FIX / name).read_bytes()
    doc = dt.decode(raw)
    assert dt.relink(doc) == 0
    assert dt.encode(doc) == raw


@pytest.mark.parametrize("name", ALL_FILES)
def test_relink_reproduces_the_editors_path_and_line_numbers(name):
    original = dt.load(FIX / name)
    doc = copy.deepcopy(original)
    for block in dt.walk(doc):
        block["path"], block["renderIndex"] = "", -1
    dt.relink(doc)
    for a, b in zip(dt.walk(original), dt.walk(doc)):
        assert (a["path"], a["renderIndex"]) == (b["path"], b["renderIndex"])


def test_relink_repairs_the_inconsistent_editor_export():
    # The editor's own small export has link fields that disagree with its tree.
    doc = dt.load(FIX / "Task_20261201_212714.dt")
    assert any("run relink" in p for p in dt.check(doc))
    assert not errors(doc)
    assert dt.relink(doc) > 0
    assert dt.check(doc) == []
    assert dt.relink(doc) == 0


def test_relink_rebuilds_all_links_from_childrens():
    doc = dt.load(FIX / "kitchen-sink.dt")
    reference = copy.deepcopy(doc)
    for block in dt.walk(doc):
        for key in ("parentId", "previousId", "nextId", "childIds", "path", "renderIndex"):
            block.pop(key, None)
    dt.relink(doc)
    for a, b in zip(dt.walk(reference), dt.walk(doc)):
        for key in ("id", "parentId", "childIds", "path", "renderIndex", "name"):
            assert a[key] == b[key]
        for key in ("previousId", "nextId"):
            assert a.get(key) == b.get(key)


def test_relink_gives_fresh_ids_to_duplicates_and_blanks():
    doc = dt.new_task("ids")
    a, b = dt.wait(1), dt.wait(2)
    b["id"] = a["id"]
    c = dt.wait(3)
    c["id"] = ""
    dt.add(dt.main(doc), a, b, c)
    dt.relink(doc)
    ids = [blk["id"] for blk in dt.walk(doc)]
    assert all(ids) and len(set(ids)) == len(ids)


def test_relink_renumbers_waypoints():
    doc = dt.new_task("segments")
    mb = dt.moveb(dt.arc_segment((1, 2, 3, 0, 180, 0), (4, 5, 6, 0, 180, 0)), dt.line_segment((7, 8, 9, 0, 180, 0)))
    sx = dt.movesx((1, 2, 3, 0, 180, 0), (4, 5, 6, 0, 180, 0))
    dt.add(dt.main(doc), mb, sx)
    dt.relink(doc)
    assert [s["name"] for s in mb["childrens"]] == ["Segment 1", "Segment 2"]
    assert mb["childrens"][0]["propertySubtitle"] == "title_segment 1 : title_move_c"
    assert mb["childrens"][1]["propertySubtitle"] == "title_segment 2 : title_move_l"
    assert [s["propertyLabel"] for s in sx["childrens"]] == ["Move SX - Position 1", "Move SX - Position 2"]


# ---- checking ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", ALL_FILES)
def test_real_files_have_no_errors(name):
    assert errors(dt.load(FIX / name)) == []


def test_kitchen_sink_warnings_are_the_known_unset_reference():
    assert dt.check(dt.load(FIX / "kitchen-sink.dt")) == ["warning: line 50 (call_sub_task): taskName is not set"]


def test_check_catches_structural_mistakes():
    def broken(mutate):
        doc = dt.new_task("broken")
        dt.add_top(doc, dt.sub("s"))
        mutate(doc)
        dt.relink(doc)
        return " | ".join(errors(doc))

    assert "exactly one endmain" in broken(lambda d: dt.main(d)["childrens"].pop())
    assert "only allowed at the top level" in broken(lambda d: dt.add(dt.main(d), dt.sub("inner")))
    assert "not allowed at the top level" in broken(lambda d: dt.add_top(d, dt.wait(1)))
    assert "must be inside a repeat" in broken(lambda d: dt.add(dt.main(d), dt.make_block("break")))
    assert "direct child of an if" in broken(lambda d: dt.add(dt.main(d), dt.make_block("else")))
    assert "does not name a sub" in broken(lambda d: dt.add(dt.main(d), dt.call_sub("nope")))
    assert "does not name a thread" in broken(lambda d: dt.add(dt.main(d), dt.run_thread("r", "nope")))
    assert "exactly one top-level main" in broken(lambda d: d["data"]["taskList"].append(dt.make_block("main")))
    assert "waypoint outside" in broken(lambda d: dt.add(dt.main(d), dt.line_segment((0, 0, 0, 0, 0, 0))))

    def else_first(d):
        block = dt.if_("x > 0")
        dt.add_elseif(block, "x < 0")
        kids = block["childrens"]
        kids[0], kids[1] = kids[1], kids[0]
        dt.add(dt.main(d), block)
    assert "elseif after else" in broken(else_first)
    assert broken(lambda d: None) == ""


def test_check_warns_on_unknown_types_but_keeps_them():
    doc = dt.new_task("future")
    block = dt.wait(1)
    block["type"] = "some_new_block"
    dt.add(dt.main(doc), block)
    dt.relink(doc)
    assert dt.check(doc) == ["warning: line 4 (some_new_block): block type not seen in any export"]
    assert dt.find(dt.decode(dt.encode(doc)), "some_new_block")


# ---- building ---------------------------------------------------------------------------
def test_every_default_is_what_the_editor_writes():
    """A block made from defaults equals the editor's untouched block, apart from identity."""
    volatile = ("id", "parentId", "previousId", "nextId", "childIds", "childrens", "path", "renderIndex")
    seen = set()
    for block in dt.walk(dt.load(FIX / "kitchen-sink-defaults.dt")):
        if block["type"] in seen or block["type"] == "folder":
            continue
        seen.add(block["type"])
        made = dt.make_block(block["type"])
        assert {k: v for k, v in made.items() if k not in volatile} == \
               {k: v for k, v in block.items() if k not in volatile}, block["type"]
        assert list(made) == [k for k in block if k in made] or set(made) >= set(block) - {"previousId", "nextId"}
    assert set(LISTED_TYPES) <= seen | {"folder"}


def test_block_types_cover_everything_in_the_exports():
    types = set(dt.block_types())
    for name in ALL_FILES:
        assert {b["type"] for b in dt.walk(dt.load(FIX / name))} <= types
    assert len(types) == 55


def test_new_task_matches_the_editors_empty_task():
    doc = dt.new_task("fresh", now=datetime.datetime(2026, 12, 1, 9, 30, 0))
    assert [(b["type"], d) for b, d, _ in dt.walk_with_context(doc)] == [
        ("folder", 0), ("global_variables", 1), ("main", 0), ("endmain", 1)]
    assert doc["data"]["taskList"][0]["properties"] == {"folderName": "Before Start"}
    assert doc["data"]["project"]["name"] == "fresh"
    assert doc["data"]["project"]["createDate"] == "2026.12.01 09:30:00"
    assert doc["application"] == "task-editor"
    assert dt.check(doc) == []
    assert dt.new_task("a")["data"]["taskList"][1]["id"] != dt.new_task("b")["data"]["taskList"][1]["id"]


def test_containers_come_with_their_structure_and_add_respects_it():
    block = dt.if_("x > 0", dt.wait(1))
    assert [k["type"] for k in block["childrens"]] == ["wait", "else", "endif"]
    dt.add_elseif(block, "x < 0", dt.wait(2))
    dt.add(block, dt.wait(3))
    assert [k["type"] for k in block["childrens"]] == ["wait", "wait", "elseif", "else", "endif"]
    assert [k["type"] for k in block["childrens"][2]["childrens"]] == ["wait"]
    loop = dt.repeat(5, dt.make_block("continue"), variable="n")
    assert [k["type"] for k in loop["childrens"]] == ["continue", "endrepeat"]
    assert loop["properties"]["variableName"] == "n" and loop["properties"]["endValueNew"] == 5


def test_make_block_merges_properties_and_does_not_share_state():
    a = dt.make_block("movej", {"speed": {"local": {"linear": {"velocity": {"valueNumField": 12}}}}})
    b = dt.make_block("movej")
    velocity = a["properties"]["speed"]["local"]["linear"]["velocity"]
    assert velocity["valueNumField"] == 12 and "valueSelect" in velocity
    assert b["properties"]["speed"]["local"]["linear"]["velocity"]["valueNumField"] == 60
    assert a["id"] != b["id"]
    with pytest.raises(ValueError):
        dt.make_block("no_such_block")


def test_builders_store_values_where_the_editor_does():
    """Each builder, compared field by field with the block the editor exported."""
    ks = dt.load(FIX / "kitchen-sink.dt")

    def same(made, type_, index=0, ignore=()):
        ref = dt.find(ks, type_)[index]
        skip = ("id", "parentId", "previousId", "nextId", "childIds", "childrens", "path", "renderIndex",
                "isError", "commandIdOfConnectionName", *ignore)
        assert {k: v for k, v in made.items() if k not in skip} == {k: v for k, v in ref.items() if k not in skip}
        return ref

    same(dt.movej([10, 5, 80, 0, 95, 15], radius=5, vel=45, acc=80, annotation="ks movej"), "movej")
    same(dt.movel((400, 50, 300, 0, 180, 0), radius=5, blending="override", annotation="ks movel"), "movel")
    same(dt.movec((410, 30, 300, 0, 180, 0), (380, 60, 300, 0, 180, 0), annotation="ks movec"), "movec")
    same(dt.mwait(1.5), "mwait")
    same(dt.stop("SSTOP"), "stop")
    same(dt.wait(2.5), "wait")
    same(dt.comment("kitchen-sink comment text"), "tp_log")
    same(dt.custom_code("# kitchen-sink custom code"), "custom_code")
    same(dt.popup("kitchen-sink popup message", "warning", annotation="ks popup"), "tp_popup")
    same(dt.define({"ks_count": 3}, annotation="ks define", today=datetime.date(2026, 12, 1)), "define")
    same(dt.set_digital_output(3, True, annotation="ks set_signal"), "set_signal", ignore=("errors",))
    same(dt.speed_override(75), "set")
    same(dt.call_sub("ks_sub"), "callsub")
    same(dt.sub("ks_sub"), "sub")
    same(dt.thread("ks_thread", wait_time=0.05), "thread")
    same(dt.run_thread("ks_run", "ks_thread", repeat=False), "thread_run")
    same(dt.kill_thread("ks_run"), "thread_stop")
    same(dt.if_("ks_count > 1"), "if")
    same(dt.repeat(5, variable="ks_i", annotation="ks repeat"), "repeat")

    # Containers with waypoints: compare the children too.
    doc = dt.new_task("waypoints")
    mb = dt.moveb(dt.line_segment((400, 0, 300, 0, 180, 0), radius=5),
                  dt.arc_segment((420, 30, 300, 0, 180, 0), (400, 60, 300, 0, 180, 0), radius=10),
                  annotation="ks moveb")
    sj = dt.movesj([0, 10, 80, 0, 90, 0], [15, 20, 70, 5, 85, 10], [30, 10, 80, 0, 90, 20], annotation="ks movesj")
    sx = dt.movesx((380, -60, 320, 0, 180, 0), (400, -20, 340, 0, 180, 0), (420, 20, 320, 0, 180, 0))
    dt.add(dt.main(doc), mb, sj, sx)
    dt.relink(doc)
    for made, type_ in ((mb, "moveb"), (sj, "movesj"), (sx, "movesx")):
        ref = same(made, type_)
        assert len(made["childrens"]) == len(ref["childrens"])
        for m, r in zip(made["childrens"], ref["childrens"]):
            for key in ("type", "name", "properties", "propertyLabel", "propertySubtitle"):
                assert m.get(key) == r.get(key), (type_, key)


def test_a_built_task_is_valid_and_survives_a_roundtrip():
    doc = dt.new_task("demo")
    dt.add(dt.main(doc),
           dt.define({"count": 0}),
           dt.set_digital_output(1, True),
           dt.movej([0, 0, 90, 0, 90, 0], vel=30, acc=60),
           dt.repeat(3, dt.movel((400, 0, 300, 0, 180, 0), radius=5), dt.call_sub("pick"), variable="n"),
           dt.if_("count > 2", dt.popup("done")),
           dt.run_thread("watch_run", "watch"),
           dt.kill_thread("watch_run"))
    dt.add_top(doc, dt.sub("pick", dt.wait(0.5), dt.set_digital_output(1, False)),
               dt.thread("watch", dt.comment("watching")))
    dt.relink(doc)
    assert dt.check(doc) == []
    again = dt.decode(dt.encode(doc))
    assert again == doc
    assert dt.relink(again) == 0
    assert [b["type"] for b in again["data"]["taskList"]] == ["folder", "main", "sub", "thread"]
    assert [b["renderIndex"] for b in dt.walk(again)] == list(range(1, len(list(dt.walk(again))) + 1))


def test_builder_argument_checks():
    with pytest.raises(ValueError):
        dt.stop("HALT")
    with pytest.raises(ValueError):
        dt.set_digital_output(0, True)
    with pytest.raises(ValueError):
        dt.custom_code("a = 1\nb = 2")
    with pytest.raises(TypeError):
        dt.movej([1, 2, 3])


# ---- accepted by the Task Editor -----------------------------------------------------------
def test_the_editor_reexports_a_codec_built_task_almost_unchanged():
    """codec-demo.dt was built by examples/build_demo.py, imported into the Task Editor
    (Dr.Dart-Platform 3.7.1, simulator) and exported again as codec-demo-reexported.dt."""
    built = dt.load(FIX / "codec-demo.dt")
    back = dt.load(FIX / "codec-demo-reexported.dt")
    assert dt.check(back) == [] and dt.relink(copy.deepcopy(back)) == 0

    # The editor stamped its own dates and dropped two unused Repeat fields. Nothing else changed:
    # every id, link, path, line number and value is as the codec wrote it.
    for key in ("createDate", "updateDate"):
        assert built["data"]["project"][key] != back["data"]["project"][key]
        built["data"]["project"][key] = back["data"]["project"][key]
    loop = dt.find(built, "repeat")[0]["properties"]
    assert loop.pop("isCustomIndexNew") is False and loop.pop("customIndexNew") == ""
    assert built == back


# ---- command line -----------------------------------------------------------------------
def test_cli_decode_encode_roundtrip(tmp_path):
    src = FIX / "kitchen-sink.dt"
    assert run("decode", src, "-o", tmp_path / "ks.json").returncode == 0
    assert json.loads((tmp_path / "ks.json").read_text())["data"]["project"]["name"] == "kitchen-sink"
    assert run("encode", tmp_path / "ks.json", "-o", tmp_path / "ks.dt").returncode == 0
    assert (tmp_path / "ks.dt").read_bytes() == src.read_bytes()
    compact = run("decode", src, "--compact")
    assert compact.stdout.encode() == base64.b64decode(src.read_bytes())


def test_cli_outline_check_relink_types(tmp_path):
    out = run("outline", FIX / "kitchen-sink.dt")
    assert out.returncode == 0 and "movej" in out.stdout and len(out.stdout.splitlines()) == 61

    ok = run("check", FIX / "kitchen-sink.dt")
    assert ok.returncode == 0 and "taskName is not set" in ok.stdout

    doc = dt.new_task("bad")
    dt.add(dt.main(doc), dt.call_sub("missing"))
    dt.relink(doc)
    dt.save(doc, tmp_path / "bad.dt")
    bad = run("check", tmp_path / "bad.dt")
    assert bad.returncode == 1 and "error:" in bad.stdout

    fixed = run("relink", FIX / "Task_20261201_212714.dt", "-o", tmp_path / "fixed.dt")
    assert fixed.returncode == 0 and "changed" in fixed.stdout
    assert run("check", tmp_path / "fixed.dt").stdout.strip() == "ok"

    assert "movej" in run("types").stdout.split()


def test_cli_reports_bad_input(tmp_path):
    (tmp_path / "junk.dt").write_text("this is not a task file")
    result = run("outline", tmp_path / "junk.dt")
    assert result.returncode == 2 and "not a .dt file" in result.stderr
    assert run("outline", tmp_path / "missing.dt").returncode == 2


def test_block_defaults_are_reproducible_from_the_fixtures(tmp_path):
    out = tmp_path / "block_defaults.json"
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "build_defaults.py"), "--out", str(out)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(out.read_text()) == json.loads((SCRIPTS / "block_defaults.json").read_text())


def test_example_builds_a_valid_task(tmp_path):
    out = tmp_path / "demo.dt"
    result = subprocess.run([sys.executable, str(ROOT / "examples" / "build_demo.py"), str(out)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    doc = dt.load(out)
    assert dt.check(doc) == [] and len(list(dt.walk(doc))) == 22


def test_cli_refuses_to_overwrite_without_force(tmp_path):
    out = tmp_path / "out.dt"
    assert run("relink", FIX / "kitchen-sink.dt", "-o", out).returncode == 0
    again = run("relink", FIX / "kitchen-sink.dt", "-o", out)
    assert again.returncode == 2 and "exists" in again.stderr
    assert run("relink", FIX / "kitchen-sink.dt", "-o", out, "--force").returncode == 0
