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

**Linux / macOS:**
```bash
pip install -r requirements.txt
pip install -e . --no-deps
pip install pytest==9.2.0 hypothesis==6.173.3
```

**Windows (GitBash):**
```bash
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m pip install pytest==9.2.0 hypothesis==6.173.3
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

Run from the repo root, with the `.venv` interpreter (the same command the agent uses):
```bash
.venv/bin/python -m pytest tests/        # Windows: .venv/Scripts/python -m pytest tests/
```

**Expected result: `1 failed`.** `tests/test_nogo.py` fails on purpose. It shows a problem in the simulator: a boat pointing straight into the wind still moves forward. The test stays red until this is fixed.

Pass `tests/` explicitly: a bare `pytest` searches the whole repo.

## 6. Agent setup

Tested with: Claude Code 2.1.347, model Claude Opus 5.5 (`claude-opus-5-5`). No MCP servers are needed.

### Starting the agent

From the repo root (so Claude Code picks up `CLAUDE.md` and `.claude/settings.json`):
```bash
cd SailSwarmSwIM
claude
```
The `.venv` does not need to be activated: the agent calls `.venv/bin/python` directly. On first start, Claude Code asks you to trust the folder. Say yes, otherwise the project settings and the hook are not loaded. Check with `/permissions` (the rules below should appear) and `/hooks` (one `PreToolUse` hook on `Edit|Write|MultiEdit`).

### What the three files do

- **`CLAUDE.md`**: the project rules, loaded into every session. It sets the goal (property-based tests for `physics.py` and `sail_agent.py`), what a finished property needs (physical claim, justification, real source), the authoritative angle conventions, and the rules for findings: a failing property is reported, never weakened, skipped or xfail-ed. It also forbids edits under `SwarmSwIM/` and git changes without asking.
- **`.claude/settings.json`**: the permissions that enforce the parts of `CLAUDE.md` that can be enforced (allow the test loop and read-only git, ask before simulator edits and git changes, deny `simv1/`, installs and destructive git). Every rule and its reason is in [Agent permissions](#agent-permissions-claudesettingsjson) below. Personal "don't ask again" choices go to `.claude/settings.local.json`, which is git-ignored.
- **`.claude/hooks/block_xfail.py`**: a `PreToolUse` hook that runs before every `Edit`, `Write` or `MultiEdit`. If the new content of a `.py` file or a pytest config file adds `xfail`, `skip`/`skipif`, `importorskip` or similar (in config files also `--deselect`, `--ignore`, `-k`), it exits with code 2: the edit is blocked and the agent is told to report a finding instead. Removing a marker is still allowed. It does not see writes made through Bash, or a property weakened without a marker. Those depend on `CLAUDE.md` and review.

### Check that the hook works

Without starting Claude, feed it a fake tool call:
```bash
echo '{"tool_name":"Write","tool_input":{"file_path":"tests/test_x.py","content":"@pytest.mark.xfail\ndef test_a(): pass"}}' \
  | python3 .claude/hooks/block_xfail.py; echo "exit=$?"
# expected: "Blocked Write on tests/test_x.py: new content contains xfail. ..." and exit=2
```
The same call without the `@pytest.mark.xfail` line must print nothing and give `exit=0`. On Windows, use `py -3` instead of `python3` (and change the `command` in `.claude/settings.json` to match if `python3` is not on your PATH).


## Known issues

- **Python 3.13 / 3.14 do not work**: `numpy==1.26.4` has no wheels for them and fails to build. Use 3.11.
- **Windows: `PyQt5-Qt5==5.15.17` has no Windows wheel.** <!-- TODO (Julia): confirm; fix is
  `PyQt5-Qt5==5.15.17; sys_platform != "win32"` and the same for `PyQt5_sip` in requirements.txt -->
- **`No reference of agent xml found locally, using package directory`** is printed per boat: harmless.
- **`SwarmSwIM/simv1/`** is a virtual environment committed upstream (macOS, Python 3.12). Do not use or run anything from it.



## Agent permissions (`.claude/settings.json`)

Claude Code checks the rules in this order: **deny, then ask, then allow**. The first rule that matches decides. Anything that matches no rule falls back to the normal permission prompt (in auto mode: the automated check). Paths that start with `/` are relative to the repo root. `*` matches anything, spaces included. A rule without `*` must match exactly. The project rules are in `CLAUDE.md`.

| Rule | Type | Reason |
|------|------|--------|
| `Bash(.venv/bin/python -m pytest *)` | allow | Running the tests is the core loop. Using the `.venv` interpreter makes sure tests run on Python 3.11. |
| `Bash(.venv/bin/python --version)`; `pip list/show/freeze/check *` through `.venv/bin/pip` or `.venv/bin/python -m pip` | allow | Read-only checks of the environment, so the agent can report what is missing (it must not install anything). |
| `Bash(git status/diff/log/show/blame/ls-files/rev-parse/for-each-ref *)`, `git submodule status *`, `git remote -v`, `git stash list/show *`, `git clean -n/--dry-run *` | allow | Read-only git, so the agent can check things for itself. |
| `Edit(/tests/**)` | allow | Writing property tests in `tests/` is the agent's job. |
| `Edit(/SwarmSwIM/**)` | ask | No simulator edits unless a human asks for a named bug fix, and the agent asks first. |
| `Edit(/CLAUDE.md)`, `Edit(/.claude/**)` | ask | The agent must not change its own rules or permissions without approval. |
| `Edit(/findings/**)` | ask | Findings are reported in the CLI. They are written to a file only when the user wants that. The prompt is the user's confirmation. |
| `Bash(git add/commit/push *)` | ask | Adding, committing and pushing only after asking. |
| `Bash(git checkout/switch/branch/tag/merge/rebase/restore/reset *)` | ask | These change git state, including making the one-fix-per-branch branches. `git branch` and `git tag` cannot be split into list and create by pattern, so they always ask. To list, use `git for-each-ref` / `git rev-parse`. |
| `Bash(git stash)`, `git stash -*`, `git stash push/save/pop/apply/drop/clear/branch/create/store *` | ask | Every stash form that changes something. `stash list` and `stash show` are allowed. |
| `Read`/`Edit(/SwarmSwIM/simv1/**)`, `Bash(*simv1/*)`, `Bash(cd/source/. *simv1*)`, `Bash(rm/mv/git rm *simv1*)` | deny | `simv1` is an upstream venv (macOS, Python 3.12) that the agent must not use or change. Mentioning the name is allowed, for example `grep --exclude-dir=simv1`. |
| `Bash(pip* *install*)`, `Bash(*/pip* *install*)`, `Bash(python* -m pip *install*)`, `Bash(*/python* -m pip *install*)` | deny | No installing packages, so the pinned environment stays reproducible. These patterns cover `pip`, `pip3`, `pip3.11`, `pipx`, `pip -q install`, `pip uninstall`, `.venv/bin/pip …` and `python -m pip …`. They only match at the start of a command, so `grep "pip install" SETUP.md` works. |
| `Bash(python* -m ensurepip*)`, `Bash(*/python* -m ensurepip*)`, `Bash(uv *)`, `Bash(conda *)` | deny | Other ways to install packages. |
| `Bash(sudo *)` | deny | No system changes from an agent. |
| `Bash(git push *--force*)`, `Bash(git push *-f *)`, `Bash(git push *-f)`, `Bash(git push *+*)`, `Bash(git reset *--hard*)`, `Bash(git clean *-*f*)` | deny | Force-push (also with the flag at the end, or a `+branch` refspec), hard reset and `git clean`. These are destructive, so a human runs them. |
| `Edit(/results/**)` | deny | Results of experiments that already ran must not change. Fixes only state whether they *could* change them. |

**Limits.** Bash rules match the command text, not the program. `sh -c '...'`, `git -C . push`, a leading `VAR=...` assignment (it is stripped before matching), or a Python script can get around them. A `Read` deny blocks `cat`, `head` and similar, but not every Bash command. Known false positives: `pip show <package with "install" in its name>` is denied, `git push` to a branch name containing `+` or `-f ` is denied, and `git clean -n` on a path containing an `f` after a `-` is denied. Some `CLAUDE.md` rules cannot be enforced with permissions at all, such as never adding `xfail`/`skip`/`skipif` and never deriving properties from the code. They depend on `CLAUDE.md` and on review (or a hook, see section 6).
