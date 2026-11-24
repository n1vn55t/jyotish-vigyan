import sys
sys.path.insert(0, 'backend')
from lalKitabEngine.lal_kitab_farman import LAL_KITAB_FARMANS

for p, houses in LAL_KITAB_FARMANS.items():
    print(f"{p}: {len(houses)} houses")
