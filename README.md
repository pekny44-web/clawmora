# Clawmora

**An OpenClaw director agent that turns a narrated script into a checked shot table for a 2D animated film,
with every tool call sandboxed by NVIDIA OpenShell.**

Entry for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16) (Workshop Wonders,
North Pole Security). Demo video: https://youtu.be/gR14PJRhwmo · Post: https://dev.to/lukas_hudek/an-openclaw-director-agent-that-turns-a-narrated-script-into-a-checked-50-shot-table-sandboxed-by-28mb

![Shots 24-47 of the pilot film, built from the agent's table](tester/openclaw/evidence/2026-12-21_film_shots24-47_clean.jpg)

*Stills of rows 24-47 from the current table (rendered 21 Dec 2026 with `engine stills`, no rulers). The sheets the agent
worked from, with scale rulers and the defects it fixed, are in `tester/openclaw/evidence/`.*

## What it does

A narrated animated film is built from a **shot table**: one row per sentence (or a few sentences that are one action)
that names the set, framing, what changes on the cue word, the act, scale, props, on-screen text and sound. The engine
builds the film from that table, and its checks refuse a bad one. Writing the table by hand is the slowest step of the
whole production.

The agent fills it act by act. It reads the rules and the script, writes rows, runs the engine's checks, renders stills
with scale rulers, looks at them, finds the cause of a defect in the engine code, fixes the row and logs every decision.
What the engine cannot draw, it reports as a `LACK` with the file, instead of working around it.

**Pilot result** (*Tom & Ella*, 93 narrated sentences, 4 min 8 s, 19 Dec 2026):

| | |
|---|---|
| Rows written by the agent | 50 for all 93 sentences (7 acts + 2 fix rounds) |
| `lint-shots` | OK, 0 errors |
| `gcheck` (shot grammar) | 0 errors, 0 warnings |
| Average shot | 5.0 s (1.6-9.0 s), at most 3 shots per set view |
| Engine additions made from the agent's LACK list | 6, each behind an `RM_*_OLD` switch; engine selftest 29/0 in the development repository (its scene list and some motion clips are not in this public copy, so it cannot be re-run here) |
| Metered API cost | $12.73 (Claude Opus 5.5 / Sonnet 5.5); background goal turns not metered |

## How it works

```mermaid
flowchart LR
  T[TASK-ACT*.md<br/>rules + check loop] --> G[OpenClaw Gateway<br/>Goal with token budget]
  G -->|model calls| A[(Anthropic API)]
  G -->|exec / read / edit| S[OpenShell sandbox<br/>/sandbox rw, no network]
  S --> E[engine: lint-shots, build + gcheck, stills --rulers]
  E --> S
  S --> L[shotlist.md + AGENT-LOG.md]
  L --> R[review of the stills -> next task]
```

- **OpenClaw** runs the agent with `sandbox.mode: all`, `backend: openshell`, elevated mode off, GitHub tools and
  sub-agents denied (`tester/openclaw/openclaw.json`).
- **An OpenClaw Goal** (`create_goal` with a token budget, `update_goal` when done) keeps the agent working until the act
  is written, checked and reported; after the model yields, OpenClaw continues the goal in the background.
- **NVIDIA OpenShell** (`tester/openclaw/policy.yaml`): read-only system paths, read-write only `/sandbox` and `/tmp`,
  Landlock `hard_requirement`, uid 1500, no network policies (deny all egress). Credentials, where a sandbox needs them,
  are injected by the supervisor: the workload sees only `openshell:resolve:env:...`.

Recorded in the agent's sandbox (`tester/openclaw/demo/rec_shell.json`):

```
$ openshell sandbox exec oc-58yoc0dm4aj7eblc -- touch /home/sandbox/episodes_write
touch: cannot touch '/home/sandbox/episodes_write': Permission denied
$ openshell logs oc-58yoc0dm4aj7eblc | grep DENIED
... NET:OPEN [MED] DENIED /usr/lib/git-core/git-remote-http(98) -> example.com:443 ...
```

## Quick start

Checks only (no agent, no API key):

```bash
pip install -r requirements.txt
python3 -m engine lint-shots tester/episodes/tom-ella            # -> lint-shots: OK
cp -r tester/episodes/tom-ella /tmp/te
RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep gcheck       # -> gcheck: 0 ERROR(s), 0 WARN(s)
RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots 13,14,15   # contact sheet in /tmp/te/work/
```

`RM_GATE_OLD=1` skips the production approval gates; use it only on a copy.

The full agent run (Linux, Docker, Node 24, an Anthropic API key):

1. `bash tester/openclaw/openshell_up.sh` starts Docker, installs OpenShell 0.1.12 from the GitHub release
   (sha256-checked), starts the gateway, builds the local Ubuntu 24.04 base image and creates a sandbox with the policy.
2. Install OpenClaw 2026.12.16 and the `@openclaw/openshell-sandbox` plugin, use `tester/openclaw/openclaw.json` as
   `~/.openclaw/openclaw.json`, copy `policy.yaml` to `~/.openclaw/policy.yaml`, then `openclaw gateway run`.
3. Copy this repository into the agent workspace (`~/.openclaw/workspace/clawmora`) and run an act:
   `openclaw agent --agent main --model anthropic/claude-opus-5-5 --message-file tester/openclaw/TASK-ACT1.md`.

Only the checks above are reproducible exactly as written. `openshell_up.sh` and `openclaw.json` are the files used in
the author's cloud workspace: they run as root and expect an HTTPS proxy (`HTTPS_PROXY`, `/root/.ccr/ca-bundle.crt`),
the API key in `/root/.config/anthropic_key`, and the absolute paths `/opt/oshell/...` and `/root/.openclaw/policy.yaml`.
On another machine, change those paths first.

## Repository layout

| Path | What |
|---|---|
| `engine/` | the 2D animation engine (Python, Skia): recipes, sets, rigs, checks (`shotlint.py`, `gbuild.py` gcheck) |
| `references/OVLADANI.md`, `references/tom-ella-tester.md` | table syntax and the props / keys of the pilot |
| `comradeyou/A-OBRAZ.md`, `.claude/skills/cy-grammar/` | the picture rules the agent follows |
| `comradeyou/episodes/petrov83/shotlist.md` | the standard table the agent copies the format from |
| `tester/episodes/tom-ella/` | the pilot: script, picture notes, timing, voice, **the agent's `shotlist.md` and `AGENT-LOG.md`** |
| `tester/openclaw/` | task files, OpenClaw config, OpenShell policy and setup script, evidence, demo scripts |

## Disclosure

- **Pre-existing:** the engine and its checks, the pilot's script and picture notes, the voice (Kokoro), and the
  standard table from an earlier episode. **New for the challenge (16-23 Dec 2026):** the OpenClaw workflow, the task
  files, the OpenShell policy and setup, the agent's 50-row table and log, and the 6 engine additions.
- **AI assistance:** Claude (Anthropic) set up the environment, wrote the task files and the engine additions, and
  reviewed the stills; the owner approved each step. Step-by-step log (Czech): `tester/episodes/tom-ella/LOG.md`.
- **Other AI tools:** the character and vehicle reference sheets in `postavy-vozidla/ref_*` were generated with ChatGPT
  (OpenAI) and used as drawing references. "Astra" (ChatGPT, OpenAI) and "Muse" (Meta AI, Meta) in the logs are two more AI
  assistants run by the author, not people: Astra drew the pilot's sets (`engine/tom_ella/hall.py`, `warehouse.py`, `props.py`, delivered 19 Dec), Muse
  supplied the character reference sheets the two figures are built from.
- **Known limits:** the agent did not view every final contact sheet (image budget of the sandboxed session);
  `AGENT-LOG.md` marks each case ("did NOT look"). The pilot is at stage S2 of the production gates (voice not yet
  approved), so the entry is the table, its checks and stills, not a full render of the film.
  Rows 1-2 were written before the progress-bar and lamp keys existed and still show a plain laptop;
  Node 24.19 predates a December Node security release; `openclaw agent exec` (embedded mode) does not use the sandbox,
  only runs through the Gateway do.

Licence: MIT for the code and documents; third-party material in [CREDITS.md](CREDITS.md).
