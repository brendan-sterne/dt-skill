---
name: doosan-dt-tasks
description: Inspect, check, edit and generate Doosan Robotics .dt task files, the Task Editor export of Dr.Dart-Platform (unofficial). Reads the base64-JSON format, builds tasks from the editor's own block defaults, and explains how to import and run them on Doosan's simulator.
---

# Doosan `.dt` task files

Unofficial, community-maintained, and based on reverse engineering: Doosan does not document the `.dt`
format and it may change between Dr.Dart-Platform versions. Treat everything here as "observed on the
versions listed in `references/version-matrix.md`", not as a specification.

## Non-negotiable safety rules

A task built or edited here can **move a real robot arm** once someone imports and plays it. Always:

1. **Never overwrite a task.** Write a new `.dt` next to the original, with a new name. The command line
   refuses to overwrite unless told to.
2. **Never run a task for the user on a real robot, and never connect Dr.Dart-Platform to one.** If you are
   driving the app, check the controller address before connecting (the simulator is `127.0.0.1`) and that the
   bottom bar says **Virtual** before pressing Play. Turning the servo on, switching to Auto and pressing Play
   are each things the user asks for explicitly; on a real robot they do them themselves.
3. **Poses are not portable.** A pose that is reachable and clear in one cell is a collision in another. Do not
   invent poses for a real robot: take them from the user, from a task taught on that robot, or leave the move
   untaught and say so.
4. **Check before you hand it over.** Run `check`, read the `outline`, and say plainly what was and was not
   verified. Until the user imports the file, the Task Editor has not seen it.
5. **Simulator first.** A generated task is imported, read in the editor, and played on the simulator before
   it goes near hardware, then run on the robot at low speed with the area clear.
6. If a file looks different from `references/format.md` (not base64 JSON, no `data.taskList`, block types
   `check` does not know, a different `moduleVersion` or `sdkVersion`), stop and tell the user rather than
   guessing. Unknown blocks are preserved on a round trip but their fields are not understood.
7. Do not change robot, safety or network settings in Dr.Dart-Platform as a side effect of working on a task.

## Workflow

1. **Get the file.** In the Task Editor: `...` beside the task name, then **Export**. See
   `references/dr-dart.md`.
2. **Look before editing.** `scripts/dt_codec.py outline task.dt` lists every block with the editor's line
   numbers; `decode` gives the JSON; `check` reports structural problems.
3. **Edit or build with the codec, not by hand.** Load with `dt_codec.load`, change `properties` on the blocks
   you mean to change, or build with `new_task`, `make_block` and the builders. After any change to the tree
   call `relink(doc)`: it recomputes the redundant link fields the editor stores.
4. **Verify.** `check(doc)` must return no `error:` lines. Diff the outline against the original and confirm
   only the intended blocks changed.
5. **Import** the new file in the Task Editor (`...`, **Import**), open it, and confirm every block is shown as
   valid (coloured, not greyed).
6. **Run on the simulator** if one is available (`references/dr-dart.md`), then hand over with the list from
   rule 4.

```python
import dt_codec as dt

doc = dt.new_task("demo")
dt.add(dt.main(doc),
       dt.movej([0, 0, 90, 0, 90, 0], vel=30, acc=60),
       dt.repeat(3, dt.movel((400, 0, 300, 0, 180, 0), radius=5), dt.call_sub("grip")))
dt.add_top(doc, dt.sub("grip", dt.set_digital_output(1, True), dt.wait(0.5)))
dt.relink(doc)
assert not dt.check(doc)
dt.save(doc, "demo.dt")
```

## Key facts (details in `references/`)

- `.dt` = base64 over compact JSON. `data.taskList` is the block tree; children are in `childrens` (spelled
  that way). `encode(decode(file))` is byte-identical.
- Every block carries its full property set, so most of a file is defaults. A block's `type` is the key
  (`movej`, `tp_popup`); `properties` holds its settings; the selector fields (`speed.tabIndex`,
  `set.radioBtnChk`, `wait.waitType`, a signal block's `signalType`) say which part is live.
- Containers hold their end block as their **last child** (`main`/`endmain`, `repeat`/`endrepeat`,
  `sub`/`endsub`). An `if` holds `elseif`, `else` and `endif` as children after its body.
- `sub`, `sub_task` and `thread` are top-level only, after `main`.
- The tree is stored twice: in `childrens`, and in `id`/`parentId`/`previousId`/`nextId`/`childIds`/`path`/
  `renderIndex`. `relink` keeps them consistent. The editor keeps ids on import.
- Units are millimetres, degrees and seconds. A task pose is `x, y, z, a, b, c`, where a, b, c are what the UI
  labels RZ, RY, RX.
- References between blocks are by name (`callsub.subroutineName`, `thread_run.threadName`,
  `thread_stop.executionName`).
- The toolbox's Comment block is `tp_log`. The `set` block is not a digital output (it sets tool, TCP or speed
  override); digital outputs are `set_signal`, whose settings live in block-level `defaultProperties`, not in
  `properties`.
- The four signal blocks, `force`, `compliance`, `sub_task` and several others have no builder: use
  `make_block(type, properties)` with the fields in `references/block-catalog.md`, and import to check.
- Block defaults (`scripts/block_defaults.json`) come from one app version and robot model. For another, rebuild
  them from your own export with `tools/build_defaults.py` in the repository.
- On Apple Silicon the simulator only executes tasks with the container runtime's Rosetta emulation off.

## Files in this skill

- `references/format.md`: container, document structure, fields on every block, tree links, conventions, notes
  for anyone writing a codec.
- `references/block-catalog.md`: every block type, its `type` name and its stored fields, and what was set to
  find them.
- `references/dr-dart.md`: the simulator, connecting, the Task Editor, import and export, running a task,
  driving the app's UI, and the log of an import and run.
- `references/version-matrix.md`: what was verified, on which version, and what was not.
- `scripts/dt_codec.py`: the codec and its command line (`outline`, `check`, `decode`, `encode`, `relink`,
  `types`). Python 3.10+, standard library only.
- `scripts/block_defaults.json`: every block as the Task Editor creates it.
