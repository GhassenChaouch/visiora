"""Prepare fixes for the private dashboard. Clients never see these.

Only facts found on the page are filled in. Anything unknown is marked
[À COMPLÉTER] so an invented detail never ends up on a client's site.
"""
import json
from html import escape

TODO = "[À COMPLÉTER]"


def prepare(result: dict) -> list:
    facts = result["facts"]
    name = facts["site_name"] or result["host"].removeprefix("www.")
    site = result.get("site", {})
    lines = lambda name: "\n".join(site.get(name, []))
    broken = "\n".join(f"{b['url']}\n    trouvé dans : {b['source']}" for b in site.get("broken", []))
    attr = lambda value: escape(value, quote=True)
    snippets = {
        "indexable": ("Retirer noindex", "Supprimer « noindex » de la balise meta robots et de l'en-tête X-Robots-Tag.\nVérifier d'abord avec le client que ce n'est pas volontaire."),
        "https": ("Activer HTTPS", "Installer un certificat (Let's Encrypt est gratuit), puis rediriger http vers https en 301."),
        "title": ("Nouveau titre", f"<title>{TODO} activité à {TODO} ville | {attr(name)}</title>\n\nActuel : {facts['title'] or '(absent)'}"),
        "description": ("Nouvelle description", f'<meta name="description" content="{attr(name)} : {TODO} service principal à {TODO} ville. {TODO} avantage concret. Contactez-nous au {TODO}.">\n\nActuelle : {facts["description"] or "(absente)"}'),
        "h1": ("Titre principal", f"<h1>{TODO} activité à {TODO} ville</h1>\n\nGarder un seul h1. Premier trouvé : {facts['h1'] or '(aucun)'}"),
        "content": ("Texte à ajouter", "Prévoir : services détaillés, zone desservie, déroulement, prix ou fourchette, questions fréquentes."),
        "speed": ("Accélérer le serveur", "Activer le cache, mettre à jour PHP et le CMS, retirer les extensions inutiles, puis mesurer à nouveau."),
        "sitemap": ("Plan de site", f"Générer sitemap.xml (automatique avec la plupart des CMS), puis ajouter dans robots.txt :\nSitemap: https://{result['host']}/sitemap.xml"),
        "canonical": ("Adresse officielle", f'<link rel="canonical" href="{attr(result["url"])}">'),
        "image_alt": ("Descriptions d'images", 'Décrire chaque image utile : alt="ce que montre l\'image".\nImages décoratives : alt="".'),
        "site_titles": ("Pages dont le titre est à réécrire", f"Un titre unique par page : service précis, ville, {name}.\n\n{lines('bad_titles')}"),
        "site_descriptions": ("Pages dont la description est à réécrire", f"Une description unique par page, de 70 à 170 caractères.\n\n{lines('bad_descriptions')}"),
        "thin_pages": ("Pages à enrichir ou à regrouper", f"Si la page paraît remplie à l'écran, son contenu est chargé en JavaScript : passer au rendu serveur.\nSinon, ajouter du texte utile ou regrouper des pages.\n\n{lines('thin')}"),
        "broken_links": ("Liens à réparer", f"Corriger le lien, ou rediriger l'ancienne adresse en 301.\n\n{broken}"),
        "ai_bots": ("Autoriser les moteurs d'IA", "À placer dans robots.txt, avec l'accord du client :\n\n" + "\n\n".join(f"User-agent: {b}\nAllow: /" for b in facts["blocked_bots"])),
        "readable": ("Rendre le texte lisible", "Le contenu est sans doute créé en JavaScript. Passer au rendu serveur ou à des pages statiques."),
        "schema": ("Fiche structurée", schema(result, name)),
        "questions": ("Questions fréquentes", "Ajouter 5 vraies questions de clients, chacune en sous-titre, avec une réponse de 2 à 3 phrases :\n\n" + "\n".join(f"<h3>{q}</h3>\n<p>{TODO}</p>" for q in ("Combien coûte votre service ?", "Où êtes-vous situés ?", "Quels sont vos horaires ?", "Comment réserver ou commander ?", "Quels sont les délais ?"))),
        "social_links": ("Réseaux sociaux", "Ajouter les liens officiels en bas de page et dans « sameAs » de la fiche structurée."),
        "identity": ("Coordonnées", f'<a href="tel:+216{TODO}">+216 {TODO}</a>\n<a href="mailto:{TODO}">{TODO}</a>'),
        "lang": ("Langue", '<html lang="fr">\nEn arabe : <html lang="ar" dir="rtl">'),
        "mobile": ("Affichage mobile", '<meta name="viewport" content="width=device-width, initial-scale=1">\n\nTester ensuite chaque page sur téléphone. Un site ancien peut demander une refonte.'),
        "contact": ("Bouton WhatsApp", f'<a href="https://wa.me/216{TODO}">Écrivez-nous sur WhatsApp</a>'),
        "share_image": ("Image de partage", f'<meta property="og:title" content="{attr(facts["title"] or name)}">\n<meta property="og:image" content="{TODO} image 1200 x 630">'),
        "favicon": ("Icône", '<link rel="icon" href="/favicon.png">'),
        "placeholder": ("Texte de remplissage", "Remplacer tout le « lorem ipsum » par le vrai texte du client."),
        "image_size": ("Taille des images", "Ajouter width et height à chaque balise img."),
    }
    def seen(id):
        data = next((c["data"] for c in result["checks"] if c["id"] == id), {})
        return "\n".join(f"- {text}" for text in data.get("examples", []))

    snippets |= {
        "small_text": ("Texte à agrandir", f"Viser 16 px pour le texte courant et 12 px au minimum.\n\nExemples :\n{seen('small_text')}"),
        "contrast": ("Contraste à renforcer", f"Viser un rapport de 4,5 (3 pour les grands titres).\n\nExemples :\n{seen('contrast')}"),
        "overflow": ("Débordement sur mobile", "Chercher l'élément plus large que l'écran : image, tableau ou bloc à largeur fixe.\nimg { max-width: 100%; height: auto; }"),
        "tap_size": ("Boutons à agrandir", "Zone de 44 x 44 px conseillée, 24 x 24 px au minimum, avec de l'espace entre les liens."),
        "crowded": ("Premier écran à simplifier", "Garder une promesse, une image et un seul bouton principal. Déplacer le reste plus bas ou dans le menu."),
        "fonts": ("Polices à réduire", "Garder deux polices : une pour les titres, une pour le texte."),
        "colors": ("Palette à resserrer", "Une couleur principale, une couleur d'accent, des neutres. À définir avec le designer."),
        "stretched": ("Images déformées", "img { object-fit: cover; } ou recadrer les images au bon format."),
        "blurry": ("Images floues", "Demander les originaux au client et exporter au double de la taille affichée."),
        "long_lines": ("Lignes trop longues", "p { max-width: 65ch; }"),
        "dated": ("Refonte à proposer", "Réparer coûterait souvent plus cher que refaire. Proposer une refonte, en gardant les adresses des pages ou en les redirigeant en 301."),
        "generic": ("Identité à créer", "Proposer de vraies photos, une palette propre à la marque et des icônes dessinées. Rester prudent : ces signes ne prouvent pas l'usage d'une IA."),
    }
    snippets |= {
        "forces_https": ("Forcer HTTPS", "Activer « Forcer HTTPS » chez l'hébergeur, ou dans .htaccess :\n\nRewriteEngine On\nRewriteCond %{HTTPS} off\nRewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]\n\nTester d'abord : derrière Cloudflare ou un proxy, cette règle peut créer une boucle."),
        "certificate": ("Renouveler le certificat", "Vérifier que le renouvellement automatique (Let's Encrypt ou hébergeur) fonctionne."),
        "mixed_content": ("Adresses à passer en https://", seen("mixed_content")),
        "safe_forms": ("Formulaires à corriger", f"Changer l'adresse d'envoi en https:// :\n{seen('safe_forms')}"),
        "old_software": ("Mises à jour", "1. Sauvegarde complète, fichiers et base de données.\n2. Mettre à jour sur une copie du site.\n3. Tester commandes, formulaires et paiement.\n4. Appliquer sur le vrai site.\n\nUn hébergeur peut corriger lui-même une ancienne version de PHP : lui demander avant de conclure."),
        "cookies": ("Cookies de session", "Ajouter Secure, HttpOnly et SameSite=Lax. En PHP :\nsession.cookie_secure = 1\nsession.cookie_httponly = 1\nsession.cookie_samesite = Lax"),
        "protections": ("En-têtes de sécurité", 'Dans .htaccess :\n\nHeader always set X-Content-Type-Options "nosniff"\nHeader always set X-Frame-Options "SAMEORIGIN"\nHeader always set Strict-Transport-Security "max-age=86400"\n\nHSTS : commencer à un jour, puis augmenter quand tout marche en HTTPS.\nCSP : la préparer en mode Report-Only, car elle peut bloquer des scripts utiles.'),
        "email_spoofing": ("Réglage DMARC", f'Enregistrement DNS de type TXT, nom : _dmarc\nv=DMARC1; p=none; rua=mailto:{TODO}\n\nVérifier aussi SPF et DKIM. Lire les rapports quelques semaines, puis passer à p=quarantine. Aller trop vite peut bloquer les vrais e-mails du client.'),
        "versions": ("Masquer les versions", "PHP : expose_php = Off\nApache : ServerTokens Prod\nnginx : server_tokens off;\n\nMasquer ne remplace pas les mises à jour."),
    }
    return [{"id": c["id"], "title": snippets[c["id"]][0], "code": snippets[c["id"]][1]}
            for c in result["checks"] if c["status"] != "pass"]


def schema(result: dict, name: str) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": name,
        "url": result["url"],
        "telephone": f"+216 {TODO}",
        "address": {"@type": "PostalAddress", "streetAddress": TODO, "addressLocality": TODO, "addressCountry": "TN"},
        "openingHours": TODO,
        "sameAs": result["facts"]["socials"],
    }
    # "<" is escaped so page content cannot close the script tag.
    body = json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    return f'<script type="application/ld+json">\n{body}\n</script>'
