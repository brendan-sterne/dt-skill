"""Regenerate block_defaults.json from Task Editor exports.

Sources (both exported by Dr.Dart-Platform 3.7.1, virtual M0609):
  tests/fixtures/kitchen-sink-defaults.dt   every toolbox block added once, nothing edited
  tests/fixtures/kitchen-sink.dt            the same task with values set and waypoints added

Run:  python tools/build_defaults.py
To capture another app version or robot model, build the two tasks there, export them, and pass
--defaults and --configured (see references/dr-dart.md, "Method").
"""
import copy
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "doosan-dt-tasks" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import dt_codec  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
POSE_KEYS = ("x", "y", "z", "a", "b", "c", "j1", "j2", "j3", "j4", "j5", "j6")


def strip(block):
    """A block as a template: no identity, no links, no children."""
    b = copy.deepcopy(block)
    b["id"] = ""
    b["parentId"] = ""
    b.pop("previousId", None)
    b.pop("nextId", None)
    b["childIds"] = []
    b["childrens"] = []
    b["path"] = ""
    b["renderIndex"] = 0
    return b


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--defaults", default=FIX / "kitchen-sink-defaults.dt",
                    help="export with every toolbox block added once and nothing edited")
    ap.add_argument("--configured", default=FIX / "kitchen-sink.dt",
                    help="export that also has Move B / Move SX / Move SJ waypoints")
    ap.add_argument("--out", default=SCRIPTS / "block_defaults.json")
    args = ap.parse_args()
    defaults = dt_codec.load(args.defaults)
    configured = dt_codec.load(args.configured)

    blocks = {}
    for node in dt_codec.walk(defaults):
        blocks.setdefault(node["type"], strip(node))

    # Waypoint children exist only in the configured export: blank their poses and radius.
    for node in dt_codec.walk(configured):
        if node["type"] in dt_codec.SEGMENT_TYPES and node["type"] not in blocks:
            b = strip(node)
            for value in b["properties"].values():
                if isinstance(value, dict):
                    for key in POSE_KEYS:
                        value.pop(key, None)
            if "radius" in b["properties"]:
                b["properties"]["radius"] = 0
            blocks[node["type"]] = b

    # The first folder of a new task is the "Before Start" folder; a folder added from the
    # toolbox has an empty name. Keep the toolbox one as the template.
    folders = [n for n in dt_codec.walk(defaults) if n["type"] == "folder"]
    blocks["folder"] = strip(folders[-1])
    before_start = strip(folders[0])

    data = defaults["data"]
    out = {
        "source": {
            "app": "Dr.Dart-Platform 3.7.1",
            "model": data["project"]["model"],
            "moduleVersion": data["moduleVersion"],
            "sdkVersion": data["sdkVersion"],
        },
        "document": {
            "application": defaults["application"],
            "data": {k: (copy.deepcopy(v) if k != "taskList" else []) for k, v in data.items()},
        },
        "beforeStartFolder": before_start,
        "blocks": dict(sorted(blocks.items())),
    }
    path = pathlib.Path(args.out)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {path} ({len(blocks)} block types)")


if __name__ == "__main__":
    main()
