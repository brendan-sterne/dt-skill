"""Codec for Doosan `.dt` task files (the Task Editor export of Dr.Dart-Platform).

A `.dt` file is base64 over compact JSON. This module reads and writes that container
byte-for-byte, walks and checks the block tree, keeps the tree's redundant link fields
consistent, and builds new blocks from the Task Editor's own defaults.

Unofficial: the format is undocumented and everything here comes from files exported by
Dr.Dart-Platform 3.7.1 (module 6.0.17, SDK 6) for a virtual M0609. See
references/version-matrix.md for what has and has not been verified. Standard library only.

    import dt_codec as dt

    doc = dt.load("task.dt")
    print(dt.outline(doc))

    doc = dt.new_task("demo")
    dt.add(dt.main(doc), dt.movej([0, 0, 90, 0, 90, 0], radius=5), dt.wait(1.5))
    dt.relink(doc)
    assert not dt.check(doc)
    dt.save(doc, "demo.dt")
"""
from __future__ import annotations

import argparse
import base64
import copy
import datetime
import json
import pathlib
import sys
import uuid
from typing import Any, Iterator

__all__ = [
    "decode", "encode", "load", "save", "walk", "walk_with_context", "find", "main", "outline",
    "relink", "check", "new_task", "make_block", "add", "add_top", "add_elseif", "block_types",
    "posx", "posj",
    "movej", "movel", "movec", "moveb", "line_segment", "arc_segment", "movesx", "movesj",
    "wait", "mwait", "stop", "comment", "custom_code", "popup", "define", "set_digital_output",
    "speed_override", "if_", "repeat", "sub", "call_sub", "thread", "run_thread", "kill_thread",
    "folder",
]

DEFAULTS_PATH = pathlib.Path(__file__).with_name("block_defaults.json")

# Containers and the structural blocks the editor creates with them, in order, at the end of
# the container's `childrens`.
STRUCTURE = {
    "main": ["endmain"],
    "sub": ["endsub"],
    "sub_task": ["endsubtask"],
    "thread": ["endthread"],
    "repeat": ["endrepeat"],
    "if": ["else", "endif"],
}
END_BLOCK = {k: v[-1] for k, v in STRUCTURE.items()}
END_TYPES = set(END_BLOCK.values())
TOP_LEVEL_ONLY = {"main", "sub", "sub_task", "thread"}
SEGMENT_PARENT = {
    "moveBMoveLSegment": "moveb",
    "moveBMoveCSegment": "moveb",
    "movesxSegment": "movesx",
    "movesjSegment": "movesj",
}
SEGMENT_TYPES = set(SEGMENT_PARENT)
DATE_FORMAT = "%Y.%m.%d %H:%M:%S"
_POSE_KEYS = ("x", "y", "z", "a", "b", "c", "j1", "j2", "j3", "j4", "j5", "j6")


# --------------------------------------------------------------------------------------
# Container: base64 over compact JSON
# --------------------------------------------------------------------------------------
def decode(data: bytes | str) -> dict:
    """Decode the contents of a `.dt` file into its JSON document."""
    if isinstance(data, str):
        data = data.encode("ascii")
    try:
        text = base64.b64decode(data.strip(), validate=True)
    except Exception as exc:  # binascii.Error
        raise ValueError(f"not a .dt file: invalid base64 ({exc})") from None
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise ValueError(f"not a .dt file: the base64 payload is not JSON ({exc})") from None
    if not isinstance(doc, dict) or not isinstance(doc.get("data"), dict) \
            or not isinstance(doc["data"].get("taskList"), list):
        raise ValueError("not a .dt task file: expected {application, data: {taskList: [...]}}")
    return doc


def encode(doc: dict) -> bytes:
    """Encode a document as `.dt` bytes, in the editor's own form.

    Compact JSON (no whitespace, non-ASCII kept as UTF-8), then base64 with no line breaks.
    `encode(decode(b)) == b` for every file the editor has exported so far.
    """
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False)
    return base64.b64encode(text.encode("utf-8"))


def load(path) -> dict:
    return decode(pathlib.Path(path).read_bytes())


def save(doc: dict, path) -> None:
    """Write a document. Does not touch the tree: call `relink` first after editing it."""
    pathlib.Path(path).write_bytes(encode(doc))


# --------------------------------------------------------------------------------------
# Tree
# --------------------------------------------------------------------------------------
def _children(block: dict) -> list:
    return block.get("childrens") or []


def walk_with_context(doc: dict) -> Iterator[tuple[dict, int, dict | None]]:
    """Yield (block, depth, parent) in editor order (pre-order)."""
    def rec(block, depth, parent):
        yield block, depth, parent
        for child in _children(block):
            yield from rec(child, depth + 1, block)

    for top in doc["data"]["taskList"]:
        yield from rec(top, 0, None)


def walk(doc: dict) -> Iterator[dict]:
    """Yield every block in editor order."""
    for block, _depth, _parent in walk_with_context(doc):
        yield block


def find(doc: dict, type: str | None = None, **properties) -> list[dict]:
    """Blocks of a type whose `properties` contain the given values."""
    out = []
    for block in walk(doc):
        if type is not None and block.get("type") != type:
            continue
        props = block.get("properties") or {}
        if all(props.get(k) == v for k, v in properties.items()):
            out.append(block)
    return out


def main(doc: dict) -> dict:
    """The Main Sub block."""
    for block in doc["data"]["taskList"]:
        if block.get("type") == "main":
            return block
    raise ValueError("the task has no main block")


def _summary(block: dict) -> str:
    p = block.get("properties") or {}
    t = block.get("type")
    bits = []
    if p.get("annotation"):
        bits.append(str(p["annotation"]))
    for key in ("folderName", "subroutineName", "threadName", "executionName", "taskName",
                "comment", "message", "singleCode", "popupMessage", "variableName", "stopMode"):
        if p.get(key) not in (None, ""):
            bits.append(f"{key}={p[key]}")
    if t in ("if", "elseif") and p.get("value"):
        bits.append(str(p["value"]))
    if t == "wait" and p.get("waitType") == "Wait time":
        bits.append(f"{p.get('time')} s")
    if t == "mwait":
        bits.append(f"{p.get('waitTime')} s")
    if t == "repeat" and p.get("repeatVariable") == "NEW_VARIABLE":
        bits.append(f"{p.get('startValueNew')}..{p.get('endValueNew')} step {p.get('stepValueNew')}")
    if "radius" in p and t != "move_spiral":
        bits.append(f"radius={p['radius']}")
    for key in ("joint", "posx", "posx1", "posx2", "pos"):
        pose = p.get(key)
        if isinstance(pose, dict):
            names = ("j1", "j2", "j3", "j4", "j5", "j6") if key == "joint" else ("x", "y", "z", "a", "b", "c")
            if all(n in pose for n in names):
                bits.append(f"{key}=[{', '.join(format(pose[n], 'g') for n in names)}]")
    if t == "define":
        bits.append(", ".join(f"{v.get('name')}={v.get('value')}" for v in p.get("value") or []))
    if t == "set" and p.get("radioBtnChk") == "speed_override":
        bits.append(f"speed override {p.get('speedOverride')}%")
    if t == "set_signal":
        for item in ((block.get("defaultProperties") or {}).get("digitalData") or {}).get("doItems") or []:
            bits.append(f"Digital_Out[{item.get('gpioIndex', 0) + 1}]={'On' if item.get('signalOn') else 'Off'}")
    if block.get("connectionName"):
        bits.append(f"connectionName={block['connectionName']}")
    if block.get("supress"):
        bits.append("(suppressed)")
    return "  ".join(b for b in bits if b)


def outline(doc: dict) -> str:
    """A readable listing: editor line number, indentation, type, and the main settings."""
    project = doc["data"].get("project") or {}
    lines = [f"{project.get('name', '?')}  ({project.get('model', '?')}, "
             f"module {doc['data'].get('moduleVersion', '?')}, sdk {doc['data'].get('sdkVersion', '?')})"]
    for number, (block, depth, _parent) in enumerate(walk_with_context(doc), start=1):
        summary = _summary(block)
        lines.append(f"{number:4d}  {'  ' * depth}{block.get('type')}" + (f"  {summary}" if summary else ""))
    return "\n".join(lines)


def _set(block: dict, key: str, value: Any) -> bool:
    if key in block and block[key] == value and type(block[key]) is type(value):
        return False
    block[key] = value
    return True


def _set_link(block: dict, key: str, value: str | None) -> bool:
    """previousId / nextId: the editor omits the key at the ends of a sibling list."""
    if value is None:
        if block.get(key) is None:
            return False
        del block[key]
        return True
    return _set(block, key, value)


def relink(doc: dict) -> int:
    """Make the tree's redundant fields agree with `childrens`. Returns the number of changes.

    Sets `id` (when missing or duplicated), `parentId`, `childIds`, `previousId`, `nextId`,
    `path` and `renderIndex`, and renumbers waypoint children ("Segment N" and their labels).
    A no-op on the kitchen-sink exports, where the editor's own values are consistent.
    """
    changes = 0
    seen: set[str] = set()
    for block in walk(doc):
        if not isinstance(block.get("id"), str) or not block["id"] or block["id"] in seen:
            block["id"] = str(uuid.uuid4())
            changes += 1
        seen.add(block["id"])

    counter = 0

    def rec(siblings: list, parent: dict | None, parent_path: str):
        nonlocal changes, counter
        for i, block in enumerate(siblings):
            counter += 1
            path = f"{parent_path}.{i + 1}"
            changes += _set(block, "parentId", parent["id"] if parent else "")
            changes += _set_link(block, "previousId", siblings[i - 1]["id"] if i > 0 else None)
            changes += _set_link(block, "nextId", siblings[i + 1]["id"] if i < len(siblings) - 1 else None)
            changes += _set(block, "path", path)
            changes += _set(block, "renderIndex", counter)
            kids = _children(block)
            changes += _set(block, "childIds", [k["id"] for k in kids])
            n = 0
            for kid in kids:
                if kid.get("type") in SEGMENT_TYPES:
                    n += 1
                    changes += _renumber_segment(kid, n)
            rec(kids, block, path)

    rec(doc["data"]["taskList"], None, "0")
    return changes


def _renumber_segment(block: dict, n: int) -> int:
    changes = _set(block, "name", f"Segment {n}")
    t = block["type"]
    if t == "movesxSegment":
        changes += _set(block, "propertyLabel", f"Move SX - Position {n}")
    elif t == "movesjSegment":
        changes += _set(block, "propertyLabel", f"Move SJ - Position {n}")
    elif t == "moveBMoveLSegment":
        changes += _set(block, "propertySubtitle", f"title_segment {n} : title_move_l")
    elif t == "moveBMoveCSegment":
        changes += _set(block, "propertySubtitle", f"title_segment {n} : title_move_c")
    return changes


def check(doc: dict, links: bool = True) -> list[str]:
    """Problems found in a document, as messages prefixed `error:` or `warning:`.

    Errors are things the Task Editor's own rules forbid (structure and nesting). Warnings
    are unset references, unknown block types and, with `links`, tree link fields that
    disagree with `childrens` (the editor itself exports such files now and then; `relink`
    fixes them).
    """
    problems: list[str] = []
    err = lambda m: problems.append("error: " + m)      # noqa: E731
    warn = lambda m: problems.append("warning: " + m)   # noqa: E731

    tops = doc["data"]["taskList"]
    known = set(block_types())
    ids: dict[str, dict] = {}
    numbered = list(enumerate(walk_with_context(doc), start=1))

    def where(number, block):
        return f"line {number} ({block.get('type')})"

    if sum(1 for b in tops if b.get("type") == "main") != 1:
        err("a task needs exactly one top-level main block")

    ancestors: dict[int, list[dict]] = {}
    for number, (block, depth, parent) in numbered:
        t = block.get("type")
        w = where(number, block)
        chain = (ancestors[id(parent)] + [parent]) if parent is not None else []
        ancestors[id(block)] = chain
        if not isinstance(t, str):
            err(f"line {number}: block has no type")
            continue
        if t not in known:
            warn(f"{w}: block type not seen in any export")
        bid = block.get("id")
        if not bid:
            warn(f"{w}: no id")
        elif bid in ids:
            err(f"{w}: duplicate id {bid}")
        else:
            ids[bid] = block
        if t in TOP_LEVEL_ONLY and parent is not None:
            err(f"{w}: only allowed at the top level, above or below Main Sub")
        if parent is None and t not in TOP_LEVEL_ONLY and t != "folder":
            err(f"{w}: not allowed at the top level")
        if t in ("elseif", "else") and (parent is None or parent.get("type") != "if"):
            err(f"{w}: must be a direct child of an if block")
        if t in END_TYPES and (parent is None or END_BLOCK.get(parent.get("type")) != t):
            err(f"{w}: end block outside its container")
        if t in ("continue", "break") and not any(a.get("type") == "repeat" for a in chain):
            err(f"{w}: must be inside a repeat")
        if t in SEGMENT_TYPES and (parent is None or parent.get("type") != SEGMENT_PARENT[t]):
            err(f"{w}: waypoint outside a {SEGMENT_PARENT[t]} block")

        kids = _children(block)
        kid_types = [k.get("type") for k in kids]
        if t in END_BLOCK:
            end = END_BLOCK[t]
            if kid_types.count(end) != 1 or kid_types[-1] != end:
                err(f"{w}: must have exactly one {end}, as its last child")
        if t == "if":
            tail = [k for k in kid_types if k in ("elseif", "else", "endif")]
            first_tail = next((i for i, k in enumerate(kid_types) if k in ("elseif", "else", "endif")), len(kids))
            if kid_types[first_tail:] != tail:
                err(f"{w}: elseif/else/endif must come after the if-body, with nothing between them")
            if kid_types.count("else") > 1:
                err(f"{w}: more than one else")
            if "else" in tail and "elseif" in tail[tail.index("else"):]:
                err(f"{w}: elseif after else")
        if t in ("moveb", "movesx", "movesj"):
            wrong = [k for k in kid_types if SEGMENT_PARENT.get(k) != t]
            if wrong:
                err(f"{w}: unexpected children {wrong}")

    # Cross-references, which the editor stores by name (and once by id).
    def names(block_type, key):
        return {(b.get("properties") or {}).get(key) for b in walk(doc) if b.get("type") == block_type} - {None, ""}

    subs, threads = names("sub", "subroutineName"), names("thread", "threadName")
    runs, sub_tasks = names("thread_run", "executionName"), names("sub_task", "executionName")
    for number, (block, _depth, _parent) in numbered:
        t, p, w = block.get("type"), block.get("properties") or {}, where(number, block)
        for btype, key, pool, what in (
            ("callsub", "subroutineName", subs, "sub"),
            ("thread_run", "threadName", threads, "thread"),
            ("thread_stop", "executionName", runs, "thread_run execution"),
            ("call_sub_task", "taskName", sub_tasks, "sub_task"),
        ):
            if t == btype:
                if not p.get(key):
                    warn(f"{w}: {key} is not set")
                elif p[key] not in pool:
                    err(f"{w}: {key} {p[key]!r} does not name a {what} in this task")
        if t == "delete_signal":
            target = block.get("commandIdOfConnectionName")
            if not block.get("connectionName"):
                warn(f"{w}: connectionName is not set")
            elif target and (target not in ids or ids[target].get("type") != "add_signal"):
                err(f"{w}: commandIdOfConnectionName does not point at an add_signal block")

    if links:
        probe = copy.deepcopy(doc)
        before = [dict((k, b.get(k)) for k in ("id", "parentId", "previousId", "nextId", "childIds",
                                               "path", "renderIndex", "name")) for b in walk(probe)]
        if relink(probe):
            for number, (old, new) in enumerate(zip(before, walk(probe)), start=1):
                bad = [k for k in old if old[k] != new.get(k)]
                if bad:
                    warn(f"line {number} ({new.get('type')}): {', '.join(bad)} disagree with the tree; run relink")
    return problems


# --------------------------------------------------------------------------------------
# Building
# --------------------------------------------------------------------------------------
_DEFAULTS: dict | None = None


def _defaults() -> dict:
    global _DEFAULTS
    if _DEFAULTS is None:
        _DEFAULTS = json.loads(DEFAULTS_PATH.read_text())
    return _DEFAULTS


def block_types() -> list[str]:
    """Every block type the codec has a default for."""
    return sorted(_defaults()["blocks"])


def _merge(base: Any, patch: Any) -> Any:
    """Dicts merge key by key; anything else replaces."""
    if isinstance(base, dict) and isinstance(patch, dict):
        for key, value in patch.items():
            base[key] = _merge(base.get(key), value)
        return base
    return copy.deepcopy(patch)


def make_block(type: str, properties: dict | None = None, **fields) -> dict:
    """A new block of `type` as the Task Editor creates it, with a fresh id.

    `properties` is merged over the defaults (nested dicts merge, other values replace);
    `fields` are merged over the block's top-level fields (used by the signal blocks, whose
    settings live in `defaultProperties`). Containers come with their structural children
    (`if` with `else` and `endif`, `repeat` with `endrepeat`, ...).
    """
    try:
        block = copy.deepcopy(_defaults()["blocks"][type])
    except KeyError:
        raise ValueError(f"unknown block type {type!r}; known: {', '.join(block_types())}") from None
    block["id"] = str(uuid.uuid4())
    if properties:
        block["properties"] = _merge(block.get("properties") or {}, properties)
        for key, value in block["properties"].items():
            if isinstance(value, dict) and any(k in value for k in _POSE_KEYS):
                # The editor writes the numbers before the pose's bookkeeping keys.
                # A pose that has been filled in also carries an (empty) validation message.
                block["properties"][key] = {**{k: value[k] for k in _POSE_KEYS if k in value},
                                            **{k: v for k, v in value.items() if k not in _POSE_KEYS}}
                if "poseName" in value:
                    block["properties"][key].setdefault("errorSelectedName", "")
    for key, value in fields.items():
        block[key] = _merge(block.get(key), value)
    block["childrens"] = [make_block(t) for t in STRUCTURE.get(type, [])]
    return block


def new_task(name: str, model: str | None = None, file_parameter: str | None = None,
             now: datetime.datetime | None = None) -> dict:
    """An empty task as New File makes it: Before Start folder, Global Variables, Main Sub."""
    d = _defaults()
    doc = copy.deepcopy(d["document"])
    stamp = (now or datetime.datetime.now()).strftime(DATE_FORMAT)
    project = doc["data"]["project"]
    project["name"] = name
    if model:
        project["model"] = model
    if file_parameter:
        project["fileParameter"] = file_parameter
    project["createDate"] = project["updateDate"] = stamp
    before_start = copy.deepcopy(d["beforeStartFolder"])
    before_start["id"] = str(uuid.uuid4())
    before_start["childrens"] = [make_block("global_variables")]
    doc["data"]["taskList"] = [before_start, make_block("main")]
    relink(doc)
    return doc


def _tail_start(container: dict) -> int:
    """Index in `childrens` where the container's structural tail begins."""
    kids = container.setdefault("childrens", [])
    t = container.get("type")
    tail = {"elseif", "else", "endif"} if t == "if" else {END_BLOCK[t]} if t in END_BLOCK else set()
    for i, kid in enumerate(kids):
        if kid.get("type") in tail:
            return i
    return len(kids)


def add(container: dict, *blocks: dict) -> dict:
    """Append blocks to a container's body, before its end block (and before else/elseif).

    Returns the container. Call `relink(doc)` when the tree is finished.
    """
    at = _tail_start(container)
    container["childrens"][at:at] = list(blocks)
    return container


def add_top(doc: dict, *blocks: dict) -> dict:
    """Append top-level blocks (sub, sub_task, thread) after everything else."""
    doc["data"]["taskList"].extend(blocks)
    return doc


def add_elseif(if_block: dict, condition: str, *body: dict) -> dict:
    """Add an Else If branch before the Else. Returns the new elseif block."""
    branch = make_block("elseif", {"value": condition})
    add(branch, *body)
    kids = if_block["childrens"]
    at = next((i for i, k in enumerate(kids) if k.get("type") in ("else", "endif")), len(kids))
    kids.insert(at, branch)
    return branch


# ---- values ---------------------------------------------------------------------------
def posx(x: float, y: float, z: float, a: float, b: float, c: float) -> dict:
    """A task pose in mm and degrees. a, b, c are the UI's RZ, RY, RX."""
    return {"x": x, "y": y, "z": z, "a": a, "b": b, "c": c}


def posj(j1: float, j2: float, j3: float, j4: float, j5: float, j6: float) -> dict:
    """A joint pose in degrees."""
    return {"j1": j1, "j2": j2, "j3": j3, "j4": j4, "j5": j5, "j6": j6}


def _task_pose(pose) -> dict:
    return dict(pose) if isinstance(pose, dict) else posx(*pose)


def _joint_pose(joints) -> dict:
    return dict(joints) if isinstance(joints, dict) else posj(*joints)


def _blend(radius, blending, operating):
    return {"radius": radius, "blendingMode": blending, "operatingMode": operating}


def _local_speed(linear: dict | None) -> dict:
    """Select the Local speed tab with typed values, as the editor stores them."""
    if not linear:
        return {}
    return {"speed": {"tabIndex": 1, "local": {"linear": {
        key: {"valueNumField": value} for key, value in linear.items() if value is not None}}}}


# ---- motion ---------------------------------------------------------------------------
def movej(joints, radius: float = 0, vel: float | None = None, acc: float | None = None,
          blending: str = "duplicate", operating: str = "sync", annotation: str = "") -> dict:
    """Move J to a joint pose. `vel`/`acc` (deg/s, deg/s2) select the Local speed tab."""
    props = {"annotation": annotation, "joint": _joint_pose(joints), **_blend(radius, blending, operating)}
    if vel is not None or acc is not None:
        props.update(_local_speed({"velocity": vel, "acceleration": acc}))
    return make_block("movej", props)


def movel(pose, radius: float = 0, blending: str = "duplicate", operating: str = "sync",
          annotation: str = "") -> dict:
    """Move L to a task pose in the base frame, at the task's global speed."""
    return make_block("movel", {"annotation": annotation, "posx": _task_pose(pose),
                                **_blend(radius, blending, operating)})


def movec(via, end, radius: float = 0, blending: str = "duplicate", operating: str = "sync",
          annotation: str = "") -> dict:
    """Move C through `via` to `end`."""
    return make_block("movec", {"annotation": annotation, "posx1": _task_pose(via), "posx2": _task_pose(end),
                                **_blend(radius, blending, operating)})


def line_segment(pose, radius: float = 0) -> dict:
    """A Move L waypoint for `moveb`."""
    return make_block("moveBMoveLSegment", {"posx": _task_pose(pose), "radius": radius})


def arc_segment(via, end, radius: float = 0) -> dict:
    """A Move C waypoint for `moveb`."""
    return make_block("moveBMoveCSegment", {"posx1": _task_pose(via), "posx2": _task_pose(end), "radius": radius})


def moveb(*segments: dict, annotation: str = "") -> dict:
    """Move B through `line_segment` and `arc_segment` waypoints."""
    block = make_block("moveb", {"annotation": annotation})
    block["childrens"] = list(segments)
    return block


def movesx(*poses, annotation: str = "") -> dict:
    """Move SX: a spline through task poses."""
    block = make_block("movesx", {"annotation": annotation})
    block["childrens"] = [make_block("movesxSegment", {"posx": _task_pose(p)}) for p in poses]
    return block


def movesj(*joint_poses, annotation: str = "") -> dict:
    """Move SJ: a spline through joint poses."""
    block = make_block("movesj", {"annotation": annotation})
    block["childrens"] = [make_block("movesjSegment", {"joint": _joint_pose(j)}) for j in joint_poses]
    return block


def mwait(seconds: float = 0) -> dict:
    """Wait Motion."""
    return make_block("mwait", {"waitTime": seconds})


def stop(mode: str = "QSTOP") -> dict:
    """Stop Motion: QSTOP or SSTOP."""
    if mode not in ("QSTOP", "SSTOP"):
        raise ValueError("stop mode must be QSTOP or SSTOP")
    return make_block("stop", {"stopMode": mode})


# ---- flow -----------------------------------------------------------------------------
def wait(seconds: float) -> dict:
    """Wait for a time."""
    return make_block("wait", {"waitType": "Wait time", "time": seconds})


def if_(condition: str, *body: dict) -> dict:
    """If with a condition as DRL text, e.g. "count > 1". Comes with else and endif."""
    return add(make_block("if", {"value": condition}), *body)


def repeat(count: int, *body: dict, variable: str = "i", start: int = 0, step: int = 1,
           annotation: str = "") -> dict:
    """Repeat with a new loop variable running from `start` to `count` in `step`s."""
    block = make_block("repeat", {"repeatVariable": "NEW_VARIABLE", "variableName": variable,
                                  "startValueNew": start, "endValueNew": count, "stepValueNew": step,
                                  "annotation": annotation})
    return add(block, *body)


def sub(name: str, *body: dict) -> dict:
    """A subroutine (top level: use `add_top`)."""
    return add(make_block("sub", {"subroutineName": name}), *body)


def call_sub(name: str) -> dict:
    return make_block("callsub", {"subroutineName": name})


def thread(name: str, *body: dict, wait_time: float = 0.01) -> dict:
    """A thread (top level: use `add_top`)."""
    return add(make_block("thread", {"threadName": name, "waitTime": wait_time}), *body)


def run_thread(execution: str, thread_name: str, repeat: bool = True) -> dict:
    return make_block("thread_run", {"executionName": execution, "threadName": thread_name,
                                     "isRepeat": "true" if repeat else "false"})


def kill_thread(execution: str) -> dict:
    """Kill Thread, by the Run Thread's execution name."""
    return make_block("thread_stop", {"executionName": execution})


def folder(name: str = "", *body: dict) -> dict:
    return add(make_block("folder", {"folderName": name}), *body)


# ---- I/O and other --------------------------------------------------------------------
def comment(text: str) -> dict:
    """The toolbox's Comment block (type tp_log)."""
    return make_block("tp_log", {"comment": text})


def custom_code(code: str) -> dict:
    """Custom Code holding one line of DRL."""
    if "\n" in code:
        raise ValueError("only single-line custom code is supported (script files were not explored)")
    return make_block("custom_code", {"codeMode": "SINGLE", "singleCode": code})


def popup(message: str, kind: str = "message", annotation: str = "") -> dict:
    """Popup. "message" (0) and "warning" (1) are confirmed in the editor; "alarm" (2) is assumed."""
    kinds = {"message": 0, "warning": 1, "alarm": 2}
    return make_block("tp_popup", {"popupType": kinds[kind], "message": message, "annotation": annotation})


def define(variables: dict[str, Any], annotation: str = "", today: datetime.date | None = None) -> dict:
    """Define plain variables. Values are stored as strings, as the editor does."""
    day = (today or datetime.date.today()).strftime("%Y.%m.%d")
    value = [{"name": name, "type": 1, "value": str(v), "coordinateType": 0, "checked": False,
              "id": f"{name}-{i}", "date": day} for i, (name, v) in enumerate(variables.items())]
    return make_block("define", {"value": value, "annotation": annotation})


def set_digital_output(port: int, on: bool, annotation: str = "") -> dict:
    """Set Signal on controller digital output `port` (1-based, as in Digital_Out[port])."""
    if port < 1:
        raise ValueError("port is 1-based")
    block = make_block("set_signal", {"annotation": annotation})
    item = block["defaultProperties"]["digitalData"]["doItems"][0]
    item["gpioIndex"] = port - 1
    item["signalOn"] = bool(on)
    item["signalOn2"] = not on
    return block


def speed_override(percent: float) -> dict:
    """The Set block with Speed Override selected."""
    return make_block("set", {"radioBtnChk": "speed_override", "speedOverride": percent})


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------
def _read_any(path: str) -> dict:
    """A .dt file, or a decoded .json document."""
    data = pathlib.Path(path).read_bytes()
    if data.lstrip()[:1] == b"{":
        doc = json.loads(data)
        if not isinstance(doc.get("data", {}).get("taskList"), list):
            raise ValueError(f"{path}: JSON, but not a task document")
        return doc
    return decode(data)


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dt_codec", description="Read, check and write Doosan .dt task files.")
    sub_ = parser.add_subparsers(dest="command", required=True)

    p = sub_.add_parser("decode", help="write the JSON inside a .dt file")
    p.add_argument("file")
    p.add_argument("-o", "--output", help="output path (default: stdout)")
    p.add_argument("--compact", action="store_true", help="the exact bytes, not indented")

    p = sub_.add_parser("encode", help="write a .dt file from a JSON document")
    p.add_argument("file")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--relink", action="store_true", help="fix the tree link fields first")
    p.add_argument("--force", action="store_true", help="overwrite the output if it exists")

    p = sub_.add_parser("outline", help="list the blocks of a task")
    p.add_argument("file")

    p = sub_.add_parser("check", help="report structural problems; exit 1 on errors")
    p.add_argument("file")
    p.add_argument("--no-links", action="store_true", help="skip the tree link fields")

    p = sub_.add_parser("relink", help="fix the tree link fields of a .dt file")
    p.add_argument("file")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--force", action="store_true", help="overwrite the output if it exists")

    sub_.add_parser("types", help="list the block types the codec can build")

    args = parser.parse_args(argv)
    try:
        if args.command == "types":
            print("\n".join(block_types()))
            return 0
        doc = _read_any(args.file)
        if args.command in ("encode", "relink") and pathlib.Path(args.output).exists() and not args.force:
            raise ValueError(f"{args.output} exists; write a new file, or pass --force to overwrite")
        if args.command == "decode":
            text = (json.dumps(doc, separators=(",", ":"), ensure_ascii=False) if args.compact
                    else json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
            if args.output:
                pathlib.Path(args.output).write_text(text, encoding="utf-8")
            else:
                sys.stdout.write(text)
        elif args.command == "encode":
            if args.relink:
                relink(doc)
            save(doc, args.output)
        elif args.command == "outline":
            print(outline(doc))
        elif args.command == "check":
            problems = check(doc, links=not args.no_links)
            print("\n".join(problems) if problems else "ok")
            return 1 if any(p.startswith("error:") for p in problems) else 0
        elif args.command == "relink":
            changes = relink(doc)
            save(doc, args.output)
            print(f"{changes} field(s) changed")
    except (OSError, ValueError) as exc:
        print(f"dt_codec: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
