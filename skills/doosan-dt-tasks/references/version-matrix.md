# What was verified, and on what

Everything in this skill comes from one setup, on 2026-12-01:

| | |
|---|---|
| App | Dr.Dart-Platform 3.7.1 (macOS, Apple Silicon) |
| Task Editor module | `moduleVersion` 6.0.17, `sdkVersion` 6 (as written in the files) |
| Controller | Doosan simulator (`dart-services-compose`, image `simulator:sdk7_1`), version `GF03070100` |
| Robot | virtual M0609 |

## Verified

| Claim | How |
|---|---|
| A `.dt` is base64 over compact JSON, and re-encoding is byte-identical | four editor exports and one hand-edited file, in `tests/fixtures/` |
| The tree-link rules (`parentId`, `childIds`, `previousId`/`nextId`, `path`, `renderIndex`) | applying them to the two kitchen-sink exports (60 and 52 blocks) changes nothing |
| Every block type's default field set | an export with every toolbox block added once (`kitchen-sink-defaults.dt`) |
| The field each setting is stored in, for the settings listed in `block-catalog.md` | a second export with values set (`kitchen-sink.dt`) |
| The builders write what the editor writes | each builder's block compared field for field with the editor's |
| The Task Editor imports a codec-built task | a 22-block task imported, opened with every block valid, and re-exported; the re-export differs only in the two project dates and two default-valued Repeat fields |
| The editor generates the intended DRL from it | read from the simulator at run time |
| A codec-built task runs | the same task played on the virtual robot to "Program closed (normal closing)" |

Block types that have been through import and a run: `folder`, `global_variables`, `main`, `tp_log`, `define`,
`movej`, `repeat`, `movel`, `callsub`, `if`, `else`, `tp_popup`, `sub`, `set_signal`, `wait` and their end
blocks.

## Not verified

- **Any real robot.** Nothing has been imported on a physical controller or run on hardware.
- **Other versions and models.** Other Dr.Dart-Platform versions, other SDK versions, other arms, and the
  teach pendant's own Task Editor.
- **Import and run of the other block types**: `move`, `movec`, `moveb`, `movesx`, `movesj`, `movejx`,
  `move_spiral`, `move_periodic`, `stop`, `mwait`, `elseif`, `continue`, `break`, `exit`, `tp_get_user_input`,
  `sub_task`, `call_sub_task`, `thread`, `thread_run`, `thread_stop`, `add_signal`, `get_signal`,
  `delete_signal`, `set`, `custom_code`, `weightMeasure`, `compliance`, `force`, `wait_manual_guide`,
  `wait_nudge`. Their builders and defaults match the editor's exports; they have not been imported from a
  codec-built file.
- **Whether the editor tolerates inconsistent link fields.** Its own small export has some, which suggests it
  does, but this was not tested directly.
- **Settings never exercised**: relative positions, pose and speed variables, the Separate and Time speed tabs,
  Async, digital and analog Wait conditions, Repeat's other modes, Custom Code script files, Sub Task file
  loading, analog and EtherNet/IP signals, the "Module" setting method, User Commands.
- **Assumed values**: `tp_popup.popupType` 2 for Alarm (0 Message and 1 Warning are confirmed);
  `speed.tabIndex` 2 and 3 for Separate and Time.
- **The `index` field.** Its meaning is unknown; new blocks carry the value from the editor's default block.
- **Call Sub Task and Weight Measure** did not keep the value chosen in the editor's UI, so how they store a
  set value is unknown.

If you try this on another version, model or a real robot, a report of what happened is the most useful
contribution.
