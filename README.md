# makefun-futoshiki-blitz-1217

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/c/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/skwanz001/makefun-futoshiki-blitz-1217/rank.svg)](https://make.fun/c/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/skwanz001/makefun-futoshiki-blitz-1217/reward.svg)](https://make.fun/c/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fast Futoshiki batch solver in pure-stdlib Python (`main.py`), entered in
make.fun's ["Futoshiki Blitz: Fastest Inequality Grid Solver"](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
bounty ([competition page](https://make.fun/c/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)).

Strategy: bitmask domains with queue-driven propagation (a singleton's value
leaves its row and column; every inequality trims the smaller cell below the
larger cell's maximum and the larger cell above the smaller cell's minimum,
through empty cells), hidden singles in every row and column, then branching
on the cell with the fewest candidates (MRV).

It reads the batch from the only `.in` file in `$MAKEFUN_INPUT_DIR`
(default `/input`) and writes the solved grids to `$MAKEFUN_OUTPUT_DIR`
(default `/output`); run by hand with no input directory, it reads stdin and
writes stdout.
