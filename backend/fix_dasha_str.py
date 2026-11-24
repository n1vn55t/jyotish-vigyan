# -*- coding: utf-8 -*-
with open("backend/kp_engine.py", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace(
    'f"वर्तमान महादशा स्वामी {maha_hi} ({maha_lord}) व अंतर्दशा स्वामी {antar_hi} ({antar_lord}) हैं। "',
    'f"वर्तमान महादशा स्वामी {maha_hi} व अंतर्दशा स्वामी {antar_hi} हैं। "'
)
text = text.replace(
    'f"कार्यसिद्धि की गति तेज करने के लिए {maha_hi} की शांति हेतु संबंधित वस्तुओं का दान करें तथा "',
    'f"कार्यसिद्धि की गति तेज करने के लिए {maha_hi} की शांति हेतु संबंधित दान करें तथा "'
)

with open("backend/kp_engine.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated kp_engine.py cleanly!")
