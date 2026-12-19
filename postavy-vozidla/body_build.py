"""7. 12. 2026: adds the full body (legs, trousers, shoes) to muz_a (engine/data/chars/muz_a.json).
Geometry is not here: engine/body.py (stature proportions, clinical gait curves, foot locking). This only sets the look:
trouser widths from leg girths (thigh ~55 cm, knee ~38 cm, straight 1960s trousers ~22 cm at the hem, as diameters + ease),
colours (trousers darker than the olive jacket, dark brown leather shoes)."""
import json, os
CHF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine', 'data', 'chars', 'muz_a.json')
ch = json.load(open(CHF))
ch['palette'].update({"P": "#4a4842", "Q": "#3b3a36", "S": "#3a2a22", "T": "#2c211b"})
ch['legs'] = {"w": [88, 62, 56], "fill": "P", "fill_far": "Q", "shade": "K", "shoe": "S", "shoe_sh": "T", "ink": 2.5, "amp": 1.0}
ch['note'] = ch.get('note', '').split(' Body 7. 12.')[0] + ' Body 7. 12.: legs from engine/body.py, look from postavy-vozidla/body_build.py.'
json.dump(ch, open(CHF, 'w'), ensure_ascii=False, separators=(',', ':'))
print('legs added')
