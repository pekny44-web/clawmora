"""Frame rendering: per-shot MP4 segments in parallel (resumable), contact sheets, concat."""
import gc, hashlib, json, math, os, random, subprocess, sys, time
import numpy as np, skia
from .kit import *
from .timeline import Timeline
from .timing import load_audio
from . import shots as SH
from . import animatic as _AN
from . import camx as _CAMX

_G = {}


class Env:
    """Voice loudness on the output clock -> mouth shapes (open/mid/closed held 3 frames)."""
    def __init__(self, tl, voice_path, cache=None):
        self.lead = int(round(float((getattr(tl, "story", None) or {}).get("mouth_lead", 0))))  # 7. 12.: story "mouth_lead": frames the mouth runs ahead of the voice (animation habit: 1-2; measured lag without it ~1 frame)
        ver_ = 1 if os.environ.get("RM_MOUTH_OLD") == "1" else 2  # 9. 12.: closures (M / B / P) - an older cache is computed again
        if cache and os.path.exists(cache):
            c_ = json.load(open(cache))
            if isinstance(c_, dict) and c_.get("v") == ver_ and c_.get("fps", 30) == FPS: self.track = c_["track"]; return
            if isinstance(c_, list) and ver_ == 1 and FPS == 30: self.track = c_; return
        x = load_audio(voice_path, 16000); sr = 16000; N = tl.total_frames; hop = sr / FPS
        rms = np.zeros(N); hf = np.ones(N)
        for (a, b, o) in tl.voice_segments():
            seg = x[int(a * sr):int(b * sr)]; f0 = int(round(o * FPS)); n = int(len(seg) / hop)
            for i in range(n):
                f = f0 + i
                if 0 <= f < N:
                    q = seg[int(i * hop):int((i + 1) * hop)]; rms[f] = np.sqrt(np.mean(q ** 2) + 1e-12)
                    S_ = np.abs(np.fft.rfft(q * np.hanning(len(q)))) ** 2; fq_ = np.fft.rfftfreq(len(q), 1.0 / sr)
                    hf[f] = S_[fq_ > 1000].sum() / (S_.sum() + 1e-12)  # share of energy above 1 kHz
        m = np.percentile(rms[rms > 0], 97) if (rms > 0).any() else 1.0; out = []; cur = 'closed'; held = 3
        new_ = os.environ.get("RM_MOUTH_OLD") != "1"
        # 9. 12. (measured on synthetic VO with phoneme times): M / B / P closed the mouth in only ~20 % of cases - the 3-frame
        # hold skipped short closures and a hummed m is loud. Lip-sync practice: every M / B / P shows a closed mouth, even
        # for 1-2 frames. Now a frame is a closure when (1) it is a sharp loudness dip between louder frames (a stop: p, b) or
        # (2) it is voiced but has almost nothing above 1 kHz (a nasal murmur: m, also n, drawn nearly closed anyway).
        # A closure overrides the hold; RM_MOUTH_OLD=1 = loudness only.
        hold_ = 3 if FPS >= 30 or os.environ.get('RM_FPS24FIX_OLD') == '1' else max(2, int(round(.1 * FPS)))  # 9. 12.: ~0.1 s at any frame rate
        clo = np.zeros(N, bool)
        if new_:
            vc_ = rms > .08 * m  # thresholds from this recording (a room, noise and a mic change the absolute numbers)
            ht_ = min(.08, float(np.percentile(hf[vc_], 12))) if vc_.sum() > 20 else .05
            for f in range(N):
                v = rms[f]; lo_ = min(rms[max(0, f - 3):f].max(initial=0), rms[f + 1:f + 4].max(initial=0))
                if v < .35 * m and lo_ > .3 * m and v < .55 * lo_: clo[f] = True
                if .08 * m < v < .7 * m and hf[f] < ht_: clo[f] = True
        for f, v in enumerate(rms):
            tgt = 'open' if v > .45 * m else 'mid' if v > .14 * m else 'closed'
            if clo[f]: cur = 'closed'; held = hold_; out.append(cur); continue  # free to open again right after
            if tgt != cur and held >= hold_: cur = tgt; held = 0
            held += 1; out.append(cur)
        self.track = out
        if cache:
            # 16 Dec (Muse): parallel bridge servers shared one .tmp name -> one os.replace lost the file; now a tmp per process (RM_MOUTHTMP_OLD=1 = shared)
            tmp_ = cache + (".tmp" if os.environ.get("RM_MOUTHTMP_OLD") == "1" else f".{os.getpid()}.tmp")
            json.dump(out if ver_ == 1 else {"v": ver_, "fps": FPS, "track": out}, open(tmp_, "w")); os.replace(tmp_, cache)

    def mouth(self, t):
        f = int(round(t * FPS)) + self.lead; return self.track[f] if 0 <= f < len(self.track) else 'closed'


def load_project(P):
    story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
    timing = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))
    tl = Timeline(story, timing)
    # 9. 12. (audit): a cast entry with "char" but no "rig" silently fell back to the old gliding rig (keys.json of Tunnel 57: all 8).
    # A full-body charfmt figure IS the adult rig; RM_AUTORIG_OLD=1 = old behaviour
    raw_ = {k: (dict(v, rig="adult") if isinstance(v, dict) and v.get("char") and "rig" not in v and os.environ.get("RM_AUTORIG_OLD") != "1" else v)
            for k, v in story.get("cast", {}).items()}
    cast = {k: make_look(v) for k, v in raw_.items()}
    for sh in story["shots"]:  # validate cast ids early
        ids = [d.get("id") for d in sh.get("chars", [])] + [sh.get("who")] + [sh.get(s, {}).get("who") for s in ("left", "right")]
        for i in ids:
            if i and i not in cast: raise SystemExit(f"shot uses unknown cast id '{i}'. Cast: {', '.join(cast)}")
    return story, tl, cast


def voice_path(P):
    for f in sorted(os.listdir(P)):
        if f.lower().startswith("voice.") or f.lower().startswith("voiceover."): return os.path.join(P, f)
    raise SystemExit("no voice.* file in project folder")


def setup(P):
    if _G.get("P") == P: return
    story, tl, cast = load_project(P); os.makedirs(os.path.join(P, "work"), exist_ok=True)
    env = Env(tl, voice_path(P), os.path.join(P, "work", "mouth.json"))
    _G.update(P=P, story=story, tl=tl, cast=cast, env=env)
    from .ontext import carry as _carry; _carry(tl)  # 14. 12.: scene texts carried over the cut (RM_TEXTCARRY_OLD=1 = no)
    _AN.register(story, tl)  # 3. 12. (P1): placeholders for unknown sets / icons - animatic only


WORLD = ("wide", "dialogue", "walk", "closeup", "skyline", "crowd", "map")
DEFAULT_SET = dict(wide="office", dialogue="office", walk="street", closeup="office", skyline="skyline", crowd="void", map="map")


TRANS_N = dict(fade=14, dip=10, slow=36)  # 28. 11.: "slow" = long dissolve for a jump in time (1985 -> 1988)


def trans_of(tl, i):
    """Transition INTO shot i: its own "trans", else the story's "trans_default" between two world shots in the same place."""
    if i <= 0 or i >= len(tl.shots): return None
    sp = tl.shots[i]["spec"]; pv = tl.shots[i - 1]["spec"]
    if "trans" in sp: return sp["trans"] if sp["trans"] in TRANS_N else None
    if sp.get("kind") == "title" or pv.get("kind") == "title" or pv.get("polaroid"): return None
    d = tl.story.get("trans_default")
    return d if d in TRANS_N and sp.get("kind", "wide") in WORLD and pv.get("kind", "wide") in WORLD else None


def whip_flags(tl):
    """Whip pans only on a change of place between two world shots (or into/out of a map or skyline).
    Graphics shots (icon, list, counter, chart, versus, table, title) hard-cut. "whip": true/false overrides."""
    out = []
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; n = tl.shots[i + 1]["spec"] if i + 1 < len(tl.shots) else None; auto = False
        if n and sp.get("kind", "wide") in WORLD and n.get("kind", "wide") in WORLD:
            a = sp.get("set", DEFAULT_SET[sp.get("kind", "wide")]); b = n.get("set", DEFAULT_SET[n.get("kind", "wide")])
            auto = a != b or "map" in (sp.get("kind"), n.get("kind")) or "skyline" in (sp.get("kind"), n.get("kind"))
        if (tl.story.get("camera") or {}).get("whip") is False: auto = False  # 3. 12. (P6): story "camera": {"whip": false} = clean cuts between places ("whip": true on a shot still forces one)
        ends_ins = any(d_["f1"] >= s["f1"] for d_ in tl.inserts_of(i)) if sp.get("inserts") else False  # 3. 12. (P2): a shot that ends on an insert hard-cuts out
        out.append(bool(sp.get("whip", auto)) and not sp.get("polaroid") and not (n and trans_of(tl, i + 1)) and not ends_ins)
    return out


class Frame:
    """Per-shot frame buffers: the main frame plus scratch buffers for the light and glow maps and the character layer."""
    def __init__(self):
        self.buf, self.surf = np_surface(); self.mbuf, self.msurf = np_surface(); self.gbuf, self.gsurf = np_surface()
        self.lbuf, self.lsurf = np_surface(); self.frozen = None; self.hero = None

    def image(self): return np_image(self.buf.copy())


def _cam(c, z, fx, fy, rot, dx=0.0, dy=0.0):
    c.save(); c.scale(OS, OS); c.translate(W / 2 + dx, H / 2 + dy); c.scale(z, z); c.rotate(rot); c.translate(-fx, -fy)


LIGHT_SAMPLING = LINEAR
try:  # OpenCV warps (26. 11. 2026): bilinear camera moves of the baked background / light maps, ~10x faster than skia on the CPU
    import cv2; cv2.setNumThreads(1); CV = os.environ.get("RM_CV", "1") != "0"
except Exception: cv2 = None; CV = False


def cam_affine(z, fx, fy, rot, dx=0.0, dy=0.0, ox=0.0, oy=0.0):
    """The _cam transform + drawImage at (-PADX, -PADY) as a cv2 2x3 matrix (pixel-centre convention), output origin shifted by ox, oy."""
    a = math.radians(rot); A = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * (OS * z)
    b = OS * np.array([W / 2 + dx, H / 2 + dy]) - A @ np.array([fx + SH.PADX, fy + SH.PADY])
    b = b + A @ np.array([.5, .5]) - .5 - np.array([ox, oy])
    return np.hstack([A, b[:, None]]).astype(np.float64)


def _arr(shot, name):
    """numpy pixels of a baked shot image (cached per image object)."""
    img = getattr(shot, name, None)
    if img is None: return None
    ck = getattr(shot, '_arrc', None)
    if ck is None: ck = shot._arrc = {}
    if ck.get(name, (None,))[0] is not img: ck[name] = (img, np.ascontiguousarray(img.toarray(colorType=N32, alphaType=skia.kPremul_AlphaType)))
    return ck[name][1]


def light_layer(shot, fr_, z, fx, fy, rot, dx, dy):
    """Light the character layer inside its bounding box only (multiply by the light map, add glow where opaque),
    then composite it over the already-lit background. Same result as lighting the whole frame, ~3x cheaper."""
    al = fr_.lbuf[..., 3]; rows = np.flatnonzero(al.any(1))
    if not len(rows): return
    cols = np.flatnonzero(al[rows[0]:rows[-1] + 1].any(0)); y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    L = fr_.lbuf[y0:y1, x0:x1]; x = L[..., :3].astype(np.uint16); a16 = L[..., 3:4].astype(np.uint16)
    clip = skia.Rect(x0, y0, x1, y1)
    for img, surf, arr, base, nm in ((shot.mask, fr_.msurf, fr_.mbuf, 255, 'mask'), (shot.glow, fr_.gsurf, fr_.gbuf, 0, 'glow')):
        if img is None: continue
        if CV:  # warp only the character's bounding box
            r = cv2.warpAffine(_arr(shot, nm), cam_affine(z, fx, fy, rot, dx, dy, x0, y0), (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=(base, base, base, 255))[..., :3]
        else:
            cc = surf.getCanvas(); cc.save(); cc.clipRect(clip); cc.clear(C((base, base, base))); _cam(cc, z, fx, fy, rot, dx, dy)
            cc.drawImage(img, -SH.PADX, -SH.PADY, LIGHT_SAMPLING); cc.restore(); cc.restore()
            r = arr[y0:y1, x0:x1, :3]
        if base: x *= r; x += 127; x //= 255
        else: g = r.astype(np.uint16) * a16; g >>= 10; x += g  # bulbs only tint characters (1/4): no white blobs on people in front of lamps
    B = fr_.buf[y0:y1, x0:x1, :3].astype(np.uint16); B *= (255 - a16); B += 127; B //= 255; x += B
    np.minimum(x, 255, out=x); fr_.buf[y0:y1, x0:x1, :3] = x


def far_layer(shot, fr_, cam, rot, dx, dy):
    """3. 12. (P5): the far plane (sky / window view) under the room, moved by k of the room camera's change from the
    shot's middle frame. Window shape = room camera; content = far camera. Only inside the far region's bounding box."""
    from . import multiplane as _MP
    from . import depth as _DP
    k, fimg, fal = shot.far
    if getattr(shot, "_far_ref", None) is None:
        z0, fx0, fy0, _ = shot.camera(.5)
        shot._far_ref = _DP.bg_cam(z0, fx0, fy0) if shot.kind in ("closeup", "medium", "ots") else (z0, fx0, fy0)
    if _MP.same(_MP.far_cam(cam, shot._far_ref, k), cam) and abs(dx) < .01 and abs(dy) < .01: return  # at the reference the plate already shows it
    a = cv2.warpAffine(fal, cam_affine(*cam, rot, dx, dy), (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    rows = np.flatnonzero(a.any(1))
    if not len(rows): return
    cols = np.flatnonzero(a[rows[0]:rows[-1] + 1].any(0)); y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    st_ = shot.tl.story if hasattr(shot.tl, "story") else {}
    pts = [(x_ / OS, y_ / OS) for x_ in (x0, x1) for y_ in (y0, y1)]  # the lag is measured where the far plane is seen
    fc = _MP.far_cam(cam, shot._far_ref, k, float(shot.spec.get("multiplane_max", st_.get("multiplane_max", _MP.MAX_SHIFT))), pts)
    fr = cv2.warpAffine(fimg, cam_affine(*fc, rot, dx * k, dy * k, x0, y0), (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)[..., :3].astype(np.int32)
    B = fr_.buf[y0:y1, x0:x1, :3].astype(np.int32); A = a[y0:y1, x0:x1, None].astype(np.int32)
    B += ((fr - B) * A + 127) // 255; fr_.buf[y0:y1, x0:x1, :3] = B.astype(np.uint8)


def draw_frame(shot, fr_, f, whip_in, whip_out):
    """Draw frame f of a shot into fr_.buf (HxWx4 uint8, native skia order)."""
    c = fr_.surf.getCanvas(); t = f / FPS; u = (f - shot.f0) / max(shot.f1 - shot.f0 - 1, 1)
    z, fx, fy, rot = shot.camera(u); wx = sig = 0
    if whip_out and shot.f1 - f <= 5: wx = -((6 - (shot.f1 - f)) ** 2) * 34; sig = (6 - (shot.f1 - f)) * 16
    if whip_in and f - shot.f0 < 4: wx = (4 - (f - shot.f0)) ** 2 * 52; sig = (4 - (f - shot.f0)) * 18
    shx = shy = 0
    for st in shot.shakes:
        if st <= t < st + .35: d = 1 - (t - st) / .35; shx += 16 * d * math.sin(t * 90); shy += 12 * d * math.cos(t * 77)
    pol = shot.pol
    if pol and t >= pol["t"] and fr_.frozen is not None:
        img = fr_.frozen
    else:
        dx, dy = wx + shx, shy
        vm_, vhx_, vhy_ = shot.vertigo(t) if hasattr(shot, "vertigo") else (1.0, 0.0, 0.0)
        vsx_, vsy_ = (vhx_ - fx) * z + W / 2, (vhy_ - fy) * z + H / 2  # the subject's head on screen (design px)
        if getattr(shot, "lit", None) is not None:  # fast path: lighting baked into the background
            from . import depth as _DP
            zb, fxb, fyb = _DP.bg_cam(z, fx, fy) if shot.kind in ("closeup", "medium", "ots") else (z, fx, fy)  # 28. 11.: blurred room behind a near figure moves less (parallax)
            if vm_ != 1.0: zb, fxb, fyb = _CAMX.scale_about(zb, fxb, fyb, vsx_, vsy_, vm_)  # 3. 12. (P3): vertigo - the room scales about the subject's head
            if CV:
                cv2.warpAffine(_arr(shot, 'lit'), cam_affine(zb, fxb, fyb, rot, dx, dy), (OW, OH), dst=fr_.buf, flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 255))
                if getattr(shot, "far", None) is not None: far_layer(shot, fr_, (zb, fxb, fyb), rot, dx, dy)
                _cam(c, *((zb, fxb, fyb) if vm_ != 1.0 else (z, fx, fy)), rot, dx, dy)
            else: c.clear(C((0, 0, 0))); _cam(c, zb, fxb, fyb, rot, dx, dy) if vm_ != 1.0 else _cam(c, z, fx, fy, rot, dx, dy); c.drawImage(shot.lit, -SH.PADX, -SH.PADY, LINEAR)
            shot.atmo_back(c, t); c.restore()
            lc = fr_.lsurf.getCanvas(); lc.clear(C((0, 0, 0), 0)); _cam(lc, z, fx, fy, rot, dx, dy)
            shot.back_props(lc, t)
            shot.draw_layer(lc, t); lc.restore(); light_layer(shot, fr_, z, fx, fy, rot, dx, dy)
        elif vm_ != 1.0 and type(shot).world is SH.Shot.world:  # 3. 12. (P3): vertigo without baked light - room and figures on two cameras
            c.clear(C((0, 0, 0))); _cam(c, *_CAMX.scale_about(z, fx, fy, vsx_, vsy_, vm_), rot, dx, dy); shot.draw_bg(c); shot.atmo_back(c, t); c.restore()
            _cam(c, z, fx, fy, rot, dx, dy); shot.back_props(c, t); shot.draw_layer(c, t); c.restore()
        else:
            c.clear(C((0, 0, 0))); _cam(c, z, fx, fy, rot, dx, dy); shot.world(c, t); c.restore()
        if getattr(shot, "lit", None) is not None: pass
        elif shot.mask is not None:
            mc = fr_.msurf.getCanvas(); mc.clear(C((255, 255, 255))); _cam(mc, z, fx, fy, rot, dx, dy); mc.drawImage(shot.mask, -SH.PADX, -SH.PADY, LINEAR); mc.restore()
            multiply_into(fr_.buf, fr_.mbuf)
        if shot.glow is not None and getattr(shot, "lit", None) is None:
            gc = fr_.gsurf.getCanvas(); gc.clear(C((0, 0, 0))); _cam(gc, z, fx, fy, rot, dx, dy); gc.drawImage(shot.glow, -SH.PADX, -SH.PADY, LINEAR); gc.restore()
            add_into(fr_.buf, fr_.gbuf)
        _cam(c, z, fx, fy, rot, dx, dy)
        from . import gobo as _GB; _GB.draw(shot, c)  # 14. 12.: window light from an unseen window, before the foreground (RM_GOBO_OLD=1 = none)
        shot.over(c, t)
        if os.environ.get("RM_RULERS") == "1":  # 8. 12. (Fable workflow item 4): stills --rulers, scale against the door
            from . import scale as _SC; _SC.draw_rulers(shot, c, t)
        c.restore()
        st0_ = shot.tl.story if hasattr(shot.tl, "story") else {}
        from . import period_look as _PLK  # 8. 12.: bright palette halves the focus darkening
        if shot.actors and not shot.card and shot.spec.get("focus_spot", st0_.get("focus_spot", shot.kind == "wide")):  # 28. 11.: value hierarchy - the frame darkens away from the main figure
            fa = shot.actor(shot.spec.get("focus")) if shot.spec.get("focus") else shot.actors[0]
            hx_, hy_ = getattr(fa, "head", (getattr(fa, "cur_x", 960), 500))
            sx_, sy_ = (hx_ - fx) * z + W / 2, (hy_ + 120 - fy) * z + H / 2
            sh_ = skia.GradientShader.MakeRadial(skia.Point(sx_ * OS, sy_ * OS), 1100 * OS, [skia.Color(0, 0, 0, 0), skia.Color(0, 0, 0, 0), skia.Color(10, 6, 12, int({'high': 30, 'mid': 70, 'low': 150}.get(shot.key_mode(), 70) * (.5 if _PLK.bright_on(st0_) else 1.0)))], [0.0, {'high': .55, 'mid': .42, 'low': .3}.get(shot.key_mode(), .42), 1.0])
            c.save(); c.drawPaint(skia.Paint(Shader=sh_)); c.restore()
        if shot.spec.get("fg"):  # 28. 11.: foreground overlay with a stronger camera (parallax)
            from . import depth as _DP
            zf, fxf, fyf = _DP.fg_cam(z, fx, fy)
            if vm_ != 1.0: zf, fxf, fyf = _CAMX.scale_about(zf, fxf, fyf, vsx_, vsy_, 1.0 / vm_)  # the foreground goes the other way
            _cam(c, zf, fxf, fyf, rot, dx, dy); _DP.draw_fg(c, shot.spec); c.restore()
        if not shot.card: finish(fr_.buf, bloom=0.0 if _AN.ON else .4, vig=min(.95, shot.vig * {'high': .7, 'mid': 1.0, 'low': 1.35}.get(shot.key_mode(), 1.0)), grade=getattr(shot, 'grade', None))  # 28. 11.: key mode -> vignette
        from . import filmlook as _FL
        lk_ = _FL.look_of(shot) if not shot.card and not _AN.ON else None  # 3. 12. (P1): the animatic has no grain / paper boil
        if lk_ != "orwo" and not shot.card and not _AN.ON and shot.spec.get("paper", (shot.tl.story if hasattr(shot.tl, "story") else {}).get("paper")): _FL.paper(fr_.buf, f, float(shot.spec.get("paper_strength", 1.0)))  # 28. 11.: paper tooth that boils on threes
        if lk_ == "orwo": _FL.orwo(fr_.buf, f, float(shot.spec.get("film_strength", 1.0)))  # 28. 11.: memory on East German home-movie film
        c.save(); c.scale(OS, OS); shot.screen(c, t)
        st_ = shot.tl.story
        if st_.get("captions") and not shot.card and not (pol and t >= pol["t"]) and not shot.spec.get("no_captions"):
            from .captions import draw as cap_draw
            cap_draw(c, shot.tl, t, st_.get("captions_style"))
        if _AN.ON: _AN.burn_in(c, shot, t)
        c.restore(); img = None
        if pol and t >= pol["t"]:
            fr_.frozen = fr_.image(); a = shot.actor(pol.get("who"))
            fr_.hero = ((a.head[0] - fx) * z + W / 2, (a.head[1] + 60 - fy) * z + H / 2) if a else (W / 2, H / 2)
            img = fr_.frozen
    if img is not None:
        c.clear(C((12, 12, 22))); k = ease_out((t - pol["t"]) / .32)
        c.save(); c.scale(OS, OS); c.translate(W / 2, H / 2 - 56 * k); c.rotate(-4.0 * k); sc = 1 - .33 * k; c.scale(sc, sc)
        if shot.tl.story.get("soft_shadows", True) is not False:  # real blurred shadow (analytic round-rect blur, cheap)
            sp_ = fp((0, 0, 0), 150); sp_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-W / 2 - 44 + 22, -H / 2 - 44 + 30, W / 2 + 44 + 22, H / 2 + 170 + 30), 14, 14), sp_)
        else:
            for i, a_ in enumerate((40, 30, 22)):  # soft drop shadow without a full-frame blur
                o = 14 + i * 10; c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-W / 2 - 44 + o, -H / 2 - 44 + o, W / 2 + 44 + o, H / 2 + 170 + o), 12, 12), fp((0, 0, 0), a_))
        c.drawRect(skia.Rect(-W / 2 - 44, -H / 2 - 44, W / 2 + 44, H / 2 + 170), fp('#F7F2E6'))
        c.drawImageRect(img, skia.Rect(-W / 2, -H / 2, W / 2, H / 2), LINEAR)
        c.drawRect(skia.Rect(-W / 2, -H / 2, W / 2, H / 2), ink(4, INK, 160))
        hx_, hy_ = fr_.hero; hx_ -= W / 2; hy_ -= H / 2
        if t > pol["t"] + .3:
            cu = min((t - pol["t"] - .3) / .4, 1); r_ = skia.Path(); r_.addArc(skia.Rect(hx_ - 190, hy_ - 200, hx_ + 200, hy_ + 260), -110, 352.0 * ease(cu)); c.drawPath(r_, ink(18, RED))
        if t > pol["t"] + .68 and pol.get("caption"):
            cap = pol["caption"]; label(c, cap, -W / 2 + 40, H / 2 + 128, fit_size(cap, 118, W - 80, FONT_HAND), RED, font=FONT_HAND, skew=0, alpha=min((t - pol["t"] - .68) / .12, 1))
        c.restore(); fl = max(0, 1 - (t - pol["t"]) / .22)
        if fl > 0: c.drawRect(skia.Rect(0, 0, W, H), fp('#FFFFFF', 255 * fl))
    if sig > 0: hblur(fr_.buf, sig)
    tf_ = getattr(shot.tl, "total_frames", 0) or 0
    if tf_ and f >= tf_ - FPS and os.environ.get("RM_TAILFADE_OLD") != "1":  # 9. 12. (Fable §6 item 12): the picture fades to black over the last second
        k_ = max(0.0, (tf_ - 1 - f) / FPS); fr_.buf[..., :3] = (fr_.buf[..., :3].astype(np.float32) * (k_ * k_)).astype(np.uint8)
    fr_.buf[..., 3] = 255


def _engine_hash():
    """1. 12. 2026 (plan etapa 0): fingerprint of the engine code + look switches. Part of every segment hash, so a changed
    engine re-renders its shots by itself (rule 27 used to say: delete work/segs by hand). RM_SEG_HASH_OLD=1 = old key."""
    if os.environ.get("RM_SEG_HASH_OLD") == "1": return ""
    root = os.path.dirname(os.path.abspath(__file__)); hh = hashlib.sha1()
    for fn in sorted(os.listdir(root)):
        if fn.endswith(".py"): hh.update(fn.encode()); hh.update(open(os.path.join(root, fn), "rb").read())
    for k in sorted(os.environ):  # look switches (RM_*_OLD, RM_*_FAST ...) change pixels too; size / jobs / paths do not
        if k.startswith("RM_") and k not in ("RM_RES", "RM_MAX_MB", "RM_MODELS", "RM_SEG_HASH_OLD", "RM_JOBS"): hh.update(f"{k}={os.environ[k]}".encode())
    if os.environ.get("RM_SEGLOOK_OLD") != "1":  # 14. 12. (Muse's audit): engine/data (verbs, coats, faces, chars ...) changes pixels too
        dd = os.path.join(root, "data")
        for r_, dirs, files in os.walk(dd):
            dirs.sort()
            for fn in sorted(files):
                fp_ = os.path.join(r_, fn); hh.update(os.path.relpath(fp_, dd).encode()); hh.update(open(fp_, "rb").read())
    return hh.hexdigest()[:12]


# 14. 12. (Muse's audit): story keys that only change sound or the file name; every other top-level key (look, palette,
# accent, film_grain, outline, rim, boil ...) goes into the segment hash, so a new key is safe by default. RM_SEGLOOK_OLD=1 = old key.
_STORY_NOPIC = {"shots", "cast", "title", "mood", "mood_sections", "music", "music_playlist", "music_files", "music_dynamics", "ambience", "voice_fx", "riser"}


def _story_look(tl):
    return {k: v for k, v in tl.story.items() if k not in _STORY_NOPIC}


ENGINE_HASH = _engine_hash()


_ARTFP = {}


def _art_fp(tl):
    """8. 12. 2026 (Muse's v10 audit): the art folders' files (name, size, mtime) - a redrawn plate or a new assets.json
    used to serve the old segment."""
    from . import art as _AR
    try: ds = tuple(_AR.art_dirs(tl.story, _G.get("P")))
    except Exception: return None
    if ds in _ARTFP: return _ARTFP[ds]
    h = hashlib.md5()
    for d in ds:
        for root, dirs, files in os.walk(d):
            dirs.sort()
            for f in sorted(files):
                try: st = os.stat(os.path.join(root, f)); h.update(f"{os.path.relpath(os.path.join(root, f), d)}|{st.st_size}|{st.st_mtime_ns}\n".encode())
                except OSError: pass
    _ARTFP[ds] = h.hexdigest()[:12]; return _ARTFP[ds]


def _cast_used(tl, spec):
    """8. 12. 2026 (Muse's v10 audit): the cast entries a shot names - a changed coat / hat / colour used to serve the old segment."""
    cast = tl.story.get("cast") or {}; ids = set()
    def walk(o):
        if isinstance(o, str):
            if o in cast: ids.add(o)
        elif isinstance(o, dict):
            for v in o.values(): walk(v)
        elif isinstance(o, (list, tuple)):
            for v in o: walk(v)
    walk(spec)
    return {k: cast[k] for k in sorted(ids)}


def seg_hash(tl, i, whips):
    s = tl.shots[i]; prev = whips[i - 1] if i else False
    nb = [tl.shots[j]["spec"] if 0 <= j < len(tl.shots) and trans_of(tl, max(j, i)) else None for j in (i - 1, i + 1)]
    h = json.dumps([s["spec"], s["f0"], s["f1"], whips[i], prev, VERSION, trans_of(tl, i), trans_of(tl, i + 1), nb, tl.story.get("grade"), tl.story.get("grade_sections"), tl.story.get("captions"), tl.story.get("captions_style")] + ([tl.story.get("camera"), tl.story.get("drift")] if (tl.story.get("camera") or "drift" in tl.story) else []) + ([ENGINE_HASH] if ENGINE_HASH else []) + ([] if os.environ.get("RM_SEGHASH_OLD") == "1" else [_cast_used(tl, s["spec"]), _art_fp(tl) if s["spec"].get("kind") == "art" else None]) + ([] if os.environ.get("RM_SEGLOOK_OLD") == "1" else [_story_look(tl)]), sort_keys=True, default=str)
    return hashlib.md5(h.encode()).hexdigest()[:12]


# 29. 11.: RGB -> YUV with the BT.709 matrix and tagged as such. ffmpeg's default was BT.601 untagged; YouTube and players read
# HD video as BT.709, so the colours came out slightly shifted (blues bluer, warm accents duller). RM_BT601=1 = old.
BT709 = [] if os.environ.get("RM_BT601") == "1" else ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
VERSION = ("rm8" if os.environ.get("RM_SHOULDER_OLD") == "1" else "rm9")  # 29. 11.: + sloped shoulders, arm from under the shoulder (RM_SHOULDER_OLD=1 = rm8 look); rm8: 29. 11.: + hands (curled grouped fingers, tapered palm, shape blending, gesture carry-over)
SEGS = ("segs" if RES == 1080 else f"segs{RES}") + ("a" if _AN.ON else "")  # 3. 12. (P1): the animatic keeps its own segments


def _review_tc(): return RES == 720 and not _AN.ON and os.environ.get("RM_REVIEW_TC_OLD") != "1"  # 9. 12. (Fable §6 item 2): the 720p review copy carries shot ID + time


def _put(p, fr_, i, f):
    """write one frame; on the 720p review copy burn '#<shot>  m:ss' bottom-right (the 1080 final never)."""
    if _review_tc():
        import cv2
        t = f / FPS; txt = f"#{i}  {int(t // 60)}:{t % 60:04.1f}"; sc = OH / 720 * .7
        (w, hh), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, sc, 2); x, y = OW - w - 14, OH - 14
        b = fr_.buf; cv2.rectangle(b, (x - 8, y - hh - 8), (OW - 6, OH - 6), (0, 0, 0, 255), -1)
        cv2.putText(b, txt, (x, y), cv2.FONT_HERSHEY_SIMPLEX, sc, (255, 255, 255, 255), 2, cv2.LINE_AA)
    p.stdin.write(fr_.buf.data)


def render_shot(args):
    P, i = args; setup(P); tl = _G["tl"]; whips = whip_flags(tl); out = os.path.join(P, "work", SEGS, f"{i:04d}.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    h = seg_hash(tl, i, whips) + ("+tc" if _review_tc() else ""); stamp_f = out + ".ok"
    if os.path.exists(out) and os.path.exists(stamp_f) and open(stamp_f).read() == h: return i, "cached", 0.0
    t_start = time.time(); shot = SH.build(tl.shots[i], tl, _G["cast"], _G["env"]); fr_ = Frame()
    tmp = out + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", PIX_FMT, "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "30" if _AN.ON else "18", "-preset", "ultrafast" if _AN.ON else "veryfast", "-threads", "2", *BT709, "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    tin, tout = trans_of(tl, i), trans_of(tl, i + 1); prev_shot = None
    if tin in ("fade", "slow"): prev_shot = SH.build(tl.shots[i - 1], tl, _G["cast"], _G["env"]); pfr = Frame()
    ins_ = [(d_, None) for d_ in tl.inserts_of(i)]; ifr = Frame() if ins_ else None  # 3. 12. (P2): cutaways inside the shot (hard cuts, the parent keeps its clock)
    for f in range(shot.f0, shot.f1):
        if _AN.ON and (f - shot.f0) % _AN.STEP and f < shot.f1 - 1 and not any(d_["f0"] == f for d_, _ in ins_):  # 3. 12. (P1): the animatic draws every STEP-th frame and repeats it (an insert's first frame always drawn)
            _put(p, fr_, i, f); continue
        cur_ = next((j_ for j_, (d_, _) in enumerate(ins_) if d_["f0"] <= f < d_["f1"]), None)
        if cur_ is not None:
            d_, s_ = ins_[cur_]
            if s_ is None: s_ = SH.build(d_, tl, _G["cast"], _G["env"]); ins_[cur_] = (d_, s_)
            draw_frame(s_, ifr, f, False, False); fr_.buf[...] = ifr.buf
            if f == d_["f1"] - 1: ins_[cur_] = (d_, False)  # done: free its baked images
            k_out = shot.f1 - 1 - f
            if tout == "dip" and k_out < TRANS_N["dip"]: fr_.buf[..., :3] = (fr_.buf[..., :3] * ease(k_out / TRANS_N["dip"])).astype(np.uint8)
            _put(p, fr_, i, f); continue
        draw_frame(shot, fr_, f, i > 0 and whips[i - 1], whips[i])
        k_in = f - shot.f0; k_out = shot.f1 - 1 - f
        if tin in ("fade", "slow") and k_in < TRANS_N[tin]:  # cross-dissolve: the previous shot keeps moving under the new one
            draw_frame(prev_shot, pfr, f, False, False); a = ease((k_in + 1) / (TRANS_N[tin] + 1))
            fr_.buf[..., :3] = (fr_.buf[..., :3] * a + pfr.buf[..., :3] * (1 - a)).astype(np.uint8)
        if tin == "dip" and k_in < TRANS_N["dip"]: fr_.buf[..., :3] = (fr_.buf[..., :3] * ease(k_in / TRANS_N["dip"])).astype(np.uint8)
        if tout == "dip" and k_out < TRANS_N["dip"]: fr_.buf[..., :3] = (fr_.buf[..., :3] * ease(k_out / TRANS_N["dip"])).astype(np.uint8)
        _put(p, fr_, i, f)
    p.stdin.close()
    if p.wait() != 0: raise RuntimeError(f"ffmpeg failed on shot {i}")
    os.replace(tmp, out); open(stamp_f, "w").write(h)
    return i, "rendered", time.time() - t_start


def render_all(P, jobs=None, only=None):
    setup(P); tl = _G["tl"]; os.makedirs(os.path.join(P, "work", SEGS), exist_ok=True)
    idx = list(range(len(tl.shots))) if only is None else only
    idx.sort(key=lambda i: -(tl.shots[i]["f1"] - tl.shots[i]["f0"]))  # longest first balances the pool
    jobs = jobs or max(1, (os.cpu_count() or 2) - (0 if (os.cpu_count() or 2) <= 2 else 1))
    t0 = time.time(); done = 0; frames = sum(tl.shots[i]["f1"] - tl.shots[i]["f0"] for i in idx); fdone = 0
    if jobs == 1:
        it = (render_shot((P, i)) for i in idx)
    else:
        import multiprocessing as mp
        pool = mp.get_context("spawn").Pool(jobs); it = pool.imap_unordered(render_shot, [(P, i) for i in idx])
    for i, st, dt in it:
        done += 1; fdone += tl.shots[i]["f1"] - tl.shots[i]["f0"]; el = time.time() - t0
        eta = el / max(fdone, 1) * (frames - fdone)
        print(f"[{done}/{len(idx)}] shot {i} {st} {dt:.0f}s | {fdone / FPS:.0f}/{frames / FPS:.0f}s of video | ETA {eta / 60:.1f} min", flush=True)
    if jobs != 1: pool.close(); pool.join()
    concat(P)


def concat(P):
    setup(P); tl = _G["tl"]; segs = os.path.join(P, "work", SEGS)
    missing = [i for i in range(len(tl.shots)) if not os.path.exists(os.path.join(segs, f"{i:04d}.mp4"))]
    if missing: print("not rendered yet:", missing); return False
    lst = os.path.join(P, "work", "list.txt")
    with open(lst, "w") as fh:
        for i in range(len(tl.shots)): fh.write(f"file '{SEGS}/{i:04d}.mp4'\n")
    vo_ = os.path.join(P, "work", "animatic_video.mp4" if _AN.ON else "video.mp4")  # 3. 12. (P1): the animatic never overwrites the real video
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vo_], check=True)
    print("video ->", vo_); return True


def stills(P, which=None, fracs=(.5,), per_sheet=24, out_name="sheet"):
    """Contact sheet(s) of mid-frames. which: list of shot indices (default all).
    4. 12. 2026: each sheet is written as soon as its tiles are drawn and the full-size frames are dropped (peak memory ~ one sheet,
    was ~3.9 GB for a whole episode). RM_STILLS_OLD=1 keeps the old behaviour (all tiles in memory, sheets at the end)."""
    setup(P); tl = _G["tl"]; whips = whip_flags(tl); idx = which if which is not None else list(range(len(tl.shots)))
    tiles = []; paths = []; tw, th, cols = 480, 270, 4; old = os.environ.get("RM_STILLS_OLD") == "1"

    def flush(chunk):
        rows = math.ceil(len(chunk) / cols)
        sheet = skia.Surface(cols * tw, rows * (th + 34)); c = sheet.getCanvas(); c.clear(C((20, 20, 26)))
        for j, (i, kind, f, img) in enumerate(chunk):
            x, y = (j % cols) * tw, (j // cols) * (th + 34)
            c.drawImageRect(img, skia.Rect(x + 2, y + 2, x + tw - 2, y + th - 2), skia.SamplingOptions(skia.FilterMode.kLinear))
            c.drawString(f"#{i} {kind}  {f / FPS:.1f}s", x + 8, y + th + 26, skia.Font(KALAM, 22), fp('#FFFFFF'))
        pth = os.path.join(P, "work", f"{out_name}_{len(paths) + 1}.jpg"); sheet.makeImageSnapshot().save(pth, skia.kJPEG); paths.append(pth)

    def put(t):
        tiles.append(t)
        if not old and len(tiles) == per_sheet: flush(tiles[:]); tiles.clear()

    for i in idx:
        shot = SH.build(tl.shots[i], tl, _G["cast"], _G["env"])
        for q in fracs:
            f = shot.f0 + int((shot.f1 - shot.f0 - 1) * q); fr_ = Frame()
            if shot.pol and f / FPS >= shot.pol["t"]: draw_frame(shot, fr_, int(shot.pol["t"] * FPS + 1), False, False)
            draw_frame(shot, fr_, f, False, False); put((i, shot.kind, f, fr_.image()))
        for d_ in tl.inserts_of(i):  # 3. 12. (P2): every insert gets its own tile
            s_ = SH.build(d_, tl, _G["cast"], _G["env"]); f = (d_["f0"] + d_["f1"]) // 2; fr_ = Frame()
            draw_frame(s_, fr_, f, False, False); put((d_["label"], "ins " + s_.kind, f, fr_.image())); del s_
        if not old: shot = fr_ = None; gc.collect()  # drop the shot's baked layers before the next one is built
    if old:
        for s0 in range(0, len(tiles), per_sheet): flush(tiles[s0:s0 + per_sheet])
    elif tiles: flush(tiles)
    print("\n".join(paths)); return paths
