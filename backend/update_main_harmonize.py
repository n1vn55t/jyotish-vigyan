# -*- coding: utf-8 -*-
with open("backend/main.py", "r", encoding="utf-8") as f:
    text = f.read()

old_call = 'harmonized[goal_key] = harmonize_kp_and_event_prediction(goal_key, csl, ksy, dates)'
new_call = '''harmonized[goal_key] = harmonize_kp_and_event_prediction(
            goal_key,
            csl,
            ksy,
            dates,
            active_dasha=result.get("vimshottari_dasha", {}).get("active_period"),
            cusps_table=result["kp_analysis"].get("cusps_table"),
        )'''

if old_call in text:
    text = text.replace(old_call, new_call)
    with open("backend/main.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Updated harmonize call in main.py successfully!")
else:
    print("Old call not found in main.py")
