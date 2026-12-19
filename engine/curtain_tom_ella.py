"""Tom & Ella. No changes to the existing apartment or actors."""

from . import look as LK
from .sets import SETS
from .props import ICONS, GROUND
from .tom_ella import hall, warehouse, props, kitchen as kitchen_

_NEW = dict(flat_hall=hall.set_flat_hall, warehouse=warehouse.set_warehouse)
LK.DRESS["flat_kitchen"] = kitchen_.dress_flat_kitchen  # 19. 12.: the kitchen at true scale (engine/tom_ella/kitchen.py)
SETS["flat_kitchen"] = LK._with_extras("flat_kitchen", kitchen_.set_flat_kitchen)
LK.FLOORS["flat_kitchen"] = 1066
from . import sets as _S; _S.SEATS["flat_kitchen"] = _S.SEATS["kitchen"]  # seat y 930 = 0.42 m at 320 px/m
SETS.update({k: LK._with_extras(k, f) for k, f in _NEW.items()})
LK.FLOORS.update({k: 1050 for k in _NEW})
ICONS.update(props.ICONS); ICONS.update(kitchen_.ICONS)
GROUND.update(props.ICONS); GROUND.update({k: v for k, v in kitchen_.ICONS.items() if not k.startswith(("te_laptop_bar", "te_sleeper"))})  # 19. 12.: the bar laptops are centre-anchored like props.ic_laptop
