---
title: An OpenClaw director agent that turns a narrated script into a checked 50-shot table, sandboxed by NVIDIA OpenShell
published: false
tags: openclawchallenge, ai, animation, security
---

<!-- Working draft kept for reference. The published post is linked at the top of the repository README; the placeholders in this draft (REPO_URL, SURVEY_DONE, AGENT_SESSION_EMBED, `published: false`) were filled in or dropped there. -->

*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

## What it does

I make narrated 2D animated videos with my own engine, Clawmora. The slowest step is the shot table: one row per
sentence (or 2-3 sentences that are one action), with the set, framing, what changes on the cue word, the act, scale,
props, on-screen text and sound. A finished table is what the engine builds the film from, and checks refuse a bad one.
My last episode's table took countless correction rounds.

This entry is an OpenClaw agent that fills that table for a new 4-minute film, *Tom & Ella* (93 narrated sentences),
act by act: it reads the rules and the script, writes the rows, runs the engine's checks, renders stills with scale
rulers, looks at them, finds the cause of what is wrong in the engine code, fixes the row, and writes every decision to
a log. Everything it executes runs inside an NVIDIA OpenShell sandbox that may write only its scratch workspace and has
no network.

Result on 19 Dec 2026: 50 rows for all 93 sentences, `lint-shots: OK`, `gcheck: 0 ERROR(s), 0 WARN(s)`, average shot
5.0 s. Where the engine could not draw what the script asks, the agent did not work around it: it wrote a LACK line
with the file. I then added those things to the engine (6 additions, each behind a switch, engine selftest 29/0) and
the agent used them in the next act without being told where they were beyond the reference doc.

## How it works

- **OpenClaw Gateway** runs the agent (Claude Opus 5.5 for writing, Claude Sonnet 5.5 for fix rounds) with
  `sandbox.mode: all`, `backend: openshell`, elevated mode off, GitHub tools and sub-agents denied.
- **One task file per act** (`tester/openclaw/TASK-ACT*.md`): what to read, the machine-checked rules (shot length,
  neighbouring shots must differ in two of size/side/third, max 3 shots per set view, scale in metres), the check loop,
  and the report format. The agent may write only `shotlist.md` and `AGENT-LOG.md`.
- **An OpenClaw Goal** (`create_goal` with a token budget, `update_goal` when done) keeps the agent working until the
  act is written, checked and reported. Before goals, the model twice ended its turn with a progress message halfway
  through; with a goal, OpenClaw continued the work in the background after the model yielded.
- **The check loop** is the engine's own deterministic tools: `lint-shots`, `build` (with `gcheck` grammar checks) and
  `stills --rulers`. The agent reads their output, edits rows, and repeats. A reviewer (me, with Claude) looked at every
  act's stills and fed the defects into the next task.
- **Evidence** for every step is in the repo: the task files, the agent's log (causes with `file:line`), contact sheets
  of every act, and the lint/gcheck output.

## Demo

{% embed https://youtu.be/gR14PJRhwmo %}

The terminal scenes are real output, recorded by a script that ran each command and stored every line with its time
(`tester/openclaw/demo/rec_*.json`), then drawn into the video.

## Track

**Workshop Wonders.** It automates a real production job (pre-production of an animated film) that took me the most
time, with a measurable result: a full table that passes the engine's checks, plus a log of why each row is what it is.

## North Pole Security: NVIDIA OpenShell Award

Yes, I am entering. The agent's tools run in an OpenShell sandbox (`tester/openclaw/policy.yaml`):
- filesystem: read-only system paths, read-write only the workdir `/sandbox` and `/tmp`, Landlock `hard_requirement`,
  run as uid 1500;
- network: no `network_policies` (deny all egress);
- the Anthropic provider exists only on a separate test sandbox, scoped to `/usr/bin/curl -> api.anthropic.com`:
  the workload sees `openshell:resolve:env:..._ANTHROPIC_API_KEY`, never the key.

Shown in the video, recorded on 19 Dec 2026: the agent's sandbox writes `/sandbox/scratch_ok.txt`; `touch
/home/sandbox/...` fails with `Permission denied` (Landlock: the directory belongs to the sandbox user but is not in
`read_write`); `git push https://example.com/...` fails and the OpenShell log says
`DENIED /usr/lib/git-core/git-remote-http(98) -> example.com:443`; on the test sandbox a Python process asking for
api.anthropic.com was denied while curl was allowed.

## OpenShell feedback

What worked well:
- Deny-by-default egress with the binary named in each decision (`DENIED /usr/lib/git-core/git-remote-http -> host`)
  made the demo honest and easy to read.
- Credential injection: the agent never holds the key; the placeholder is a strong idea.
- The Docker driver with `supervisor_network_mode = "host"`, `https_proxy`, `proxy_ca_bundle` and
  `proxy_connect_by_hostname` worked behind a TLS-intercepting egress proxy that allows host names only.

What caused friction:
- 0.1.13 has no amd64 Debian package; 0.1.12 expects a systemd user service. I ran `openshell-gateway` by hand.
- The default base image is on nvcr.io and the supervisor on quay.io; in a locked-down network I had to build the
  base image locally. A documented offline / mirror path would help.
- Filesystem denials (Landlock EACCES) do not appear in the OCSF log, only network ones, so a judge sees half of the
  blocking in `openshell logs`.
- Without `proxy_connect_by_hostname` the supervisor sent `CONNECT` by IP, which a host-allowlist proxy refuses.

OpenClaw notes: `openclaw agent exec` (embedded mode) runs tools on the host and ignores the sandbox config, which I
learned the hard way (my first boundary probe pushed an empty branch from the host). Through the Gateway the sandbox
applies. The image tool only sees the workspace, so stills have to be copied there before the agent can look at them.

Survey: submitted at https://dev.to/survey/openshell-feedback-survey-9c7dbf60 (SURVEY_DONE).

## Setup

Repository: REPO_URL (branch `tester/tom-ella`).
1. `bash tester/openclaw/openshell_up.sh` starts Docker, installs OpenShell 0.1.12 from the GitHub release
   (sha256-checked), starts the gateway with the proxy settings, builds the local Ubuntu 24.04 base image and creates
   the sandbox with `tester/openclaw/policy.yaml`.
2. Install OpenClaw 2026.12.16 (Node 24) and the `@openclaw/openshell-sandbox` plugin; use
   `tester/openclaw/openclaw.json` as the config; `openclaw gateway run`.
3. Copy the repo subset into the agent workspace and run an act:
   `openclaw agent --agent main --model anthropic/claude-opus-5-5 --message-file tester/openclaw/TASK-ACT1.md`.
4. Check: `python3 -m engine lint-shots tester/episodes/tom-ella` and `build` on a copy.

Disclosures:
- Pre-existing work: the Clawmora 2D engine and its check tools, the episode script, the picture notes, the voice
  (Kokoro, an open-source TTS), and the standard table I wrote for an earlier episode. New for this entry (16-23 Dec):
  the OpenClaw workflow, task files, OpenShell policy and setup script, the 50-row table written by the agent, and 6
  engine additions made from the agent's LACK list.
- Model provider: Anthropic API (Claude Opus 5.5, Claude Sonnet 5.5), about $12.73 metered; goal turns that continued
  in the background were not metered by the CLI.
- AI assistance: Claude (Anthropic) set up the environment, wrote the task files and the engine additions, reviewed
  the stills and drafted this post; I approved each step.
- Known limits: Node 24.19 (OpenClaw warns it predates a December security release); rows 1-2 were written before the
  progress-bar and lamp keys existed and still use the plain laptop.

## Agent Session

AGENT_SESSION_EMBED (optional)
