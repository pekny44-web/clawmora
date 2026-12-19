"""story.json + timing.json -> shot times on the output clock.
Spoken shots cover sentence ranges; a shot with no "s" is silent and inserts a pause (default 1.6 s)
into the timeline at that cut (the voice itself is never edited, only shifted).

3. 12. 2026 (P2, skill kamera-strih-efekty "cut on a word / inserts / J-L"):
- "from": "word" on a spoken shot = the cut falls on that word INSIDE its first sentence (the previous spoken shot covers
  the start of the same sentence). The picture cuts CUT_LEAD (2 frames) before the word's onset, as an editor cuts.
- "cut_shift": seconds = move that cut later (+) or earlier (-) against the voice (max +-0.8 s, the shot keeps >= .5 s).
- "inserts": [{"at": word, "len": s, ...shot spec}] = a cutaway inside the shot; the parent's clock keeps running under it
  (cut away and back, nothing restarts). See Timeline.inserts_of.
- cue "at": "-0.8" = 0.8 s BEFORE the shot's cut (a sound that leads the picture: J cut); "+8" past the shot's end plays
  over the next shot (L cut). Pictures cued outside the shot are not seen."""
import json, math, os
from .kit import FPS
from .timing import norm

TAIL = 1.0
CUT_LEAD = 2 / FPS   # 3. 12. (P2): a cut on a word lands 2 frames before its onset
MIN_SHOT = .5


def fr(t): return round(t * FPS) / FPS


def srange(sh):
    s = sh.get("s")
    if s is None: return None
    if isinstance(s, int): return (s, s)
    return (s[0], s[-1])


class Timeline:
    def __init__(self, story, timing):
        self.story = story; self.T = timing; self.S = {s["i"]: s for s in timing["sentences"]}
        self.warn = []; shots = story["shots"]; n = len(timing["sentences"]); exp = 0
        for k, sh in enumerate(shots):
            r = srange(sh)
            if r is None: continue
            if r[0] != exp and not (sh.get("from") and r[0] == exp - 1): self.warn.append(f"shot {k}: starts at sentence {r[0]}, expected {exp}" + (" (a shot with \"from\" starts in the previous shot's last sentence)" if sh.get("from") else ""))
            exp = r[1] + 1
        if exp != n: self.warn.append(f"shots cover sentences up to {exp - 1}, script has {n - 1}")
        if os.environ.get("RM_SENTCHECK_OLD") != "1":  # 8. 12. (step 0): a sentence the voice does not have used to crash animatic.burn_in (KeyError in sent_span)
            bad = [(k, i) for k, sh in enumerate(shots) if srange(sh) for i in range(srange(sh)[0], srange(sh)[1] + 1) if i not in self.S]
            if bad: raise SystemExit(f"story.json shot {bad[0][0]} uses sentence {bad[0][1]}, but timing.json has sentences 0-{n - 1}"
                                     + (f" ({len(bad)} such references)" if len(bad) > 1 else "") + ": fix \"s\" or record and align the voice again")
        # cut points (voice clock) before each spoken shot
        spoken = [k for k, sh in enumerate(shots) if srange(sh)]
        cut = {}
        for j, k in enumerate(spoken):
            a = srange(shots[k])[0]
            if j == 0 or a not in self.S or (a - 1) not in self.S: cut[k] = 0.0 if j == 0 else self.S.get(a, {"start": 0})["start"] - .2; continue
            e = self.S[a - 1]["end"]; s0 = self.S[a]["start"]
            cut[k] = s0 - .03 if s0 - e < .1 else max((e + s0) / 2, s0 - .35)
        for j, k in enumerate(spoken):  # 3. 12. (P2): "from" = cut on a word inside the sentence
            fw = shots[k].get("from"); a = srange(shots[k])[0]
            if not fw or j == 0: continue
            wt = self.word_time(a, fw)
            if wt is None:  # fall back to the next sentence boundary (the previous shot keeps the whole sentence)
                self.warn.append(f"shot {k}: \"from\" '{fw}' not found in sentence {a}; cutting at the start of sentence {a + 1}")
                if a in self.S and (a + 1) in self.S:
                    e = self.S[a]["end"]; s0 = self.S[a + 1]["start"]; cut[k] = s0 - .03 if s0 - e < .1 else max((e + s0) / 2, s0 - .35)
                continue
            if wt - CUT_LEAD <= cut[spoken[j - 1]] + MIN_SHOT: self.warn.append(f"shot {k}: \"from\" '{fw}' leaves the previous shot under {MIN_SHOT} s; cut ignored"); continue
            cut[k] = wt - CUT_LEAD
        for j, k in enumerate(spoken):  # 3. 12. (P2): "cut_shift" moves the cut against the voice
            sv = float(shots[k].get("cut_shift", 0) or 0)
            if not sv or j == 0: continue
            if abs(sv) > .8: self.warn.append(f"shot {k}: cut_shift {sv:+.2f} s is more than 0.8 s; using {max(-.8, min(.8, sv)):+.2f} (for more, cut on a word with \"from\")")
            sv = max(-.8, min(.8, sv)); lo = cut[spoken[j - 1]] + MIN_SHOT
            hi = (cut[spoken[j + 1]] if j + 1 < len(spoken) else timing["duration"] + TAIL) - MIN_SHOT
            nv = max(lo, min(hi, cut[k] + sv))
            if abs(nv - (cut[k] + sv)) > 1e-6: self.warn.append(f"shot {k}: cut_shift {sv:+.2f} s clipped to {nv - cut[k]:+.2f} s (shots keep >= {MIN_SHOT} s)")
            cut[k] = nv
        # walk shots, accumulate gaps
        self.shots = []; self.gaps = []; G = 0.0; vcur = 0.0
        for k, sh in enumerate(shots):
            r = srange(sh)
            if r is None:
                d = fr(float(sh.get("hold", 1.6))); t0 = vcur + G
                self.gaps.append((vcur, d)); G += d
                self.shots.append(dict(k=k, spec=sh, t0=t0, t1=t0 + d, sents=[], silent=True)); continue
            v0 = cut[k]; nxt = next((cut[j] for j in spoken if j > k), None)
            v1 = nxt if nxt is not None else timing["duration"] + TAIL
            self.shots.append(dict(k=k, spec=sh, t0=v0 + G, t1=None, v1=v1, sents=list(range(r[0], r[1] + 1)), silent=False)); vcur = v1
        for i, s in enumerate(self.shots):
            if s["t1"] is None:
                s["t1"] = self.shots[i + 1]["t0"] if i + 1 < len(self.shots) else s["v1"] + G_after(self.gaps, s["v1"])
        for i, s in enumerate(self.shots):
            s["f0"] = round(s["t0"] * FPS); s["f1"] = round(s["t1"] * FPS)
            if i: s["f0"] = self.shots[i - 1]["f1"]
            if s["f1"] - s["f0"] < 6: self.warn.append(f"shot {s['k']} is only {s['f1'] - s['f0']} frames")
        self.total_frames = self.shots[-1]["f1"]; self.duration = self.total_frames / FPS

    def word_time(self, si, phrase):
        """voice time of the first word of `phrase` in sentence si (exact phrase, then a prefix match); None = not found."""
        if si not in self.S: return None
        target = [norm(w) for w in str(phrase).split() if norm(w)]; ws = self.S[si]["words"]
        if not target: return None
        for j in range(len(ws) - len(target) + 1):
            if [w["n"] for w in ws[j:j + len(target)]] == target: return ws[j]["t"]
        for w in ws:
            if w["n"].startswith(target[0][:5]): return w["t"]
        return None

    def inserts_of(self, i):
        """3. 12. (P2): the cutaways of shot i as shot dicts on the output clock: [{k, spec, t0, t1, f0, f1, sents, parent}].
        Each insert inherits set / time / grade / cast-free fields from the parent unless it sets them; it starts CUT_LEAD
        before its word and lasts "len" s (default 1.2, at least .5), clipped to the parent (min .5 s of parent left
        before and after is NOT required: an insert may end the shot)."""
        sh = self.shots[i]; out = []
        for n, ins in enumerate(sh["spec"].get("inserts") or []):
            sp = {kk: vv for kk, vv in ins.items() if kk not in ("at", "len")}
            for kk in ("set", "time", "grade", "cold", "weather"):
                if kk in sh["spec"] and kk not in sp: sp[kk] = sh["spec"][kk]
            sp.setdefault("kind", "closeup"); sp.setdefault("whip", False); sp.setdefault("drift", True)
            a = self.cue(sh, ins.get("at"), .4) - (CUT_LEAD if isinstance(ins.get("at"), str) and not str(ins.get("at"))[:1] in "+-" else 0)
            d = max(MIN_SHOT, float(ins.get("len", 1.2))); f0 = max(sh["f0"] + 1, round(a * FPS)); f1 = min(sh["f1"], f0 + round(d * FPS))
            if f1 - f0 < round(MIN_SHOT * FPS):
                self.warn.append(f"shot {sh['k']}: insert {n} ('{ins.get('at')}') does not fit in the shot"); continue
            if out and f0 < out[-1]["f1"]: self.warn.append(f"shot {sh['k']}: insert {n} overlaps insert {n - 1}"); continue
            out.append(dict(k=sh["k"], label=f"{sh['k']}.{n + 1}", spec=sp, t0=f0 / FPS, t1=f1 / FPS, f0=f0, f1=f1, sents=sh["sents"], silent=sh["silent"], parent=sh["k"]))
        return out

    def out(self, v):  # voice time -> output time
        return v + G_after(self.gaps, v)

    def sent_span(self, i):
        s = self.S[i]; return self.out(s["start"]), self.out(s["end"])

    def cue(self, shot, at, default=0.0):
        """at: word/phrase from the shot's sentences, a fraction 0-1 of the shot, '+1.5' seconds after start, or None."""
        t0, t1 = shot["t0"], shot["t1"]
        if at is None: return t0 + default
        if isinstance(at, (int, float)): return t0 + (t1 - t0) * float(at) if at <= 1 else t0 + float(at)
        if isinstance(at, str) and at.startswith("+"): return t0 + float(at[1:])
        if isinstance(at, str) and at.startswith("-") and at[1:].replace(".", "", 1).isdigit(): return t0 - float(at[1:])  # 3. 12. (P2): before the cut (J)
        target = [norm(w) for w in str(at).split() if norm(w)]
        for si in shot["sents"]:
            ws = self.S[si]["words"]
            for j in range(len(ws) - len(target) + 1):
                if [w["n"] for w in ws[j:j + len(target)]] == target: return self.out(ws[j]["t"])
        for si in shot["sents"]:  # loose: prefix match on first word
            for w in self.S[si]["words"]:
                if target and w["n"].startswith(target[0][:5]): return self.out(w["t"])
        self.warn.append(f"shot {shot['k']}: cue '{at}' not found in its sentences, using 40%")
        return t0 + (t1 - t0) * .4

    def talk_spans(self, shot, talk):
        if not talk: return []
        ids = shot["sents"] if talk is True else [i for i in talk if i in self.S]
        return [self.sent_span(i) for i in ids]

    def voice_segments(self):
        """[(voice_a, voice_b, out_start)] pieces of the voice between inserted pauses."""
        segs = []; a = 0.0
        for (v, d) in self.gaps:
            if v > a: segs.append((a, v, self.out(a)))
            a = v
        segs.append((a, self.T["duration"], self.out(a) if a > 0 else G_after(self.gaps, 0.0)))
        return segs


def G_after(gaps, v):
    return sum(d for (g, d) in gaps if g <= v + 1e-9)
