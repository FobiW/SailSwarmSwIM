# Initial setup: from clean clone to a running simulation

How to get SailSwarmSwIM running from a fresh clone of our fork, up to one headless test run. After that, starting the agent on the working fork.

Tested on: Linux, Python 3.11.18, git 2.53.0

## Prerequisites

You need `git` and **Python 3.11** (3.13 and newer do not work). Install Python 3.11 first if `python3.11 --version` (Linux/macOS) or `py -3.11 --version` (Windows) fails: on Windows, use the installer from https://www.python.org/downloads/ ; on Linux, use your package manager.

## Pinned versions

| What | Version |
|------|---------|
| Simulator (fork base commit) | `a33fc63` (upstream `praked/SailSwarmSwIM`) |
| Submodule `SwarmSwIM/swarmswim_examples` | `5884283` |
| Python | 3.11 (3.13+ does not work) |
| numpy / matplotlib | 1.26.4 / 3.7.5 (from `requirements.txt`) |
| pytest / hypothesis | 9.2.0 / 6.173.3 |


## 1. Clone with submodules

Use our fork, not the upstream URL in `README.md`.

```bash
git clone --recurse-submodules https://github.com/FobiW/SailSwarmSwIM.git
cd SailSwarmSwIM
```

Check that you are on the expected commits:
```bash
git log --oneline -1                                   # our commits on top of a33fc63
git -C SwarmSwIM/swarmswim_examples log --oneline -1   # 5884283
```

## 2. Create a Python 3.11 virtual environment

**Linux / macOS:**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python --version        # Has to be 3.11.x
```

**Windows (GitBash):**
```bash
py -3.11 -m venv .venv
source .venv/Scripts/activate
python --version
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
pip install -e . --no-deps
pip install pytest==9.2.0 hypothesis==6.173.3
```

Check:
```bash
python -c "import numpy, matplotlib, pytest, hypothesis, SwarmSwIM; print(numpy.__version__, matplotlib.__version__, pytest.__version__, hypothesis.__version__)"
# expected: 1.26.4 3.7.5 9.2.0 6.173.3
```

## 4. Run one test trial (headless flocking run)

Short flocking run: 60 simulated seconds, no window, seed 1.

**Linux / macOS / Windows (GitBash):**
```bash
mkdir -p results/flocking/trial
SWARMSWIM_SEED=1 SWARM_T_MAX=60 SWARM_HEADLESS=1 MPLBACKEND=Agg \
SWARM_METRICS_FILE=results/flocking/trial/run_seed1.csv \
python -m SwarmSwIM.behaviors.flocking_nav
```

Expected: a CSV in `results/flocking/trial/` that starts like this:
```
time,area,polarisation,avg_wind_speed,collisions
0.042,2346.317709,0.230218,15.752577,0
1.083,1788.286119,0.539775,15.840516,0
```

## 5. Run the tests

```bash
pytest
```
<!-- TODO: update once tests exist. Right now: "no tests ran" (exit code 5). -->

## 6. Agent setup

<!-- TODO (Tobias): CLAUDE.md, .claude/settings.json (allow/ask/deny + reasons), hook, how to start `claude`,
     how to check the hook works, tool + MCP versions (Claude Code 2.1.347, model ...). -->


## Known issues

- **Python 3.13 / 3.14 do not work**: `numpy==1.26.4` has no wheels for them and fails to build. Use 3.11.
- **Windows: `PyQt5-Qt5==5.15.17` has no Windows wheel.** <!-- TODO (Julia): confirm; fix is
  `PyQt5-Qt5==5.15.17; sys_platform != "win32"` and the same for `PyQt5_sip` in requirements.txt -->
- **`No reference of agent xml found locally, using package directory`** is printed per boat: harmless.
- **`SwarmSwIM/simv1/`** is a virtual environment committed upstream (macOS, Python 3.12). Do not use or run anything from it.


