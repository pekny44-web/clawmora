# TESTER — operating guide

A separate test channel (his word 19 Dec 2026 05:45: "Tester, samostatný"). Purpose: prove that a shot table can be
filled and checked automatically. It is not ComradeYou: modern objects (laptop, phone) are allowed.

- Episodes live in `tester/episodes/<slug>/`; numbers and voice in `tester/gates.json` (copy of `comradeyou/gates.json`,
  only `voice.kokoro` changed), pronunciation in `tester/say.json`.
- The shot table is filled exactly like `comradeyou/episodes/petrov83/shotlist.md` (his standard): columns and syntax
  `references/OVLADANI.md`, checks `engine/shotlint.py`, craft `comradeyou/A-OBRAZ.md` §5-6 and the `cy-grammar` skill.
- Sound only from `comradeyou/zvuky/ZVUKY-KATALOG.md`.
- Character references (Muse = the author's Meta AI assistant): branch `muse/reference-postavy`, `docs/muse/reference/` (shaped onto rigs with
  `scripts/ref_to_char.py`). Sets: commissioned from Astra (the author's ChatGPT assistant), on her own branch.
- Never write into `comradeyou/`. Push only after his yes.
- Log of every step: `tester/episodes/<slug>/LOG.md`.
