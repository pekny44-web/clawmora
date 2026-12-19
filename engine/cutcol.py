"""18. 12. 2026 (his "2" 21:46: transitions only where the voice pauses): the shot list's `cut` column -> the engine's own
transition on the shot ("trans", engine/render.py trans_of / TRANS_N, drawn inside the shot's segment).

Why: the engine has drawn cross-dissolves and dips since 28 Nov (the previous shot keeps moving under the new one, so no
handles and no frozen frame; a whip is dropped at such a cut), but `build` rebuilds every shot from its recipe, so a
hand-written "trans" in story.json never survived and the shot list had no cell for it.

Cell `cut` (optional column after `sound` / `over`) = the transition INTO this row (its first shot):
    dissolve      cross-dissolve, 14 frames (0.47 s)           engine "fade"
    slow          long dissolve for a jump in time, 36 frames   engine "slow"
    dip           to black and back, 10 frames each side       engine "dip"
    -             the engine's own choice (hard cut, or a whip on a change of place)
The pause rule (his "2"): the transition sits in a voice pause, so lint-shots wants the pause between the two rows'
sentences to be at least the new shot's part of it (dissolve / slow: the whole length; dip: its half). Where to use one
is A-OBRAZ §6 ("Crossfade by default, hard cut for shock"), not checked here.
RM_CUTCOL_OLD=1 = the column is ignored (no "trans" written, as before).
"""
import os

OFF = os.environ.get("RM_CUTCOL_OLD") == "1"
ENGINE = {"dissolve": "fade", "slow": "slow", "dip": "dip"}
FPS = 30
FRAMES = {"fade": 14, "dip": 10, "slow": 36}  # engine/render.py TRANS_N


def parse(cell):
    """-> (engine trans name or None, [(level, problem)])"""
    cell = (cell or "").strip().lower()
    if cell in ("", "-", "—"): return None, []
    if cell not in ENGINE: return None, [("ERROR", f"cut '{cell}': write dissolve, slow or dip (or -)")]
    return ENGINE[cell], []


def pause_needed(tr):
    """Seconds of voice pause the transition wants after the cut."""
    return FRAMES[tr] / FPS
