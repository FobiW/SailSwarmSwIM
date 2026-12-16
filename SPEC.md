# SPEC: No Free Upwind (Team 23: Julia Sagmeister, Tobias Weyrich)

**Goal:** property-based tests that check the sailing physics of SailSwarmSwIM against real sailing physics, and small, separate fixes for the bugs they find.

**Who decides:** a failing property is a finding. Pranav Kedia decides whether it is a *bug* (we fix it) or an *intended simplification* (a human marks the test `xfail` with the reason). The agent never decides this and never adds `xfail`.

**Terms:** *dead upwind* = bow pointing straight into the wind. *Headway* = movement in the direction of the bow. *Seeded bug* = a bug we insert on purpose to see whether a test catches it.

## 1. Acceptance criteria

| # | Done when | Check |
|---|---|---|
| A1 | Pranav has signed off the property list: at least 8 properties, each with a physical claim, a justification and a source (or "no source found"). | Written OK from Pranav |
| A2 | A boat at rest within 20° of dead upwind makes no headway. | `pytest tests/test_nogo.py` passes |
| A3 | A boat at rest with the wind from the side does move forward. This rules out a "fix" that just stops every boat. | Property test passes |
| A4 | Boats are driven forward within 30° of dead upwind in **≤ 1 %** of all samples (today: 53.5 %). | `python scripts/upwind_share.py` |
| A5 | Same seed: identical metrics file. Different seed: different start positions, same wind settings. | Automated test passes |
| A6 | Every property catches at least 2 seeded bugs and still passes after an unrelated change (rung 4). | Table of seeded bugs and results in the repo |
| A7 | Every confirmed bug has its own pull request with the fix, the property that failed before it, and a note on whether it could change published results. | Pull request list, reviewed by the other partner |
| A8 | The full test suite passes from a clean clone and in CI. Every `xfail` names its reason and Pranav's decision. | `pytest tests/` exits with 0 |

- Commands run from the repo root with the project's Python, for example `.venv/bin/python -m pytest tests/`.
- The share of time boats merely *point* upwind (also 53.5 % today) is reported without a target. It depends on steering, which we do not change.
- **To agree with Pranav:** how wide the zone without drive should be. A2 tests 20° to each side, but A4 measures 30°, so a fix that only covers 20° would pass A2 and still miss A4.

## 2. Edge cases

"Today" is what the current code does: speed after one step from rest, in 10 m/s wind unless stated otherwise.

| # | Situation | Expected | Today |
|---|---|---|---|
| E1 | No wind, boat at rest | Does not move | **Wrong:** 0.2 m/s |
| E2 | Exactly dead upwind | No headway | **Wrong:** 1.0 m/s |
| E3 | Exactly downwind | Moves forward, not faster than the wind | OK: 9.0 m/s |
| E4 | Wind from the left or from the right at the same angle | Same speed | OK at 30° off upwind and at 90° |
| E5 | Wind exactly from the side (90°), whole scene rotated | Same speed in every compass direction | **Wrong:** 10 or 8 m/s, because the speed jumps at 90° and rounding picks the side |
| E6 | Heading given as 359° or as -1° | Same speed | OK: 9.0 m/s |
| E7 | Turbulence and gusts set to 0 | Wind equals the base wind at every place and time | OK: no difference in the 18 place and time combinations tried |
| E8 | Boat at rest, rudder turned | Hardly turns, because a rudder needs water flowing past it | Turn limit is 5°/s; possibly a simplification, Pranav decides |

## 3. Out of scope

- The flocking and aggregation algorithms, including how boats choose their heading.
- A realistic force model (`RealisticSailingMechanics`), waves, currents and hull design.
- Re-running or correcting published experiments. We only note which ones a fix could affect.
- Making the seed vary the wind. We treat the fixed wind as intended.

## 4. Slices

| # | Slice | Who | Done when |
|---|---|---|---|
| 1 | **Thin slice:** no-headway test and upwind baseline | Tobias | Done in M1: test fails on the known bug, rung 4 reached |
| 2 | **Foundation:** property list to Pranav, reproducibility test, CI | Julia (list: both) | A1, A5; CI runs on every push |
| 3 | **Wind model:** properties for base wind, turbulence, gusts and apparent wind | Julia | E7 and the wind properties on the list reach A6 |
| 4 | **Speed and turning:** properties for speed and turn rate | Tobias | A3, E1-E6, E8 and the speed and turning properties on the list reach A6 |
| 5 | **Fixes:** one pull request per confirmed bug, starting with the no-headway bug | Both | A2, A7 |
| 6 | **Whole runs:** measure again after the fixes, final report | both | A4, A8 |
