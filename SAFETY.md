# Safety

Task files produced or edited with these tools can move an industrial robot arm. A robot can injure people and
damage equipment. This project is **unofficial**, **not safety-rated** and has **no warranty**.

## Before you import or run anything you generated
- Treat every generated or edited task as untrusted until you have reviewed it in the Task Editor.
- Import it, open it, and check every block and every pose. Do not rely on this project's description of what a
  file does.
- Play it on Doosan's simulator (the **Virtual** robot) before a real one.
- On a real robot, run it at low speed with the work area clear and your hand on the emergency stop. The first
  move goes from wherever the arm is to the first pose, which can be a large jump.
- Poses are specific to a cell. Do not run a task written for one robot, tool or layout on another. The poses in
  this repository's example and fixtures were never chosen for a real cell.
- A task carries the name of the robot parameter file it was made with, not its contents: tool weight, TCP,
  safety zones and limits come from the robot you run it on.

## How the tools try to help
- The command line writes new files and refuses to overwrite an existing one unless told to.
- `check` reports structural mistakes the Task Editor would not allow, and references that point at nothing.
- The tools only read and write files. They do not connect to a controller and do not send motion commands.

## What they cannot do
- They cannot tell you a task is safe, reachable, collision-free or within your risk assessment. `check` looks
  at structure, not at poses, speeds, forces or expressions.
- They have not been validated by Doosan Robotics, and the file format they rely on is undocumented.
- They have not been used with a physical robot at all (see
  `skills/doosan-dt-tasks/references/version-matrix.md`).

Follow your robot manufacturer's instructions and your site's safety procedures. If you find a way these
tools could do something unsafe, please open an issue.
