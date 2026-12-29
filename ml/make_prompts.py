"""Write 240 varied poster prompts to ml/prompts.csv. Run: python ml/make_prompts.py

Paste each prompt into an image generator, save the image, and note it in
manifest.csv. Variety matters: if every AI poster shares one style, the model
learns that style instead of learning what AI images look like.
"""
import csv
import random
from pathlib import Path

BUSINESSES = [
    ("restaurant", "Menu du midi", "قائمة الغداء", "فطور اليوم"), ("clinique dentaire", "Un sourire sain", "ابتسامة صحية", "ضحكتك تهمنا"),
    ("salle de sport", "Inscriptions ouvertes", "التسجيل مفتوح", "سجل توا"), ("salon de coiffure", "Nouvelle saison", "موسم جديد", "لوك جديد"),
    ("agence de voyage", "Partez cet été", "سافر هذا الصيف", "الصيف وصل"), ("boutique de vêtements", "Soldes", "تخفيضات", "الصولد بدا"),
    ("pâtisserie", "Fait maison", "صنع منزلي", "صنع دار"), ("centre de formation", "Apprenez un métier", "تعلم مهنة", "تعلم صنعة"),
    ("agence immobilière", "Votre futur appartement", "شقتك القادمة", "دارك الجديدة"), ("garage automobile", "Révision complète", "صيانة كاملة", "كرهبتك في يد أمينة"),
]
STYLES = ["flat minimal design", "photo-based advertisement", "bold typography only", "3D render", "hand-drawn illustration",
          "luxury dark style", "bright retail promotion", "vintage print style"]
FORMATS = ["square 1:1", "portrait 4:5", "portrait A4"]
LANGUAGES = ["fr", "ar", "derja"]

random.seed(7)
rows = []
for name, *texts in BUSINESSES:
    for style in STYLES:
        for language, text in zip(LANGUAGES, texts):
            prompt = f'Marketing poster for a Tunisian business ({name}), {style}, {random.choice(FORMATS)}, headline text: "{text}"'
            rows.append({"language": language, "business": name, "style": style, "prompt": prompt})
random.shuffle(rows)
out = Path(__file__).with_name("prompts.csv")
with out.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, ["prompt_id", "language", "business", "style", "prompt"])
    writer.writeheader()
    writer.writerows({"prompt_id": f"p{i:03}", **row} for i, row in enumerate(rows, 1))
print(f"{len(rows)} prompts written to {out}")
