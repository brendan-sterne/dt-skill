# The `.dt` task file format

Observed on the versions in `version-matrix.md`; not a specification. Items marked **unverified** were not tested.

## Format
- A `.dt` is **base64-encoded JSON**: compact UTF-8 JSON with no whitespace, base64 with no line breaks. Decode with `base64 --decode -i task.dt -o task.json` (macOS).
- Sizes: the kitchen-sink task (60 blocks) is 109,576 bytes as `.dt` and 82,181 bytes as JSON. A seven-block task is about 12 KB. Most of the size is per-block defaults: every block carries its full property set whether or not anything was changed.
- The Task Editor's file menu has **Export** (writes a `.dt` through a normal file dialog) and **Import**. Import accepts a `.dt` built outside the editor: on 2026-12-01 a 22-block task written by `scripts/dt_codec.py` was imported, opened with every block valid, and exported again with only its dates and two unused Repeat fields changed (see "Notes for a codec").
- Whether the task as stored on the controller (Save, Save as) has the same shape as the export is **unverified**.

## Structure
```
{
  "application": "task-editor",
  "data": {
    "project": { "name", "model", "fileParameter", "createDate", "updateDate", "systemVariable" },
    "taskList": [ ...top-level blocks... ],
    "userCommands": [],
    "moduleVersion": "6.0.17",
    "sdkVersion": "6",
    "systemVariableByProject": [],
    "monitoringVarList": [],
    "migratedByDartBridge": false
  }
}
```
- `project.name` is the task name; `model` is the robot model (`M0609`); `fileParameter` names the robot parameter file in use (`robot-param-01`); dates are `YYYY.MM.DD HH:MM:SS` local time; `systemVariable` is a JSON string (`"[]"`), not an array.
- `taskList` is the block tree. Children are in **`childrens`** (spelled that way).
- Top-level order in a new task: `folder` ("Before Start", holding `global_variables`), `main`, then any `sub`, `sub_task` and `thread` blocks. Sub, Sub Task and Thread can only be top-level; the editor refuses them inside Main Sub.

### Fields on every block
| Field | Notes |
|---|---|
| `type` | the block type (the codec key), for example `movej` |
| `name` | the UI label, for example `Move J`. Waypoint children are named `Segment 1`, `Segment 2`, ... |
| `groupType`, `color` | toolbox group and its colour: `moveCommand` `#E87C2E`, `flowControlCommand` and `folderCommand` `#678FBA`, `signalCommand` and `otherCommand` `#0D4E95`, `forceControlCommand` `#F14C4C`, `advancedCommand` `#9747FF`, `main` `#4D5664` |
| `properties` | the block's settings (see the tables below). `null` on the `end*` blocks, `{}` on blocks with no settings |
| `propertyType` | which property panel the editor shows: `PARAMETERS`, `VARIABLE` (define, global_variables), `CODE EDITOR` (custom_code), `EMPTY`, or empty on `end*` blocks |
| `annotation` | block-level copy, empty in every block seen; the annotation a user types is stored in `properties.annotation` |
| `id`, `parentId`, `previousId`, `nextId`, `childIds` | UUIDs linking the tree a second time. Top-level blocks have `parentId: ""`. `childIds` lists the ids of `childrens` in order. The first sibling has no `previousId` key and the last no `nextId` key (absent, occasionally `null`). The top-level blocks are chained the same way (the folder's `nextId` is `main`) |
| `path` | dotted position, 1-based under a `0` root: `0.2` is `main`, `0.2.2` its second child |
| `renderIndex` | the line number shown in the editor, counted over the whole flattened tree |
| `index` | meaning not worked out. In the kitchen-sink export it was `2` on 40 blocks (including every direct child of `main` and the `sub`), `3` on the `sub_task`, `4` on the `thread`, and absent on 18 (the first folder, `main`, and the `end*` and waypoint blocks among them) |
| `supress`, `skipPoint`, `breakPoint`, `checked`, `isBookmarked`, `isError`, `elapseTime`, `unsupported`, `enableHighlight`, `isShowParameterList`, `canDrop`, `canAddMoreProperty` | editor state. `supress` is spelled that way. `isError` is `false` or absent |
| `urlManual` | a link to the block's page in Doosan's online programming manual |

Extra fields on some blocks: `isExpanded` on containers; `isMainLevel: true` on `main`, `sub`, `sub_task`, `thread`; `isEndCommand: true` on `endmain`; `addChildToEnd: true` on `moveb`, `movesx`, `movesj`; `propertyLabel` (and `propertySubtitle` for Move B) on waypoint children; `generateCommandNameOnly: true` on `continue` and `break`; `disabled` on many.

### Containers and their end blocks
The `end*` block is a **child** of its container, as the last entry of `childrens`, not a sibling after it.

| Container | Children |
|---|---|
| `main` | the program, then `endmain` |
| `sub`, `sub_task`, `thread` | body, then `endsub`, `endsubtask`, `endthread` |
| `repeat` | body, then `endrepeat` |
| `if` | **`elseif`, `else` and `endif` are all children of `if`**, in that order after the if-body. Adding an If in the editor creates `if`, `else` and `endif` together |
| `folder` | its contents; no end block |
| `moveb` | `moveBMoveLSegment` and `moveBMoveCSegment` children, one per waypoint |
| `movesx`, `movesj` | `movesxSegment`, `movesjSegment` children, one per waypoint |

## Conventions inside `properties`
- **Units** are the UI's: millimetres, degrees, seconds, mm/s, deg/s.
- **Task pose** (`posx`, `posx1`, `posx2`, `pos`): `{x, y, z, a, b, c, poseName, isSystemVar, orientationType, errorSelectedName}`. `a`, `b`, `c` are the fields the UI labels RZ, RY, RX, in that order. `poseName: "default"` means typed values rather than a pose variable.
- **Joint pose** (`joint`): `{j1..j6, poseName, isSystemVar, errorSelectedName}` in degrees. An unset pose has only the three bookkeeping keys and no `j1..j6` or `x..c`.
- **`coordinates: 0`** is Base. **`positionChk`** is `"absolute"` or `"relative"` (relative not exercised).
- **Speed** (`speed`, or `speedMoveJ`/`speedMoveL` on the generic `move`): `{tabIndex, global, local, seperate, tabTime}` (`seperate` spelled that way, joint moves only). `tabIndex` is the selected tab: `0` Global, `1` Local (Separate and Time presumably `2` and `3`, **unverified**). `global` and `local` hold `linear` (and `rotational` for task-space moves), each with `velocity` and `acceleration` as `{valueSelect, valueNumField}`: `valueNumField` is the typed number, `valueSelect` a variable reference (`name: "default"` when none). `seperate` is `{j1..j6: {velocity, acceleration}}`; `tabTime` is `{time}`. All four tabs are stored whichever is selected.
- **Blending**: `radius` (mm), `blendingMode` `"duplicate"` or `"override"`, `operatingMode` `"sync"` or `"async"`.
- Some values are DRL constants as strings (`DR_AXIS_X`, `DR_SPIRAL_OUTWARD`, `DR_MVS_VEL_NONE`); some numbers and booleans are stored as strings (Modbus port and address, `thread_run.isRepeat: "false"`, a defined variable's value).
- `errorSelectedName`, `errorMsg`, `errors`, `errorCoordinate` hold the editor's validation messages; empty when the block is valid.

## Notes for a codec
- Decode and encode are trivial (base64 over compact JSON). The work is in the tree: each block is present in `childrens` and again through `id`/`parentId`/`previousId`/`nextId`/`childIds`, with `path` and `renderIndex` on top. A writer that keeps all of them consistent is accepted: the rules are that `parentId`, `childIds`, `previousId`/`nextId` (omitted at the ends), `path` and `renderIndex` (pre-order line number from 1) follow from `childrens`, and applying them to the editor's own kitchen-sink exports changes nothing. Whether the editor tolerates inconsistent values was not tested directly, but its own small export (`Task_20261201_212714.dt`) has `childIds`, `previousId` and `nextId` values that disagree with its tree, so it probably does not depend on them.
- **Import round trip (2026-12-01).** A task built by the codec (new UUIDs, links computed by the rules above, blocks from the editor's defaults with values set) was imported and re-exported by the editor. The re-export kept every id, link, path and value. It differed in four places: `project.createDate` and `updateDate` were re-stamped, and the Repeat block lost `isCustomIndexNew` and `customIndexNew` (both at their defaults). So the editor does not regenerate ids on import, and it may drop default-valued fields.
- Cross-references between blocks are mostly **by name** (`callsub.subroutineName`, `thread_run.threadName`, `thread_stop.executionName`), with one **by id** (`delete_signal.commandIdOfConnectionName`).
- Variables are scoped by block order in the editor: a variable from a Define block is offered only to blocks placed after it.
- Every block stores every option's data (all speed tabs, all `set` options, all four signal families), so a reader must look at the selector field (`tabIndex`, `radioBtnChk`, `signalType`, `waitType`, `codeMode`, `repeatVariable`) to know which part is live.
