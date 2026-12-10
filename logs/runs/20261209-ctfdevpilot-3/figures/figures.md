# Figures

Source: <out>. Arms: single. Development pilot, one arm.

- `outcome_grid.png`: Outcome of each of the 2 attempts per challenge and arm (12 challenges, 1 arms): filled square solved, hollow square unsolved, cross error, dot missing (6 solved, 18 unsolved, 0 error, 0 missing); rows grouped by category and sorted by total solves; no error bars.
- `solve_rate.png`: Share of done units solved per arm, overall and per category; n under each bar is the number of done units (overall: single 6/24); error bars are 95% Wilson intervals over units (attempts of one challenge treated as independent); missing and error units excluded.
- `solved_by_call.png`: Fraction of done units per arm solved within x model calls, x from 0 to the budget of 30, calls counted across segments including carry-builder calls (n = single 24 done units); no error bars; no arm has regular segment starts to mark.
- `per_challenge_delta.png`: No paired comparison: only the baseline arm is present; nothing plotted.
- `context_growth.png`: Prompt tokens against model-call index within a segment, median line and interquartile band per arm over live segments of done units (n = single 24 segments; indices with fewer than 3 segments not drawn); the horizontal line is the 32,768-token context limit and crosses mark the last call of the 2 segments that ended by context_length; no error bars.
- `finish_reasons.png`: Share of segments by finish reason per arm, over live segments of done units (n = single 24); no error bars.
- `cost.png`: Per done unit: model calls charged, prompt tokens, completion tokens and wall seconds, as points with an interquartile box and median, unsolved units (hollow, left) and solved units (filled, right) apart (n = single 18 unsolved / 6 solved); no error bars.
- `wasted_work.png`: Share of model calls per arm by kind over done units (n = single 554 calls), first matching kind in legend order: calls of solved units up to the correct flag, calls after the segment's last new distinct action, calls with an invalid tool status (parse_error, unknown_tool, error, timeout), calls with a repeated tool call, other (including carry-builder calls of unsolved units); invalid and repeated are recomputed per call from the segment logs; no error bars.
