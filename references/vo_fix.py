import json, numpy as np, soundfile as sf, subprocess, sys, os
R = float(sys.argv[1]); PIN, PPAR = float(sys.argv[2]), float(sys.argv[3]); write = len(sys.argv) > 4
x, sr = sf.read('voice_orig.wav'); S = json.load(open('timing_orig.json'))['sentences']
paras = [p for p in open('script.txt').read().split('\n') if p.strip() and not p.startswith('#')]
ends = set(); i = 0
for p in paras:
    while i < len(S) and S[i]['text'].strip() in p: i += 1
    ends.add(i - 1)
env = np.sqrt(np.convolve(x ** 2, np.ones(int(.02 * sr)) / int(.02 * sr), 'same'))
bnd = [0]
for j in range(len(S) - 1):
    a, b = S[j]['end'], S[j + 1]['start']; lo, hi = int((min(a, b) - .08) * sr), int((max(a, b) + .08) * sr)
    bnd.append(lo + int(np.argmin(env[lo:hi])))
bnd.append(len(x)); out = []; total_add = 0
for j, s in enumerate(S):
    seg = x[bnd[j]:bnd[j + 1]]; w = len(s['text'].split()); d = s['end'] - s['start']; rate = w / max(d, .05)
    if w >= 3 and rate > R:
        f = max(.8, R / rate)  # tempo factor < 1 = slower
        if write:
            sf.write('/tmp/vs/a.wav', seg, sr)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/vs/a.wav', '-af', f'rubberband=tempo={f}:pitch=1:transients=smooth:formant=preserved', '/tmp/vs/b.wav'], check=True)
            seg, _ = sf.read('/tmp/vs/b.wav')
        else: total_add += len(seg) / sr * (1 / f - 1)
    out.append(seg)
    if j < len(S) - 1:
        g = S[j + 1]['start'] - s['end']; tgt = PPAR if j in ends else PIN
        if g < tgt:
            n = int((tgt - max(g, 0)) * sr); total_add += n / sr
            if write: out.append(np.zeros(n))
if write:
    y = np.concatenate(out); sf.write('voice.wav', y, sr); print('voice', round(len(y) / sr, 1), 's')
else: print('estimated voice', round(len(x) / sr + total_add, 1))
