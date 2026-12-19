"""Phone video -> mocap clip for the engine (11. 12. 2026): MediaPipe Pose Landmarker (Apache 2.0) on every frame, joint
positions in metres -> .npz that the story key "mocap" reads like a BVH clip ("clip": "/path/clip.npz", engine/bvh.load_positions).

python3 scripts/video_mocap.py VIDEO.mp4 OUT.npz --model pose_landmarker_full.task [--t0 0 --t1 10] [--smooth 1.5] [--dist 3.0]

- The model file is not in the repo and storage.googleapis.com is not reachable from the sandbox: attach pose_landmarker_full.task
  (or _heavy / _lite) from developers.google.com/mediapipe (Pose landmarker, "Models").
- Pose: the 33 world landmarks (metres, origin between the hips) -> the engine's 20 joints; y and z flipped (a rotation, so the
  person's right stays their right). Missing frames are interpolated, every track smoothed (gaussian, --smooth frames).
- Root: world landmarks are hip-centred, so the walk comes from the picture: sideways from the hips' x in the image (metres from
  the person's own height in the image), toward / away from the camera from the change of that height (--dist = metres from the
  phone at the first frame). Approximate; a phone that pans or zooms breaks it.
- Prints: frames, frames without a person, the share of low-visibility feet and hands (what the drawing will guess).
"""
import argparse, os, sys
import numpy as np

KEYS = ('hips', 'r_hip', 'l_hip', 'r_knee', 'l_knee', 'r_ankle', 'l_ankle', 'r_toe', 'l_toe', 'r_sh', 'l_sh', 'r_el', 'l_el',
        'r_wr', 'l_wr', 'neck', 'head', 'head_top', 'r_fing', 'l_fing')  # = engine/bvh.POS_KEYS
MP = dict(nose=0, l_ear=7, r_ear=8, l_sh=11, r_sh=12, l_el=13, r_el=14, l_wr=15, r_wr=16, l_fing=19, r_fing=20, l_hip=23, r_hip=24,
          l_knee=25, r_knee=26, l_ankle=27, r_ankle=28, l_toe=31, r_toe=32)


def _norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _smooth(a, sig):
    if sig <= 0: return a
    r = int(3 * sig) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    pad = np.concatenate([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)], 0)
    return np.stack([np.convolve(pad[:, j], k, 'valid') for j in range(a.shape[1])], 1) if a.ndim == 2 else \
        np.apply_along_axis(lambda x: np.convolve(np.concatenate([np.repeat(x[:1], r), x, np.repeat(x[-1:], r)]), k, 'valid'), 0, a)


def landmarks_to_clip(world, img, ok, fps, aspect, smooth=1.5, dist=3.0):
    """world (n, 33, 3) MediaPipe world landmarks (x right, y down, z toward the camera negative), img (n, 33, 2) normalized image
    x, y, ok (n,) bool -> dict(pos (n, 20, 3), head (n, 3, 3), fps). Pure numpy: tested without MediaPipe (see --selftest)."""
    n = len(world); idx = np.arange(n)
    if ok.sum() < 2: raise SystemExit('video_mocap: fewer than 2 frames with a person')
    W = world.copy(); I = img.copy()
    for j in range(33):  # missing frames: linear between the found ones
        for a in range(3): W[:, j, a] = np.interp(idx, idx[ok], world[ok, j, a])
        for a in range(2): I[:, j, a] = np.interp(idx, idx[ok], img[ok, j, a])
    W = W * np.array([1.0, -1.0, -1.0])  # y up, z toward the camera positive (180 deg about x: a rotation, handedness kept)
    W = _smooth(W.reshape(n, -1), smooth).reshape(n, 33, 3); I = _smooth(I.reshape(n, -1), smooth).reshape(n, 33, 2)
    g = lambda k: W[:, MP[k]]
    hips = .5 * (g('r_hip') + g('l_hip'))
    # root from the picture: the person's height in the image (nose -> lower ankle) against their height in metres
    h_img = np.maximum(I[:, MP['l_ankle'], 1], I[:, MP['r_ankle'], 1]) - I[:, MP['nose'], 1]
    h_m = np.median(np.linalg.norm(g('nose') - .5 * (g('l_ankle') + g('r_ankle')), axis=1))
    h_img = np.maximum(h_img, 1e-3); m_per = h_m / h_img  # metres per image height, per frame
    D = dist * h_img[0] / h_img  # distance to the phone
    hx = .5 * (I[:, MP['r_hip'], 0] + I[:, MP['l_hip'], 0])
    root = np.stack([(hx - hx[0]) * aspect * m_per, np.zeros(n), -(D - D[0])], 1)
    J = {k: (g(k) if k in MP else None) for k in KEYS}
    J['hips'] = hips
    up_b = _norm(.5 * (g('r_sh') + g('l_sh')) - hips)
    J['neck'] = .5 * (g('r_sh') + g('l_sh')) + up_b * .06
    hc = .5 * (g('r_ear') + g('l_ear')); right = _norm(g('r_ear') - g('l_ear'))
    upn = _norm(np.cross(right, g('nose') - hc)); fwd = np.cross(upn, right)  # (the engine's forward = up x right)
    J['head'] = hc; J['head_top'] = hc + upn * .12
    pos = np.stack([J[k] + root for k in KEYS], 1)
    head = np.stack([right, upn, fwd], -1)  # columns (right, up, forward)
    return dict(pos=pos.astype(np.float32), head=head.astype(np.float32), fps=np.float32(fps))


def detect(video, model, t0=0.0, t1=None):
    import cv2, mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    opts = vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=model), running_mode=vision.RunningMode.VIDEO, num_poses=1)
    cap = cv2.VideoCapture(video); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    Wd, Hd = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    world, img, ok, vis = [], [], [], []
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        i = 0
        while True:
            r, fr = cap.read()
            if not r: break
            t = i / fps; i += 1
            if t < t0 or (t1 is not None and t > t1): continue
            res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(t * 1000))
            if res.pose_world_landmarks:
                world.append([[p.x, p.y, p.z] for p in res.pose_world_landmarks[0]]); img.append([[p.x, p.y] for p in res.pose_landmarks[0]])
                vis.append([p.visibility for p in res.pose_landmarks[0]]); ok.append(True)
            else: world.append([[0, 0, 0]] * 33); img.append([[0, 0]] * 33); vis.append([0.0] * 33); ok.append(False)
    return np.array(world, float), np.array(img, float), np.array(ok), np.array(vis), fps, Wd / max(Hd, 1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('out'); ap.add_argument('--model')
    ap.add_argument('--t0', type=float, default=0.0); ap.add_argument('--t1', type=float); ap.add_argument('--smooth', type=float, default=1.5)
    ap.add_argument('--dist', type=float, default=3.0)
    a = ap.parse_args()
    if not a.model or not os.path.exists(a.model): sys.exit('video_mocap: --model pose_landmarker_full.task needed (not in the repo; storage.googleapis.com is blocked here)')
    world, img, ok, vis, fps, aspect = detect(a.video, a.model, a.t0, a.t1)
    clip = landmarks_to_clip(world, img, ok, fps, aspect, a.smooth, a.dist)
    np.savez(a.out, **clip)
    low = lambda ids: float((vis[ok][:, ids] < .5).mean()) if ok.any() else 1.0
    print(f'{len(ok)} frames @ {fps:.1f} fps, {int((~ok).sum())} without a person; low visibility: feet {low([27, 28, 31, 32]):.0%}, '
          f'hands {low([15, 16, 19, 20]):.0%} -> {a.out}  (story: "mocap": {{"clip": "{os.path.abspath(a.out)}"}})')


if __name__ == '__main__':
    main()
