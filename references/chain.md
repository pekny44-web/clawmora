# Verlet chains (3. 12. 2026, engine/chain.py)

Things that hang and swing: the end of a knitted scarf (`scarf` in the cast), the tied ends of a headscarf (`hat: headscarf`, profile view) and a net bag in the hand (`holding: net_bag`).

- Physics in metres (400 px per metre at s 1): Verlet with a fixed step of 1/120 s, gravity, linear air drag, damping, exact segment lengths, a soft bend limit and a collision with the body (the scarf end lies ON the chest while walking, the headscarf ends stay behind the nape).
- Deterministic (rule 29): every chain is simulated from 1.5 s before its shot on the same time grid; any frame, segment or worker gets the same numbers. A shot that opens mid-walk opens with the chain already trailing.
- The anchor is the body's path (`Actor._chain_body`), a pure function of t (acts, walk, enter, exit, moves; stairs ignored). The net bag adds the hand's ~5 cm swing with the step.
- The body collision eases in over the first 0.4 s of a walk and out over 0.8 s after it; a node the body pushes out keeps the body's velocity (no fling).
- Drawing: shots.py puts the offsets (world px) in `chain._CUR` and the world matrix in `chain._M`; kit.py / views.py map them into their local frame with `chain.local_pts` (lean, head tilt, turn squeeze and figure width never bend gravity).
- Profile view now shows the scarf end down the chest (it used to vanish when the figure turned to profile).
- Tuning per kind in `chain.KINDS`: nodes, segment length, drag, damping, bend, collision.
- Net bag, 3. 12. evening (user: bigger, see what is inside, slower swing): CARRY scale .62 -> .86 (~1.4x), open thin mesh (22 px) over simple shapes (loaf, three round fruits, a bottle - no period-specific goods without references); pendulum .21 -> .36 m (period ~0.9 -> ~1.2 s), damping .03, and a soft hand (`chain.SOFT`, time constant .18 s): a start or stop no longer kicks the bag ~57 deg, max ~40 deg, one or two swings after the stop.
- `RM_CHAIN_OLD=1` = the old stiff drawings. `RM_NETBAG_OLD=1` = the first chain net bag (small, .21 m, stiff hand).
- Test: `python3 -m engine selftest --only scarf,headscarf,netbag` (0 jumps, 3. 12.; netbag, two, scarf, headscarf again 0 jumps after the net bag change).
