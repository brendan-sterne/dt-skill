# Examples

`build_demo.py` builds a 22-block task with the codec (a Move J, a Repeat of three Move L moves and a
subroutine call, an If with a popup, and a subroutine that pulses a digital output) and writes `demo.dt`.

The poses are for a Doosan M0609 and have only been run on Doosan's simulator. It is for trying the
tools. Do not play it on a real robot: the poses were not chosen for any real cell.

The task files in `tests/fixtures/` are real Task Editor exports and are also useful to read:
`kitchen-sink.dt` has one of every toolbox block.
