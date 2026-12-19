#!/usr/bin/env bash
# Backup of an approved episode (9 Dec 2026, Fable §6 items 3 + 7).
# GitHub releases cannot be created from a Claude session (HTTP 403, checked 9 Dec), and the video is too big for git.
# So the repo keeps everything needed to rebuild the final file exactly: story.json, voice, timing (already committed),
# plus here: the mix and stems as AAC and a manifest (engine commit + hash, file hashes, RM_* flags, tool versions).
# The final video itself lives in the conversation (SendUserFile) and on his phone.
#   bash scripts/backup.sh comradeyou/episodes/<slug>      then commit comradeyou/episodes/<slug>/backup/
set -e
P=${1:?usage: scripts/backup.sh comradeyou/episodes/<slug>}
B="$P/backup"; mkdir -p "$B"
[ -f "$P/work/mix.wav" ] && ffmpeg -v error -y -i "$P/work/mix.wav" -c:a aac -b:a 192k "$B/mix.m4a"
for s in voice music sfx ambience; do
  [ -f "$P/work/stem_$s.wav" ] && ffmpeg -v error -y -i "$P/work/stem_$s.wav" -c:a aac -b:a 96k "$B/stem_$s.m4a"
done
PYTHONHASHSEED=0 python3 - "$P" <<'EOF'
import sys, os, json, glob, hashlib, subprocess, datetime
P = sys.argv[1]; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if False else os.getcwd()
from engine.gate import engine_hash, load
sha = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest()[:12]
files = {os.path.basename(f): sha(f) for f in sorted(glob.glob(os.path.join(P, "*"))) if os.path.isfile(f)}
outs = {os.path.basename(f): sha(f) for f in sorted(glob.glob(os.path.join(P, "out", "*.mp4")))}
ff = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.split("\n")[0]
cm = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
kk = os.path.expanduser("~/kokoro/kokoro-v1.0.onnx")
m = dict(date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), commit=cm, engine=engine_hash(), pin=load(P).get("pin"),
         files=files, videos=outs, flags={k: v for k, v in os.environ.items() if k.startswith("RM_")}, ffmpeg=ff,
         kokoro=sha(kk) if os.path.exists(kk) else None)
json.dump(m, open(os.path.join(P, "backup", "manifest.json"), "w"), indent=1)
print("backup ->", os.path.join(P, "backup"), "|", len(files), "files hashed,", len(outs), "videos hashed")
EOF
du -sh "$B"
