# CLAUDE.md: property-based tests for the SailSwarmSwIM sailing physics

## Goal

This project writes property-based tests (pytest + hypothesis) for the sailing physics of SailSwarmSwIM.
The code under test:

- `SwarmSwIM/sail_extension/physics.py`: wind field, `SimplifiedSailingMechanics` (the one `SailAgent` uses), `apparent_wind`, angle helpers
- `SwarmSwIM/sail_extension/sail_agent.py`: `SailAgent`, `TackingNavigation` (tack choice, station keeping)
- `SwarmSwIM/sail_extension/sailswarm_toy_forces.py` is in scope only as far as `physics.py` calls it

## Explaining to the user

Assume the user may not have deep background knowledge of sailing or its physics. Where a term or physical argument is needed to follow a message, explain it briefly in plain words in the CLI, without being asked (for example "in irons", "luffing", "apparent wind", lift and drag).

## Environment

- Python 3.11 in `.venv/`. Run everything through `.venv/bin/python`.
- Run the tests from the repo root: `.venv/bin/python -m pytest tests/`
- Tests go in `tests/`.
- **Never touch `SwarmSwIM/simv1/`.** It is a venv committed upstream. Do not use it, run it, or edit it.
- Do not install packages. If something is missing, stop and report what is missing and why you need it.

## What makes a property finished

Every property states, in its docstring:

1. **The physical claim** in plain words (for example: "with no boat speed, the apparent wind equals the true wind").
2. **The justification**: why real sailing physics requires it.
3. **A source**: a sailing or physics textbook, with chapter or page where you can (for example Marchaj, *Sail Performance*; Larsson & Eliasson, *Principles of Yacht Design*; Fossen, *Handbook of Marine Craft Hydrodynamics*). If you cannot name a real source, say so plainly. Do not make one up.

A property that is missing any of the three is not finished.

## Recheck every test after writing it

Once a test is written and has run, review it critically and report the result in the CLI, before calling it finished or starting the next one:

- **Is it finished?** Check the claim, justification and source again. Does each argument really support the claim under the tested conditions (for example, a boat at rest)? Say which parts are unsourced.
- **Is it strong enough?** Has it been shown that the test can pass on correct behaviour and fail on wrong behaviour? If not, propose a check with a temporary demo fix, a few seeded bugs and a control mutation. This edits `SwarmSwIM/`, so present the plan and ask first, then revert everything and verify the revert.
- **What can it not catch?** Name the blind spots, and say whether they are deliberate limits or flaws.
- **What needs fixing?** List it, or say plainly that nothing does. Ask before changing the test.

## Where properties come from

- **From physics, not from the code.** A property describes what a real boat or real wind does. Never read a formula out of the code and assert it back. That only tests that the code equals itself.
- **Comments and docstrings in this code can be wrong.** Check claims against the code and against physics. Known contradictions with the conventions below include: `relative_wind` and `navigate_to_waypoint` describe `true_wind` as `[wind_north, wind_east]`, `WindField` mentions "NED", and `apparent_wind` says `beta_app = 0` is a headwind.
- Where the model is deliberately simplified (for example piecewise speed multipliers), test the physical *shape* it has to keep, such as symmetry, monotonicity, limits, or "no headway in irons". Do not test its exact numbers.

## Angle conventions (authoritative)

- `psi` (heading) and wind direction are in **degrees**. 0 = +x (east), counter-clockwise positive.
- The wind vector points **where the wind blows to**, not where it comes from.
- `apparent_wind()` takes radians and returns degrees. Check units at every call.

## Known intended simplifications (not findings)

- `SWARMSWIM_SEED` changes only the start positions, not the wind.

## Practical notes for writing tests

- `WindField` and `WindGust` have shared mutable defaults (`rng=np.random.default_rng()`, `wind_gust=WindGust(...)`). Pass an explicit seeded `rng` and your own gust, or set `turbulence_intensity=0`, so tests are deterministic.
- `TackingNavigation` reads `SWARM_LOITER_*` and `SWARM_STATION_PATTERN` from the environment. Set them with `monkeypatch`.
- `Agent.vel` is computed from the last position step, so it depends on tick order. Be explicit about which state you test.
- "No reference of agent xml found locally" is printed for each agent. It is harmless.

## Failing properties are findings

- A failing property is a **finding**. Never weaken the property, loosen tolerances, or narrow the strategies just to make it pass.
- **Never add `xfail`, `skip`, or `skipif`.** Only a human does that. If you think one is needed, say why in your report.
- Report findings in the CLI. Write them to a file (`findings/<short-name>.md`) only when the user asks for it.
- For each finding, report:
  - the property
  - the minimal falsifying example from hypothesis
  - the expected value and the actual value
  - the physical reasoning and the source
  - where in the code the cause probably is (file:line)
  - whether it affects the active `SimplifiedSailingMechanics` path or only unused code

## Simulator code and bug fixes

- **Do not edit anything under `SwarmSwIM/`** (this includes `sail_extension/`) unless a human asks you to fix a specific, named bug. Even then, ask first and say why the edit is needed.
- One bug fix per branch. The branch contains the fix and the property that failed before it.
- Each fix states whether it could change the results of experiments that already ran (`results/`, `analysis/`, `FLOCKING_ANG_SLOW.md`), and which ones.

## Git

- Read-only git commands (`status`, `diff`, `log`, `show`, `blame`, `ls-files`, `stash list`) are fine.
- To list branches or tags, use `git rev-parse --abbrev-ref HEAD` or `git for-each-ref refs/heads refs/tags`. `git branch` and `git tag` always ask, because creating a branch or tag looks the same as listing them.
- Ask before you create a branch, add, commit, push, or do anything else that changes git state.
