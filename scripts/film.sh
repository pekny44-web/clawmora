#!/usr/bin/env bash
# film.sh - whole episode to one MP4 in one command (18 Dec 2026, his "Prostě aby jel render" 06:34, "Super, ano" 06:35, "Vse" 07:38).
#
#   bash scripts/film.sh <episode folder> [--720]     e.g. bash scripts/film.sh comradeyou/episodes/<slug>
#
# Steps (the recipe in references/openfilm.md "Recipe, whole episode"):
#   1 engine audio -> work/mix.wav; skipped when its inputs are unchanged since the last run (work/film*/audio.key)
#   2 480p: engine animatic -> work/segs480a/ | --720: engine render --res 720 -> work/segs720/ (finished shots are kept)
#   3 openfilm_bridge segs -> work/film/ (480p) or work/film720/ (local files only, so OpenFilm can resume)
#   4 openfilm film render --workers 2 (OPENFILM_VER=x.y.z for another version)
#   5 engine report --video   6 scripts/srt_youtube.py   7 stamped copy for his phone: out/[DRAFT_]<slug>_vo<sha>_<commit>_<res>p.mp4
# Every run appends to LOG.md in the film folder. On a failure it stops, writes the step, the cause and the last finished shot.
# No restart loop: run the same command again after fixing the cause.
# Gates are NOT bypassed: a step refused by its gate stops the run with the gate's reason.
# RM_FILMAUDIO_OLD=1 = step 1 always runs. Old way: the six steps by hand as in references/openfilm.md.
set -uo pipefail
[ $# -ge 1 ] && [ $# -le 2 ] && { [ $# -eq 1 ] || [ "$2" = "--720" ]; } || { sed -n 2,16p "$0"; exit 2; }
P="$(cd "$1" && pwd)" || exit 2
RES=480; [ "${2:-}" = "--720" ] && RES=720
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SLUG="$(basename "$P")"
if [ $RES = 720 ]; then OUT="$P/work/film720"; SEGF=segs720; else OUT="$P/work/film"; SEGF=segs480a; fi
LOG="$OUT/LOG.md"; SEGS="$P/work/$SEGF"
OFVER="${OPENFILM_VER:-0.5.7}"   # pinned: the version tested here; its playwright-core 1.64.1 wants headless shell 1248
export PYTHONHASHSEED=0
# Cloud sandbox: the browser download host is blocked, the installed shell is 1243 (references/openfilm.md step 1).
# On a PC there is no /opt/pw-browsers and OpenFilm downloads its own browser once.
if [ -d /opt/pw-browsers/chromium_headless_shell-1243 ] && [ ! -d /opt/pw-browsers/chromium_headless_shell-1248 ]; then
  mkdir -p "$HOME/pwb" && ln -sfn /opt/pw-browsers/chromium_headless_shell-1243 "$HOME/pwb/chromium_headless_shell-1248"
  export PLAYWRIGHT_BROWSERS_PATH="$HOME/pwb"
fi
mkdir -p "$OUT"
cd "$ROOT"
T0=$(date +%s)
log() { echo "$*" | tee -a "$LOG"; }
lastshot() { ls "$SEGS" 2>/dev/null | grep -E '^[0-9]{4}\.mp4\.ok$' | sort | tail -1 | cut -c1-4; }
nshots() { python3 -c "import json;print(len(json.load(open('$P/story.json'))['shots']))" 2>/dev/null || echo "?"; }
fail() {  # step, exit code, tail of its output
  log "- FAILED at step $1 (exit $2) after $(( $(date +%s) - T0 )) s; last finished shot: $(lastshot || true) of $(nshots)"
  log '```'; tail -n 15 "$OUT/step.out" | tee -a "$LOG"; log '```'
  log "Stopped. Fix the cause, then run the same command again (finished shots and chunks are kept)."
  exit "$2"
}
run() {  # step-name, command...
  local name="$1"; shift; local t=$(date +%s)
  log "- $name: \`$*\`"
  "$@" > "$OUT/step.out" 2>&1; local rc=$?
  [ $rc -eq 0 ] || fail "$name" "$rc"
  log "  ok, $(( $(date +%s) - t )) s"
}
# what the mix is made of: the episode's voice, timing, story, notes on sound, the channel's sound settings and the engine's sound code
audiokey() { cat "$P"/voice.* "$P/timing.json" "$P/story.json" "$P"/credits.md "$ROOT"/comradeyou/gates.json "$ROOT"/engine/audio.py "$ROOT"/engine/sound*.py 2>/dev/null | sha1sum | cut -c1-12; }
log ""
log "## $(date '+%Y-%m-%d %H:%M') $SLUG ${RES}p (HEAD $(git rev-parse --short HEAD 2>/dev/null || echo ?), openfilm@$OFVER)"
AK="$(audiokey)"
if [ "${RM_FILMAUDIO_OLD:-}" != "1" ] && [ -f "$P/work/mix.wav" ] && [ "$(cat "$P/work/film/audio.key" "$P/work/film720/audio.key" 2>/dev/null | grep -c "^$AK$")" -gt 0 ]; then
  log "- 1 audio: inputs unchanged ($AK), work/mix.wav kept"
else
  run "1 audio" python3 -m engine audio "$P"; echo "$AK" > "$OUT/audio.key"
fi
if [ $RES = 720 ]; then run "2 render 720p" python3 -m engine render "$P" --res 720
else run "2 animatic" python3 -m engine animatic "$P"; fi
run "3 segs"     python3 scripts/openfilm_bridge.py segs "$P" "$OUT" --folder "$SEGF"
grep -h "film.html:" "$OUT/step.out" | tee -a "$LOG"
( cd "$OUT" && run "4 film render" npx -y "openfilm@$OFVER" film render --workers 2 ) || exit $?
MP4="$OUT/$(basename "$OUT").mp4"   # OpenFilm names the file after its folder (film.mp4, film720.mp4)
[ -f "$MP4" ] || { echo "no $(basename "$MP4") in $OUT" > "$OUT/step.out"; fail "4 film render (output)" 1; }
log "  film: $MP4"
run "5 report"   python3 -m engine report "$P" --video "$MP4"
grep -h -E "LUFS|dBTP|ERROR|gap" "$OUT/step.out" | head -8 | sed 's/^/  /' | tee -a "$LOG"
run "6 captions" python3 scripts/srt_youtube.py "$P" "$OUT/${SLUG}_youtube.srt"
grep -h "text==script" "$OUT/step.out" | sed 's/^/  /' | tee -a "$LOG"
run "7 stamp"    python3 -c "import sys; sys.path.insert(0, '$ROOT'); from engine.vostamp import stamp; stamp('$MP4', '$P', $RES)"
grep -h "stamped copy" "$OUT/step.out" | sed 's/^/  /' | tee -a "$LOG"
log "- DONE in $(( $(date +%s) - T0 )) s: $MP4"
