"""11. 12. 2026: a zoomed strip of frames from one shot, to look at hands, held things and faces (a contact sheet is too small).

    python3 scripts/crop_frames.py P SHOT TIMES BOX OUT
      P      project dir (a scratch project, e.g. one built by `python3 -m engine selftest /tmp/st --only <scene>`)
      SHOT   shot index in P/story.json
      TIMES  seconds from the shot start, comma-separated (e.g. 0.3,0.9,1.6)
      BOX    x0,y0,x1,y1 in 1920x1080 frame pixels (e.g. 760,330,1160,830 = a standing figure at x 960)
      OUT    output .jpg (one tile per time, side by side, time written under each)

Draws the frames the same way as `stills` (engine/render.py); it does not check gates, so use it on scratch projects, not on
an episode in production.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv):
    if len(argv) != 5:
        print(__doc__); return 2
    P, shot_i, times, box, out = argv[0], int(argv[1]), [float(x) for x in argv[2].split(',')], [int(v) for v in argv[3].split(',')], argv[4]
    import skia
    from engine.render import setup, _G, SH, Frame, draw_frame, FPS
    setup(P); tl = _G['tl']
    if not 0 <= shot_i < len(tl.shots):
        print(f"crop_frames: shot {shot_i} not in {P} ({len(tl.shots)} shots)"); return 2
    shot = SH.build(tl.shots[shot_i], tl, _G['cast'], _G['env'])
    W, H = box[2] - box[0], box[3] - box[1]
    if W <= 0 or H <= 0:
        print("crop_frames: BOX must be x0,y0,x1,y1 with x1 > x0 and y1 > y0"); return 2
    surf = skia.Surface(W * len(times), H + 30); c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    font = skia.Font(skia.Typeface('DejaVu Sans'), 22); white = skia.Paint(Color=skia.ColorWHITE)
    for j, t in enumerate(times):
        f = min(shot.f1 - 1, shot.f0 + int(round(t * FPS))); fr = Frame(); draw_frame(shot, fr, f, False, False); img = fr.image()
        k = img.width() / 1920.0
        c.drawImageRect(img, skia.Rect(box[0] * k, box[1] * k, box[2] * k, box[3] * k), skia.Rect(j * W, 0, (j + 1) * W, H),
                        skia.SamplingOptions(skia.FilterMode.kLinear))
        c.drawString(f'{(f - shot.f0) / FPS:.2f}s', j * W + 6, H + 24, font, white)
    surf.makeImageSnapshot().save(out, skia.kJPEG); print(out); return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
