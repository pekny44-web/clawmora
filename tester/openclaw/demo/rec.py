# Runs each command for real and records its output lines with timestamps -> JSON (for the demo terminal scenes).
import json, subprocess, sys, time, os
out, cmds = sys.argv[1], json.load(open(sys.argv[2]))
env = dict(os.environ, PATH="/opt/node24/whl/nodejs_wheel/bin:/opt/openclaw/node_modules/.bin:/opt/oshell/usr/bin:" + os.environ["PATH"], NO_COLOR="1")
rec = []
for c in cmds:
    t0 = time.time(); p = subprocess.Popen(c["run"], shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=c.get("cwd", "/root/.openclaw/workspace/reachmora"))
    lines = []
    for ln in p.stdout:
        ln = ln.rstrip("\n")
        if any(k in ln for k in ("SECURITY", "agent-proxy", "Fontconfig")): continue
        lines.append([round(time.time() - t0, 2), ln])
    p.wait(); rec.append({"show": c.get("show", c["run"]), "rc": p.returncode, "lines": lines, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
json.dump(rec, open(out, "w"), indent=1)
print("recorded", len(rec), [r["rc"] for r in rec])
