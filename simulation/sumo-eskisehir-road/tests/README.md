# Safety filter tests

Unit tests for `src/control/safety_filter.py`, checked against the safety requirements of **SRS v2.1, Section 8.3**.
They need only Python and pytest, not SUMO.

## How to run

```bash
pip install pytest
cd simulation/sumo-eskisehir-road
python -m pytest
```

Expected result today: `37 passed, 5 xfailed`.
The 5 *xfailed* tests are known gaps (see below), not errors.

## What is tested

| File | SRS v2.1 | What it checks |
|---|---|---|
| `test_config.py` | 8.3 | `scenarios/defaults.json` uses the allowed set {30, 40, 50, 60, 70, 80, 82}, a 10 km/h step and a 20 km/h neighbour limit |
| `test_nfr08_allowed_set_ceiling.py` | NFR-8 | Limits stay in the allowed set and never exceed the segment's legal limit |
| `test_nfr09_temporal_step.py` | NFR-9 | At most 10 km/h change per decision, e.g. 82 → 80 → 70; gradual release back to 82 |
| `test_nfr10_neighbour_diff.py` | NFR-10 | Adjacent segments differ by at most 20 km/h; the higher one is lowered; opposite directions are not neighbours |
| `test_nfr11_invalid_data.py` | NFR-11 | Invalid data are flagged `fallback` in the same step and the segment returns to the legal limit |
| `test_nfr12_tie_break.py` | NFR-12 | Deterministic output; ties go to the lower value |
| `test_invariants.py` | NFR-8, 9, 11 | 1000 fixed-seed random proposals never break the rules above |
| `test_known_gaps.py` | NFR-8, 10, 12, 13 | Required behaviour that the code does not have yet (strict xfail) |

## Known gaps (`test_known_gaps.py`)

SRS v2.1 already states that the current filter checks the temporal rule before the spatial one and must be
revised before controlled D3 runs. These tests describe what the SRS asks for:

1. **NFR-10 after quantisation:** snapping to 82 km/h can leave a 22 km/h gap between neighbours although 80 was allowed.
2. **NFR-12 order:** the spatial rule (NFR-10) should come before the temporal rule (NFR-9).
3. **NFR-13 anti-oscillation:** a limit should rise only after two consecutive higher targets.
4. **NFR-8 infeasible configuration:** an empty allowed set or a legal limit below 30 km/h should be rejected.

They are marked `xfail(strict=True)`. When the filter is fixed, a test starts passing, pytest reports it as an
error (XPASS), and its `xfail` marker should be removed.

## Requirement IDs

The comments in `safety_filter.py` still use the older SRS numbering. Mapping to SRS v2.1:

| In `safety_filter.py` | SRS v2.1 |
|---|---|
| NFR-5 legal limit | NFR-8 |
| NFR-6 step | NFR-9 |
| NFR-7 neighbour | NFR-10 |
| NFR-8 fallback | NFR-11 |
