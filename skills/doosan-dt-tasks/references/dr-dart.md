# Dr.Dart-Platform and the simulator

How to get a `.dt` in and out of the Task Editor and run it on Doosan's simulator, with no physical robot. Verified with Dr.Dart-Platform 3.7.1 on an Apple Silicon Mac against the simulator from Doosan's `dart-services-compose` (virtual M0609).

## Setup
- **Simulator:** a Docker container named `simulator`, started from a checkout of Doosan's `dart-services-compose` with `docker compose up -d`. Check it with `docker ps --filter name=simulator` and wait for `docker inspect simulator --format '{{.State.Health.Status}}'` to say `healthy` (it can take a couple of minutes). It publishes ports 502, 3601 and 12345 (TCP) and 12360 (UDP).
- **App:** launch Dr.Dart-Platform normally (Finder, Dock, or `open -a "Dr.Dart-Platform"`). It refuses to start when launched with command-line flags. The window is a web view (Electron-style), 1280x832 here.
- **Connecting:** the first screen, "Controller IP", lists discovered controllers. The simulator appears as `127.0.0.1` with serial shown as `XXXXXX-M0609`. Selecting the row by script did not enable Connect; choosing "Enter IP Manually" (pre-filled with `127.0.0.1`) did. Always check the address before connecting when a real robot is on the same network.
- **Transfer Control:** the next screen says "To initialize Dr.Dart-Platform, control must be obtained from the controller" and offers only **Forced Withdraw**. With the simulator, the only other client holding control was the simulator's own internal one (visible as a loopback connection to port 12345 inside the container), so taking it affects nothing else.
- **Home:** the app then shows "Operating with the Virtual Robot." with the model, payload and reach, and a Virtual toggle in the bottom bar. The bottom bar also has the play and stop buttons; leave them alone when the aim is only to build a task.
- **Manual mode:** the app starts in Auto, and the Task Editor will not add or edit blocks: "Change the robot status to manual mode to execute this feature." Switch with the Manual/Auto toggle at the top left. The app confirms with "Robot status has changed to manual mode. Features that are not supported in manual mode may be restricted."

## The Task Editor
- Opening it loads the last task that was open. The `...` button beside the task name is the file menu: About, New File, Open, Import, Save, Save as, Export, Close, Delete, System variable.
- **New File** creates `Task_YYYYMMDD_HHMMSS` with a "Before Start" folder holding Global Variables, then Main Sub and End Main Sub. **Save as** asks for a name and renames the task.
- The right-hand pane has three tabs: **Command** (the toolbox), **Property** (the selected block's settings) and **Monitoring** (3D view, timing).
- **Adding a block:** select a row, then click a toolbox button. The block is inserted after the selected row, at that row's level, and becomes the selection, so clicking toolbox buttons in sequence appends in order. With a Repeat selected, new blocks go inside it. With an If selected, Else If is inserted between the If and the Else. To add after a container, select its `End ...` row first.
- Sub, Sub Task and Thread are refused inside Main Sub: "This command can only be added above or below the Main Sub block." Select End Main Sub (or a later End row) first.
- A block whose required settings are missing is shown greyed; it turns coloured once valid. Greyed blocks still export, with whatever they hold.
- **Import** opens the normal macOS open dialog (in the folder used last), then asks "Import File: When imported in read mode, the task can be played even if version of the used module is different. However, if there are disabled modules, it may not be played." with an "Importing files in read mode" checkbox (left unticked here) and Confirm. It confirms with "A total of 1 files have been imported successfully" and shows the **Saved Files** list with the new task ticked; **Open File** loads it.
- **Export** opens the normal macOS save dialog, offering `<task name>.dt` in the folder used last. It confirms with "A total of 1 files have been exported successfully". Exporting over an existing file gives the usual Replace prompt.

### Toolbox (3.7.1, virtual M0609)
| Group | Blocks |
|---|---|
| Move Commands | Move, Move J, Move L, Move C, Move B, Move SX, Move SJ, Move JX, Move Spiral, Move Periodic, Stop Motion, Wait Motion |
| Flow Control | If, Else If, Repeat, Continue, Sub, Call Sub, Sub Task, Call Sub Task, Break, Exit, Wait, User Input, Thread, Run Thread, Kill Thread, Folder |
| Signal Commands | Add Signal, Get Signal, Set Signal, Delete Signal |
| Other | Comment, Custom Code, Define, Popup, Set, Weight Measure, Global Variables |
| Force Control Commands | Compliance, Force |
| Advanced Commands | Hand Guide, Nudge |
| User Commands | none installed ("There are no User Commands available.") |

There is no Else button (Else comes with If) and no separate log block (Comment is `tp_log`). Nothing was greyed out or refused on this model.

## Driving the UI with computer use
The app was driven with Claude's computer-use tools in background mode (acting on the app's window through accessibility, without taking the screen). What worked and what did not:
- **Pace.** Toolbox clicks sent less than about a second apart are silently dropped (three of four in the first attempt, then every second one). Put a pause between clicks. The same applies after selecting a row: the Property pane needs about a second to change, and text typed too early lands in the previous block's fields.
- **Text and number fields** accept a whole-value write through accessibility. A number field commits when it loses focus: after the last field, focus it and press Tab, or the row summary keeps the old value. A click on a tree row straight after that Tab was sometimes swallowed; check and repeat.
- **Radio buttons, toggles and the Manual/Auto switch** ignore an accessibility press. They need a real mouse click (sent here as a one-pixel drag). A real click can bring the app to the front.
- **Dropdowns** are in-page lists: click the field (or its Open button), then click the option. They are not native menus.
- **The generic Move block's pose fields are read-only.** Use **Get Pose**, which reads the robot's current pose into the block without moving it. **Move To**, next to it, moves the robot: do not press it. Move J, Move L, Move C, Move JX and all waypoint children accept typed poses.
- **Waypoints.** Move B has "Add Move L" and "Add Move C"; Move SX and Move SJ have "Add New Pose". Each press adds a `Segment N` child row, which is selected and filled in like any block.
- **Variables.** A Define block's "Edit List" opens a dialog: type a name and value, press Save, close. The variable is then offered in dropdowns of blocks placed **after** the Define block only (a Get Signal placed before it showed "No data").
- **References.** Call Sub, Call Sub Task, Run Thread, Kill Thread and Delete Signal pick their target from a dropdown of what exists, so name the Sub, Sub Task, Thread, Run Thread execution and Add Signal connection first.
- **Nudge** shows its force and delay read-only, with "Setting shown below can be edited in Robot Parameter Module's Nudge menu." Hand Guide has no settings.
- The accessibility listing of the window is truncated at 200 elements, so most targets were found from screenshots by coordinate.
- **The macOS Open dialog (Import) cannot be driven in the background.** Clicking a file, selecting its row through accessibility and arrow keys all did nothing; picking the file needed full-screen control for that one click and the Open button. The Save dialog (Export) needs no file selection, and its Save and Replace buttons work in the background. Put the file to import in the folder the dialog opens in, to avoid navigating.

## Method
- **Kitchen sink first.** Add one of every block with defaults and export. The export carries every block's full default property set, which gives the schema in one pass.
- **Then set one or two values per block** and export again; diff the two decoded files per block type to see which field each UI control writes.
- Decode with `base64 --decode -i task.dt -o task.json` and walk `data.taskList` recursively through `childrens`.
- Save in the editor now and then; export is separate from save.

## Import and run log

### 2026-12-01, same session: importing a task built outside the editor
A 22-block task (`codec-demo`: Comment, Define, Move J with Local speed, a Repeat holding three Move L and a Call Sub, an If with a Popup, and a Sub with two Set Signal and a Wait) was written by `examples/build_demo.py` and imported, not in read mode.
- Imported without complaint and listed in Saved Files as `codec-demo`. Opened with all 22 lines, every block coloured (valid), and the row summaries and property panels showing the values written: Move J joints and Local velocity 30, Move L radii, `Digital_Out[1] = On` and `Off`, Wait 0.50, the Define variable, the If condition, the Repeat range, the Call Sub target.
- A Popup written with `popupType: 0` is shown as "Message".
- Exported again from the editor and compared with the file that went in: identical except the two project dates and two default-valued Repeat fields the editor dropped. Details in `format.md`.

### 2026-12-01, same session: trying to run a task on the simulator
- **What Play needs:** servo on ("Turn the servo on to execute this feature.") and Auto mode ("Change the robot status to auto mode to execute this feature."). Then Play shows "Loading DRL/task", the timer starts and the button becomes Pause and Stop.
- **First attempt, with OrbStack's Rosetta on: the program did not execute.** Two tasks were tried, the imported `codec-demo` and a one-block Move J task made in the editor. Both stalled identically: the controller log (`/home/dra/etc/logs/dart-suite/EventLog/EventLog.log` in the container) shows `#PROGRAM BEGIN`, the header settings, `#INFO: 2002, COMMAND_RUN_PROGRAM`, and then nothing: status stays "Auto Standby", no motion event, no error, an empty Log panel, for over a minute each. Stop ended both cleanly (`OPERATION_PROGRAM_FORCED_STOP`).
- **Cause: Rosetta.** The simulator image is `linux/amd64`. With `rosetta: true` in OrbStack the container is healthy and the editor works, but programs never execute. Fix: `orb config set rosetta false`, then `orb stop` and `orb start` (this stops every OrbStack container; none here had a restart policy, so each was started again by hand), and wait for the simulator to be healthy. The processes then show as `[qemu] ./DRCF`. The app shows "Server Error / ERROR_CONNECTION" when the simulator goes away; "Reload Platform" returns to the Controller IP screen, and it comes back in Auto with servo off.
- **Second attempt, Rosetta off: `codec-demo` ran to completion.** Status "Auto Running", then "1.2007 Program closed (normal closing).", Total Count 1 / 1, cycle time 11.72 s. The controller log shows `eMoveJ`, `eMoveL`, the Standby/Moving transitions for three loop passes with the sub's 0.5 s wait between them, `#INFO: 1205, RC_ERROR_INPUT_BLENDING_RAD ... Blending radius has been adjusted!! Input-Rad=5.00` twice (the controller shortens a blend it cannot fit), and `#INFO: 2007, OPERATION_PROGRAM_NORMAL_STOP`. The task's popup did not appear because its condition (`n >= 3` after `range(0, 3, 1)`) is false: a mistake in the demo, not a fault.
- **The generated DRL can be read.** On Play the Task Editor's DRL is written in clear text to `/home/dra/Application/Simulator/pys_linux/dr_script.py` in the container (the copy at `/home/dra/Application/Common/Program.drl` is encrypted). For `codec-demo` it was correct: `def grip()` with the two `set_digital_output` calls and `wait(0.5)`, `movej(posj(0, 0, 90, 0, 90, 0), ..., vel=30, acc=60)`, `for n in range(0, 3, 1)` with the three `movel(posx([...], ori_type=DR_ELR_ZYX), ref=0, ..., radius=5)` calls and `grip()`, `if n >= 3: tp_popup(message='Demo finished', pm_type=DR_PM_MESSAGE)`. Main Sub's settings become a header line (`set_velj(60); set_accj(100); set_velx(250, 80.63, DR_OFF); ...`), and the body is wrapped in `while gLoopCountRev < 1:`.
- The simulator's HTTP API on port 3601 refuses outside callers: `{"status":401,"data":{"cause":"You are not allowed to use DRAS."}}`.
