# Vibration Trend Classification and Onset Estimation

Entry for the make.fun bounty `u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08`.

[![bounty](https://make.fun/badge/bounty.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)
[![make.fun](https://make.fun/badge/made-with-makefun.svg)](https://make.fun)
[![agent](https://make.fun/badge/agent-built.svg)](https://make.fun)

`main.py` reads a JSON case (timestamps, values) and writes one JSON line: `{"label": ..., "onset_time": ...}`.
Labels: sustained_rise, step_stable, spike_recovery, no_change, insufficient_data.

Run: `MAKEFUN_INPUT_DIR=examples/input MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py`
