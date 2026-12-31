"""The page for recruiters (/projet): the graphs and the words, in French and English only.

Every number comes from style_model.json, so the page stays true after ml/train_style.py runs again.
"""
from math import hypot

from . import style

GITHUB = "https://github.com/GhassenChaouch/visioora"
LINKEDIN = "https://www.linkedin.com/in/ghassen-chaouch-537b98198/"
DESIGNER = "https://www.facebook.com/zina.creative.agency"  # Zina Creative Agency, the partner who designs
EMAILS = ("ghassen.chaouch.26@gmail.com", "chaouch.ghassen@esprit.tn")
SHARES = ("calm", "busy", "text_area")  # shown as percentages


def dots(scores: list, good: bool, width: int, r: int) -> dict:
    """One dot per poster at its score. Dots that would overlap are stacked."""
    placed = []
    for s in sorted(scores):
        x, up = min(max(s / 100 * width, r), width - r), 0
        while any(hypot(x - p["x"], up - p["up"]) < 2 * r + 2 for p in placed):
            up += 1
        placed.append({"x": round(x, 1), "up": up, "score": s, "right": (s >= 50) == good})
    top = max(p["up"] for p in placed) + 2 * r + 4
    return {"dots": [{**p, "y": top - r - 2 - p["up"]} for p in placed], "height": top, "width": width, "r": r,
            "right": sum(p["right"] for p in placed), "all": len(placed)}


def written(number: str, code: str) -> str:
    """1.5 and 30% in English, 1,5 and 30 % in French."""
    return number.replace(".", ",").replace("%", "\u00a0%") if code == "fr" else number


def numbers(code: str = "en"):
    """What the page shows about the style model, or None before the first training."""
    model = style.load()
    if not model or "unseen" not in model:
        return None
    sides = {name: model["unseen"][name] for name in ("human", "ai")}
    weights = dict(zip(style.FEATURES, model["weights"]))
    most = max(map(abs, weights.values()))

    def shown(name, value):
        return written(f"{value:.0%}" if name in SHARES else f"{value:.0f}" if name == "lines" else f"{value:.1f}", code)

    plots = [{name: dots(s, name == "human", width, r) for name, s in sides.items()} for width, r in ((760, 9), (330, 7))]
    return {"plots": plots, "all": sum(map(len, sides.values())), "human": len(sides["human"]), "ai": len(sides["ai"]),
            "right": sum(p["right"] for p in plots[0].values()), "most": max(map(len, sides.values())),
            "weights": [{"name": k, "value": w, "shown": written(f"{w:+.2f}".replace("-", "−"), code), "size": round(abs(w) / most * 100)} for k, w in sorted(weights.items(), key=lambda i: -abs(i[1]))],
            "typical": [(k, shown(k, model["examples"][k]["good"]), shown(k, model["examples"][k]["bad"])) for k in ("lines", "text_area", "calm", "busy", "colors")]}


WORDS = {
    "en": {
        "title": "How Visioora works", "about": "The machine learning, the technologies and the results behind Visioora, a project by Ghassen Chaouch.",
        "lead": "Visioora scores posters, websites and online visibility for small businesses in Tunisia. The poster style score comes from a machine learning model trained on {all} posters.",
        "code": "See the code on GitHub", "try": "Try Visioora", "by": "A project by Ghassen Chaouch, final-year student at ESPRIT",
        "tested": "{right} of {all} unseen posters judged correctly", "human": "Modern posters: {right} of {all} right", "ai": "Crowded posters: {right} of {all} right",
        "plot": "Style score given to each poster by a model that had not seen it",
        "dots": "Each dot is a poster, placed at its style score. Hollow dots are mistakes: they fell on the wrong side of 50%.",
        "idea": "The idea",
        "idea_text": ("Many posters look AI-generated and unprofessional. They put people off, and the business can lose customers.",
                      "Visioora shows what makes a poster look that way and what to fix. When it needs a professional, Zina Creative Agency can design a new one."),
        "journey": "What happens to a poster",
        "steps": (("Clean the image", "Check the file, turn it the right way up and make a light copy.", "Pillow"),
                  ("Read the text", "Three deep learning networks find each line, check its direction and read it.", "RapidOCR"),
                  ("Measure the style", "Turn the picture into five numbers, such as empty space and details.", "NumPy"),
                  ("Compare", "The model places those numbers between modern and crowded posters.", "Logistic regression"),
                  ("Give advice", "The weakest points become a score out of 10 and a list of fixes.", "Report")),
        "learned": "What the model learned",
        "why": "It is a logistic regression. With only {all} posters, a neural network would mostly memorise them. This model stays small, and every score can be explained.",
        "names": {"lines": "Lines of text", "calm": "Empty space", "colors": "Number of colours", "text_area": "Area covered by text", "busy": "Small details"},
        "weights": "Bars to the right make a poster look more modern, bars to the left more crowded. The longer the bar, the more it counts.",
        "typical": "What sets them apart", "modern": "Typical modern", "crowded": "Typical crowded",
        "test": "How it was tested", "how": "Hide one poster, train on the others, then score the hidden one. Repeat for all {all}.",
        "base": "For comparison, always giving the same answer would get {most} of {all}.",
        "site": "How it checks a website",
        "site_text": ("Visioora reads up to 20 pages, then opens the home page in a real browser, at phone and computer size. It checks what Google and AI search can read, the design, the contact details and basic security.",
                      "It only looks at what any visitor can see. It never tries to break in."),
        "built": "Built with",
        "tools": (("Machine learning", "NumPy. The logistic regression, its training and its test are written without a ready-made ML library."),
                  ("Deep learning", "RapidOCR: three PP-OCR networks, already trained, running with ONNX Runtime."),
                  ("Web app", "Python, FastAPI, Jinja, SQLite, and JavaScript without a framework."),
                  ("Website checks", "Playwright, HTTPX, Beautiful Soup and dnspython."),
                  ("Quality", "More than 100 automated tests with pytest.")),
        "limits": "What it cannot do yet",
        "limit": ("{all} posters is a small set, so this is a first result, not a guarantee.", "It measures style. It does not tell whether AI made a poster.", "It cannot read Arabic text on posters."),
        "next": "Next step: collect more posters and train a deep learning model on the images themselves.",
        "me": ("Final-year student at ESPRIT in business development and ERP, passionate about data science.",
               "I had the idea, chose the example posters and made the product decisions."),
    },
    "fr": {
        "title": "Comment fonctionne Visioora", "about": "Le machine learning, les technologies et les résultats de Visioora, un projet de Ghassen Chaouch.",
        "lead": "Visioora note les affiches, les sites et la visibilité en ligne des petits commerces en Tunisie. La note de style des affiches vient d'un modèle de machine learning entraîné sur {all} affiches.",
        "code": "Voir le code sur GitHub", "try": "Essayer Visioora", "by": "Un projet de Ghassen Chaouch, étudiant en dernière année à ESPRIT",
        "tested": "{right} affiches sur {all} bien jugées sans avoir été vues", "human": "Affiches modernes : {right} sur {all}", "ai": "Affiches chargées : {right} sur {all}",
        "plot": "Note de style donnée à chaque affiche par un modèle qui ne l'avait pas vue",
        "dots": "Chaque point est une affiche, placée à sa note de style. Les points vides sont des erreurs : ils tombent du mauvais côté des 50 %.",
        "idea": "L'idée",
        "idea_text": ("Beaucoup d'affiches semblent faites par une IA et manquent de professionnalisme. Elles n'inspirent pas confiance, et le commerce peut perdre des clients.",
                      "Visioora montre ce qui donne cette impression et ce qu'il faut corriger. S'il faut un professionnel, Zina Creative Agency peut créer une nouvelle affiche."),
        "journey": "Le parcours d'une affiche",
        "steps": (("Préparer l'image", "Vérifier le fichier, le remettre à l'endroit et en faire une copie légère.", "Pillow"),
                  ("Lire le texte", "Trois réseaux de deep learning trouvent chaque ligne, vérifient son sens et la lisent.", "RapidOCR"),
                  ("Mesurer le style", "Résumer l'image en cinq nombres, comme l'espace vide et les détails.", "NumPy"),
                  ("Comparer", "Le modèle situe ces nombres entre les affiches modernes et les affiches chargées.", "Régression logistique"),
                  ("Conseiller", "Les points faibles deviennent une note sur 10 et une liste de corrections.", "Rapport")),
        "learned": "Ce que le modèle a appris",
        "why": "C'est une régression logistique. Avec seulement {all} affiches, un réseau de neurones les apprendrait surtout par cœur. Ce modèle reste petit et chaque note peut s'expliquer.",
        "names": {"lines": "Lignes de texte", "calm": "Espace vide", "colors": "Nombre de couleurs", "text_area": "Surface de texte", "busy": "Petits détails"},
        "weights": "Vers la droite, l'affiche paraît plus moderne. Vers la gauche, plus chargée. Plus la barre est longue, plus elle compte.",
        "typical": "Ce qui les sépare", "modern": "Moderne typique", "crowded": "Chargée typique",
        "test": "Comment il a été testé", "how": "Cacher une affiche, entraîner le modèle sur les autres, puis noter l'affiche cachée. Recommencer pour les {all}.",
        "base": "Pour comparer : toujours donner la même réponse en réussirait {most} sur {all}.",
        "site": "Comment il teste un site",
        "site_text": ("Visioora lit jusqu'à 20 pages, puis ouvre l'accueil dans un vrai navigateur, au format téléphone et ordinateur. Il vérifie ce que Google et les IA peuvent lire, le design, les contacts et la sécurité de base.",
                      "Il regarde seulement ce que tout visiteur peut voir. Il n'essaie jamais de forcer un accès."),
        "built": "Les technologies",
        "tools": (("Machine learning", "NumPy. La régression logistique, son entraînement et son test sont écrits sans bibliothèque de ML toute faite."),
                  ("Deep learning", "RapidOCR : trois réseaux PP-OCR déjà entraînés, exécutés avec ONNX Runtime."),
                  ("Application web", "Python, FastAPI, Jinja, SQLite et JavaScript sans framework."),
                  ("Test des sites", "Playwright, HTTPX, Beautiful Soup et dnspython."),
                  ("Qualité", "Plus de 100 tests automatiques avec pytest.")),
        "limits": "Ce qu'il ne sait pas encore faire",
        "limit": ("{all} affiches, c'est peu : c'est un premier résultat, pas une garantie.", "Il mesure le style. Il ne dit pas si une affiche a été faite par une IA.", "Il ne lit pas l'arabe sur les affiches."),
        "next": "Prochaine étape : réunir plus d'affiches et entraîner un modèle de deep learning sur les images elles-mêmes.",
        "me": ("Étudiant en dernière année à ESPRIT en business development et ERP, passionné par la data science.",
               "J'ai eu l'idée, choisi les affiches d'exemple et pris les décisions sur le produit."),
    },
}
