"""Build a small task with the codec.

    python examples/build_demo.py [out.dt]      (default: examples/demo.dt)

The poses are for a Doosan M0609 and were only ever run on the simulator. Do not play this on a
real robot without checking every pose for your own cell.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "doosan-dt-tasks" / "scripts"))

import dt_codec as dt  # noqa: E402

HOME = [0, 0, 90, 0, 90, 0]
ABOVE = (400, 0, 300, 0, 180, 0)
AT = (400, 0, 200, 0, 180, 0)

doc = dt.new_task("codec-demo")
dt.add(
    dt.main(doc),
    dt.comment("Built by dt_codec, not by the Task Editor"),
    dt.define({"cycles": 0}),
    dt.movej(HOME, vel=30, acc=60, annotation="home"),
    dt.repeat(
        3,
        dt.movel(ABOVE, radius=5, annotation="above"),
        dt.movel(AT, annotation="at"),
        dt.call_sub("grip"),
        dt.movel(ABOVE, radius=5, annotation="retreat"),
        variable="n",
    ),
    # After range(0, 3, 1) the loop variable is 2.
    dt.if_("n >= 2", dt.popup("Demo finished")),
)
dt.add_top(doc, dt.sub("grip", dt.set_digital_output(1, True), dt.wait(0.5), dt.set_digital_output(1, False)))

dt.relink(doc)
problems = dt.check(doc)
if problems:
    sys.exit("\n".join(problems))

out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("demo.dt")
dt.save(doc, out)
print(dt.outline(doc))
print(f"\nwrote {out}")
