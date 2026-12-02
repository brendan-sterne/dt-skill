# Block catalog

Every Task Editor block as Dr.Dart-Platform 3.7.1 writes it (virtual M0609). The full default property set of each type is in `scripts/block_defaults.json`; `format.md` explains the shared conventions (poses, speed tabs, tree links).

## Block types
Types marked "set" had a value changed from its default in the kitchen-sink task; the values quoted are what was stored.

### Motion (`moveCommand`)
| UI block | `type` | `properties` |
|---|---|---|
| Move | `move` | `moveType` (`"moveL"`), both a `joint` and a `posx`, `speedMoveJ` and `speedMoveL`, `coordinates`, `positionChk`, `operatingMode`, `radius`, `blendingMode`, `tcpSpeedclamp`, `velocity`. Set: pose captured with Get Pose |
| Move J | `movej` | `joint`, `speed`, `positionChk`, `operatingMode`, `radius`, `blendingMode`, `tcpSpeedclamp` (`"global"`), `velocity` (`-1`). Set: joints, `radius: 5`, `speed.tabIndex: 1`, local velocity 45 and acceleration 80 |
| Move L | `movel` | `posx`, `speed`, `coordinates`, `positionChk`, `operatingMode`, `radius`, `blendingMode`. Set: pose, `radius: 5`, `blendingMode: "override"` |
| Move C | `movec` | `posx1` (via point), `posx2` (end point), `orientationValue` (`"teaching"`), `totalCircularAngle`, `optionalAngle`, `speed`, `radius`, `blendingMode`. Set: both poses |
| Move B | `moveb` | `speed`, `coordinates`, `positionChk`, `operatingMode` only; the path is in the children |
| Move B line segment | `moveBMoveLSegment` | `posx`, `radius`, `positionChk`, `coordinates`. Set: pose, `radius: 5` |
| Move B arc segment | `moveBMoveCSegment` | `posx1`, `posx2`, `radius`, `positionChk`, `coordinates`. Set: both poses, `radius: 10` |
| Move SX | `movesx` | `speed`, `coordinates`, `positionChk`, `operatingMode`, `velOpt` (`"DR_MVS_VEL_NONE"`) |
| Move SX waypoint | `movesxSegment` | `posx`, `positionChk`, `coordinates` |
| Move SJ | `movesj` | `speed`, `coordinates`, `positionChk`, `operatingMode` |
| Move SJ waypoint | `movesjSegment` | `joint`, `positionChk`, `coordinates` |
| Move JX | `movejx` | `pos` (not `posx`), `isToggleAutoCalculation`, `shoulder`, `elbow`, `wrist` (defaults `1`, `1`, `0`, shown as Righty, Above, No Flip), `speed`, `radius`, `blendingMode`, `tcpSpeedclamp`, `velocity`. Set: pose |
| Move Spiral | `move_spiral` | `targetPosition` (`"max_radius"`), `maxRadius`, `maxAxialDistance`, `revolution`, `axis` (`"DR_AXIS_X"`), `rad_dir`, `rot_dir`, `mod`, `ra`, `posx` (`{a, b, c}` only), `speed`. Set: 20, 5, 3 |
| Move Periodic | `move_periodic` | `operationCondition` (`"amplitude"`), `amplitude` and `period` as `{x, y, z, a, b, c, orientationType}`, `repeatNumber`, `accelerationTime`, `coordinates`. Set: amplitude x 10, repeat 3, acceleration time 0.5 |
| Stop Motion | `stop` | `stopMode`: `"QSTOP"` (default) or `"SSTOP"` (set) |
| Wait Motion | `mwait` | `waitTime`. Set: 1.5 |

### Flow (`flowControlCommand`, `folderCommand`, `main`)
| UI block | `type` | `properties` |
|---|---|---|
| Main Sub | `main` | task-wide settings: `singularityHandling` (`"AUTO_AVOIDANCE"`), default velocities and accelerations (`translationalVelocity` 250, `rotationalVelocity` 80.63, `velocity` 60, ...), repeat settings (`isRepeat`, `repeatType`, `repeatNumber`, `disableInfinite`), TCP speed clamping flags, and unused job-ticket text fields (`productName`, `customerName`, dates) |
| If, Else If | `if`, `elseif` | `value`: the condition as a plain string (`"ks_count > 1"`), plus `errorSelectedName` |
| Else | `else` | `{}` |
| Repeat | `repeat` | `repeatVariable` (`"NEW_VARIABLE"`), `variableName`, `startValueNew`, `endValueNew`, `stepValueNew`, parallel `...Select` fields for the existing-variable option, `isCustomIndexNew`, `iterationStatement`, `waitTime`, `annotation`. Set: `ks_i`, 0 to 5 step 1 |
| Continue, Break, Exit | `continue`, `break`, `exit` | `{}` |
| Wait | `wait` | `waitType` (`"Wait time"`), `time`, `singleLine`, and `digitalInputs` and `analogInputs`, each with `conditions`, `waitTime` and `isWaitTimeToggleActive`. Set: `time: 2.5` |
| User Input | `tp_get_user_input` | `dataType` (`"Integer"`), `popupMessage`, `variableName`, `labelOfTrue`, `labelOfFalse`. Set: message and variable |
| Sub | `sub` | `subroutineName`. Set: `ks_sub` |
| Call Sub | `callsub` | `subroutineName`: the Sub's name, by value |
| Sub Task | `sub_task` | `executionName` (the UI's "Sub Task Name"), `loadTaskFileName`, `taskFileId`, `sync`, `annotation`. Set: `ks_subtask` |
| Call Sub Task | `call_sub_task` | `taskName`. Stayed `""`: the choice made in the UI was not saved (see the log) |
| Thread | `thread` | `threadName`, `waitTime` (default 0.01), `lineMonitoring`. Set: `ks_thread`, 0.05 |
| Run Thread | `thread_run` | `executionName`, `threadName`, `isRepeat` (a string). Set: `ks_run`, `ks_thread`, `"false"` |
| Kill Thread | `thread_stop` | `executionName`: the Run Thread's execution name, not the thread's name |
| Folder | `folder` | `folderName` (`"Before Start"` on the built-in one, `""` on a new one) |

### I/O and interaction (`signalCommand`, `otherCommand`)
The four signal blocks keep almost nothing in `properties` (only `comment` and `annotation`). Their settings are in **block-level fields**: `signalType` (`1` digital I/O, `4` Modbus TCP; other values not exercised), `settingMethod` (`"default"` or module), and two parallel objects, `defaultProperties` and `moduleProperties`, each with `digitalData`, `analogData`, `ethernetIPData` and `modbusTCPData`. With `settingMethod: "default"` the values set in the UI were in `defaultProperties`; `moduleProperties` stayed at defaults.

| UI block | `type` | Where the settings are |
|---|---|---|
| Add Signal | `add_signal` | `defaultProperties.modbusTCPData`: `ipAddress` (four strings), `port`, `dataType` (`"holding_register"`), `signalAddress`, `slaveId`, `value`, `connectionName`, `isSetInitialValue`. Set: address 100, slave 1, initial value 7, name `ks_sig` |
| Get Signal | `get_signal` | `defaultProperties.digitalData.digitalItems[]`: `{type, gpioType, gpioIndex, name}`, with a parallel `variables[]`. Set: `gpioIndex: 2`, `name: "Digital_In[3]"` (the index is 0-based) |
| Set Signal | `set_signal` | `defaultProperties.digitalData.doItems[]`: `{type, gpioIndex, name, signalOn, signalOn2, waitTime, isWaitTimeToggleActive}`. Set: `gpioIndex: 2` (Digital_Out[3]), `signalOn: true` |
| Delete Signal | `delete_signal` | block-level `connectionName` (`"ks_sig"`) and `commandIdOfConnectionName` (the `id` of the Add Signal block it refers to) |
| Set | `set` | not a digital output. `radioBtnChk` selects one of tool weight, temporary tool weight, TCP, temporary TCP, tool shape, reference coordinate or speed override; every option's data is stored. Set: `radioBtnChk: "speed_override"`, `speedOverride: 75`. It also carries `digitalOutputSignal` and `analogOutputSignal` objects that the UI did not offer |
| Define | `define` | `value[]`: `{name, type, value, coordinateType, checked, id, date}`; `type: 1` is a plain variable and `value` is a string. Set: `ks_count` = `"3"` |
| Global Variables | `global_variables` | `value[]`, same shape (empty) |
| Popup | `tp_popup` | `popupType`, `message`, `annotation`. Set: `popupType: 1` (Warning). `0` is Message (confirmed: an imported block with `0` is shown as "Message"); Alarm is presumably `2`, **unverified** |
| Comment | `tp_log` | `comment`. The toolbox's Comment block is `tp_log`; there is no separate log block |
| Custom Code | `custom_code` | `codeMode` (`"SINGLE"` or script file), `singleCode`, `multiCode`. Set: a one-line `#` comment in `singleCode` |

### Force and special (`forceControlCommand`, `advancedCommand`, `otherCommand`)
| UI block | `type` | `properties` |
|---|---|---|
| Compliance | `compliance` | `mode` (`"on"`), `stiffness` `{x, y, z, a, b, c}` (defaults 3000 N/m and 200 Nm/rad), `complianceTime`, `customModule`, `pkgName`. Set: x 2000, z 1500, time 0.5 |
| Force | `force` | `mode` (`"On"`, capitalised, unlike compliance), `posDesiredForce` `{x, y, z, a, b, c}`, `targetDirection` (six booleans), `relativeMode`, `settingTime`, `isVelocityLimited` and `velocityLimit` (six each). Set: mode on, z 10 |
| Weight Measure | `weightMeasure` | `variableSystem`, `isSystemVar`, `type`, `value`. Stayed at defaults (see the log) |
| Hand Guide | `wait_manual_guide` | `{}` |
| Nudge | `wait_nudge` | `inputForce` 10, `delayTime` 2. Read-only in the Task Editor; the values come from the Robot Parameter module |


## How this was gathered

### 2026-12-01, Dr.Dart-Platform 3.7.1 (virtual M0609): every toolbox block, added once with defaults
All 42 toolbox blocks other than Global Variables (which a new task already has) were added. Exported as `tests/fixtures/kitchen-sink-defaults.dt`, 97,984 bytes. Every block type was present with a full default `properties` object. Structural types that appear without being added: `main`, `endmain`, `global_variables`, `else` and `endif` (with If), `endrepeat`, `endsub`, `endsubtask`, `endthread`.

UI name to `type` where they differ: Stop Motion `stop`, Wait Motion `mwait`, User Input `tp_get_user_input`, Run Thread `thread_run`, Kill Thread `thread_stop`, Comment `tp_log`, Popup `tp_popup`, Weight Measure `weightMeasure`, Hand Guide `wait_manual_guide`, Nudge `wait_nudge`, Main Sub `main`. The rest are the UI name in lower case with underscores (`movej`, `move_spiral`, `call_sub_task`, `custom_code`).

### 2026-12-01, same session: configured variants
Exported as `tests/fixtures/kitchen-sink.dt`, 109,576 bytes, 60 blocks. What was set, and what the export held:

| Block | Set in the UI | Stored |
|---|---|---|
| Move | Get Pose | `posx` with the simulator's pose; `moveType: "moveL"` |
| Move J | joints, Local speed 45 and 80, radius 5 | `joint.j1..j6`, `speed.tabIndex: 1`, local `valueNumField` 45 and 80, `radius: 5`. The row summary kept saying "Global" |
| Move L | pose, radius 5, Override | `posx`, `radius: 5`, `blendingMode: "override"` |
| Move C | two poses | `posx1`, `posx2` |
| Move B | one line and one arc waypoint, radii 5 and 10 | children `moveBMoveLSegment` and `moveBMoveCSegment` |
| Move SX, Move SJ | three waypoints each | three `movesxSegment` (`posx`), three `movesjSegment` (`joint`) |
| Move JX | pose | `pos` |
| Move Spiral | max radius 20, axial 5, revolutions 3 | `maxRadius`, `maxAxialDistance`, `revolution` |
| Move Periodic | amplitude X 10, repeat 3, acceleration time 0.5 | `amplitude.x`, `repeatNumber`, `accelerationTime` |
| Stop Motion | SSTOP | `stopMode: "SSTOP"` |
| Wait Motion | 1.5 s | `waitTime: 1.5` |
| Add Signal | Modbus TCP, Holding Register, address 100, slave 1, initial value 7, name `ks_sig` | block-level `signalType: 4`, `defaultProperties.modbusTCPData` |
| Get Signal | Digital_In[3], no variable | `defaultProperties.digitalData.digitalItems[0].gpioIndex: 2` |
| Set Signal | Digital_Out[3] On | `defaultProperties.digitalData.doItems[0]`: `gpioIndex: 2`, `signalOn: true` |
| Delete Signal | `ks_sig` | block-level `connectionName` and the Add Signal block's id |
| Comment, Custom Code, Popup | text; a `#` comment line; Warning with a message | `comment`; `singleCode`; `popupType: 1`, `message` |
| Define | variable `ks_count` = 3 | `value[0]`: `name`, `type: 1`, `value: "3"` |
| Set | Speed Override 75% | `radioBtnChk: "speed_override"`, `speedOverride: 75` |
| Compliance | stiffness X 2000, Z 1500, time 0.5 | `stiffness.x`, `stiffness.z`, `complianceTime` |
| Force | mode On, desired force Z 10 | `mode: "On"`, `posDesiredForce.z: 10` |
| If, Else If | conditions typed as text | `value: "ks_count > 1"`, `"ks_count == 0"` |
| Repeat | new variable `ks_i`, end value 5 | `variableName`, `endValueNew: 5` |
| Wait | 2.5 s | `time: 2.5`, `waitType: "Wait time"` |
| User Input | message, variable `ks_input` | `popupMessage`, `variableName` |
| Sub, Call Sub | name `ks_sub`; target chosen | `subroutineName: "ks_sub"` on both |
| Sub Task | name `ks_subtask` | `executionName: "ks_subtask"` |
| Thread, Run Thread, Kill Thread | `ks_thread`, wait 0.05; execution `ks_run`, Repeat False; `ks_run` | `threadName`, `waitTime`; `executionName`, `threadName`, `isRepeat: "false"`; `executionName` |

Not captured:
- **Call Sub Task:** `ks_subtask` was chosen in the dropdown, but the export has `taskName: ""`, and both Sub Task and Call Sub Task stayed greyed. A Sub Task probably needs a task file loaded ("Load Task File") before it counts as callable; not pursued.
- **Weight Measure:** `ks_count` was chosen as the variable, but the export shows it unset. The panel warns "In virtual mode, this command does not work properly."
- **Move SX annotation:** typed on the parent, then a waypoint was added before the field lost focus; the annotation was not stored.
- **Get Signal variable:** none in scope (the Define block comes later in the task).
- **Nudge:** read-only here. **Hand Guide, Exit, Continue, Break, Else:** no settings.
- **Not exercised at all:** relative positions, pose and speed variables, the Separate and Time speed tabs, Async, the digital and analog Wait variants, Repeat's other modes, Custom Code script files, Sub Task file loading, analog and EtherNet/IP signals, the "Module" setting method, User Commands.
