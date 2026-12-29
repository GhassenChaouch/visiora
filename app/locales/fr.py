"""French wording, the reference. en.py and tn.py hold the same names and keys."""

ERRORS = {
    "invalid": "Cette adresse ne semble pas correcte. Essayez sous la forme monsite.tn.",
    "dns": "Ce site est introuvable. Vérifiez l'orthographe de l'adresse.",
    "blocked": "Cette adresse ne peut pas être analysée. Entrez un site public.",
    "timeout": "Le site met trop de temps à répondre. Réessayez dans quelques minutes.",
    "ssl": "Le certificat de sécurité du site est invalide. Vos visiteurs voient sans doute une alerte.",
    "unreachable": "Impossible de joindre ce site. Vérifiez qu'il est bien en ligne.",
    "too_big": "La page est trop lourde pour être analysée.",
    "redirects": "Le site redirige en boucle. Vos visiteurs ont probablement le même problème.",
    "refused": "Le site bloque les analyses automatiques. Nous préférons ne pas le noter plutôt que de donner un faux score.",
    "parked": "Ce domaine semble être à vendre ou sans site actif.",
    "http_error": "Cette page renvoie une erreur. Essayez avec la page d'accueil.",
    "not_html": "Cette adresse ne mène pas à une page web.",
    "internal": "Nous n'avons pas réussi à analyser cette page. Le problème vient de notre outil, pas de votre site.",
    "overloaded": "Beaucoup d'analyses sont en cours. Réessayez dans une minute.",
    "competitor": "L'adresse d'un concurrent ne semble pas correcte. Essayez sous la forme concurrent.tn.",
    "busy": "Vous avez lancé beaucoup d'analyses. Réessayez dans une heure.",
    "no_image": "Choisissez une image à analyser.",
    "bad_image": "Ce fichier n'est pas une image lisible. Utilisez un JPG, un PNG ou un WebP.",
    "image_too_big": "Cette image est trop lourde. La limite est de 10 Mo.",
    "image_too_small": "Cette image est trop petite pour être analysée. Envoyez l'original.",
    "quiz_missing": "Il manque une réponse. Répondez à toutes les questions et indiquez le nom de votre commerce.",
    "contact": "Entrez un numéro WhatsApp ou un e-mail valide.",
    "consent": "Cochez la case pour que nous puissions vous contacter.",
}

CATEGORIES = {
    "seo": ("Google", "Votre site est-il facile à trouver et à comprendre pour Google ?"),
    "geo": ("IA", "ChatGPT, Perplexity et les autres peuvent-ils lire et citer votre site ?"),
    "ux": ("Visiteurs", "Vos visiteurs peuvent-ils vous joindre et utiliser le site sans gêne ?"),
    "design": ("Design", "Le site est-il lisible, soigné et à jour, sur téléphone comme sur ordinateur ?"),
    "security": ("Sécurité", "Les protections visibles de l'extérieur sont-elles en place ?"),
}

# id: (problem, why it matters, title when it passes)
CHECKS = {
    "indexable": ("Votre page demande à Google de ne pas l'afficher", "Tant que ce réglage est actif, elle ne peut pas apparaître dans les résultats.", "Google a le droit d'afficher la page"),
    "https": ("Votre site n'est pas sécurisé", "Les navigateurs affichent « Non sécurisé », ce qui fait fuir des clients avant même la lecture.", "Connexion sécurisée"),
    "title": ("Le titre de votre page est absent ou mal dimensionné", "C'est la première ligne que l'on lit sur Google. Longueur actuelle : {length} caractères, visez 15 à 65.", "Titre de page bien dimensionné"),
    "description": ("La description pour Google est absente ou mal dimensionnée", "Google peut alors afficher un extrait au hasard. Longueur actuelle : {length} caractères, visez 70 à 170.", "Description bien dimensionnée"),
    "h1": ("La page n'a pas un titre principal unique", "Google et les IA comprennent moins vite votre activité. Titres principaux trouvés : {count}.", "Un titre principal clair"),
    "content": ("Votre page contient peu de texte", "Avec {count} mots lisibles, il y a peu de matière pour répondre aux recherches de vos clients.", "Assez de texte pour Google"),
    "speed": ("Votre serveur répond lentement", "Il a mis {seconds} s à répondre pendant notre test. Sur mobile, beaucoup de visiteurs n'attendent pas.", "Le serveur répond vite"),
    "sitemap": ("Aucun plan de site trouvé", "Google peut mettre plus de temps à découvrir vos pages.", "Plan de site présent"),
    "canonical": ("L'adresse officielle de la page n'est pas indiquée", "Si la page existe à plusieurs adresses, Google peut hésiter entre elles.", "Adresse officielle indiquée"),
    "image_alt": ("Des images n'ont pas de description", "{missing} images sur {total} sont muettes pour Google et pour les personnes malvoyantes.", "Images décrites"),
    "site_titles": ("Des pages n'ont pas leur propre titre", "Leur titre est absent ou identique à celui d'une autre page, donc Google distingue mal vos pages. Pages concernées : {count} sur {total}.", "Chaque page a son propre titre"),
    "site_descriptions": ("Des pages n'ont pas leur propre description", "Leur description est absente ou copiée. Pages concernées : {count} sur {total}.", "Chaque page a sa propre description"),
    "thin_pages": ("Des pages sont presque vides", "Elles montrent moins de 80 mots aux robots, même si l'écran paraît rempli, et risquent de ne pas ressortir dans les recherches. Pages concernées : {count} sur {total}.", "Pages assez remplies"),
    "broken_links": ("Des liens mènent à une page introuvable", "Liens cassés trouvés : {count}. Le client qui clique tombe sur une erreur et repart.", "Aucun lien cassé trouvé"),
    "ai_bots": ("Votre site bloque des moteurs d'IA", "Ces robots n'ont pas le droit de lire la page : {bots}. Ils peuvent donc recommander vos concurrents à votre place.", "Les moteurs d'IA peuvent lire la page"),
    "readable": ("Les IA voient une page presque vide", "Seulement {count} mots sont lisibles sans exécuter le code du site. Beaucoup de robots ne voient rien de plus.", "Texte lisible par les IA"),
    "schema": ("Votre entreprise n'est pas décrite aux machines", "Aucune fiche structurée ne précise clairement votre nom, votre activité et votre adresse.", "Entreprise décrite en données structurées"),
    "questions": ("Vous ne répondez pas aux questions de vos clients", "Les IA citent volontiers des réponses claires. Questions trouvées sur le site : {count}.", "Le site répond à des questions"),
    "social_links": ("Vos réseaux sociaux ne sont pas reliés au site", "Ces liens aident à confirmer que le site et vos pages appartiennent à la même entreprise.", "Réseaux sociaux reliés"),
    "identity": ("Vos coordonnées sont absentes ou incomplètes", "Un téléphone et un e-mail visibles rassurent les clients et confirment que l'entreprise existe.", "Coordonnées visibles"),
    "lang": ("La langue de la page n'est pas indiquée", "Les moteurs doivent la deviner, ce qui est risqué quand on mélange français et arabe.", "Langue indiquée"),
    "mobile": ("Votre site n'est pas prêt pour le mobile", "Sur téléphone, le texte risque d'être minuscule et les boutons difficiles à toucher.", "Affichage mobile prévu"),
    "contact": ("Vous contacter demande trop d'efforts", "Aucun lien direct pour appeler, écrire ou ouvrir WhatsApp depuis cette page.", "Contact en un geste"),
    "share_image": ("Votre site se partage sans image choisie", "Sur Facebook ou WhatsApp, le lien peut paraître vide ou peu soigné.", "Image de partage prête"),
    "favicon": ("Votre site n'a pas d'icône déclarée", "Il est plus difficile à reconnaître parmi les onglets ouverts.", "Icône présente"),
    "placeholder": ("Du texte de remplissage est resté en ligne", "Un « lorem ipsum » visible fait douter du sérieux de l'entreprise.", "Aucun texte de remplissage"),
    "image_size": ("La page peut bouger pendant le chargement", "{missing} images sur {total} n'annoncent pas leur taille, ce qui peut déplacer le contenu sous le doigt.", "Images aux dimensions annoncées"),
    "small_text": ("Le texte est trop petit sur téléphone", "{percent} % du texte s'affiche en dessous de 12 pixels. Vos visiteurs doivent zoomer pour lire.", "Texte lisible sur téléphone"),
    "contrast": ("Une partie du texte se lit mal", "{percent} % du texte mesuré est trop pâle par rapport à son fond, surtout en plein soleil sur un téléphone.", "Texte bien contrasté"),
    "overflow": ("La page dépasse de l'écran du téléphone", "Elle est plus large que l'écran de {pixels} pixels. Il faut la faire glisser de côté pour tout voir.", "La page tient dans l'écran du téléphone"),
    "tap_size": ("Des boutons sont trop petits pour le doigt", "{percent} % des liens et boutons sont plus petits que la taille conseillée. On touche facilement le mauvais.", "Boutons faciles à toucher"),
    "crowded": ("Le premier écran est surchargé", "{count} liens et boutons se disputent l'attention dès l'ouverture. Le visiteur ne sait pas où cliquer.", "Premier écran clair"),
    "fonts": ("Trop de polices différentes", "{count} polices se mélangent sur la page, ce qui donne une impression de désordre.", "Polices cohérentes"),
    "colors": ("Trop de couleurs différentes", "{count} familles de couleurs vives sont utilisées. L'image de marque devient difficile à retenir.", "Couleurs cohérentes"),
    "stretched": ("Des images sont déformées", "Images étirées ou écrasées : {count} sur {total}. Vos produits paraissent moins sérieux.", "Images aux bonnes proportions"),
    "blurry": ("Des images sont floues", "Images trop petites pour leur emplacement : {count} sur {total}.", "Images nettes"),
    "long_lines": ("Des lignes de texte sont trop longues", "Sur ordinateur, l'œil se perd en revenant à la ligne. Paragraphes concernés : {count}.", "Lignes de texte confortables"),
    "dated": ("Le site paraît ancien", "Techniques d'une autre époque repérées : {signs}. Elles peuvent faire douter que l'entreprise soit encore active.", "Construction moderne"),
    "generic": ("Le site ressemble à un modèle tout prêt", "Éléments très courants dans les modèles et les sites générés : {signs}. Vous risquez de ressembler à tout le monde. Cela ne prouve pas l'usage d'une IA.", "Peu de signes de modèle tout prêt"),
    "forces_https": ("On peut visiter votre site sans protection", "L'adresse en http:// ne renvoie pas vers la version sécurisée. Sur un Wi-Fi public, ce que tapent vos clients peut être lu.", "Version sécurisée imposée"),
    "certificate": ("Votre certificat de sécurité expire bientôt", "Jours restants : {days}. S'il expire, une grande alerte bloquera vos visiteurs.", "Certificat valide"),
    "mixed_content": ("Des éléments non sécurisés sont chargés", "Images, scripts ou styles appelés en http:// : {count}. Le navigateur peut les bloquer et casser l'affichage.", "Tous les éléments sont chargés en sécurité"),
    "safe_forms": ("Un formulaire envoie les données sans protection", "Les informations de vos clients peuvent être lues pendant l'envoi. Formulaires concernés : {count}.", "Aucun formulaire non sécurisé trouvé"),
    "old_software": ("Le site utilise des logiciels dépassés", "Versions qui ne sont plus maintenues ou qui ont des failles connues : {names}. Une mise à jour est conseillée.", "Aucun logiciel dépassé repéré"),
    "cookies": ("Des cookies de connexion sont mal protégés", "Il manque une protection sur : {names}. Une session pourrait être volée plus facilement si le site a une autre faille.", "Cookies de connexion protégés"),
    "protections": ("Des protections du navigateur ne sont pas activées", "Il manque : {names}. Ce ne sont pas des failles, mais des barrières utiles en cas d'attaque.", "Protections du navigateur activées"),
    "email_spoofing": ("Votre nom de domaine est mal protégé contre les faux e-mails", "Sans réglage DMARC strict, un escroc peut plus facilement écrire à vos clients en se faisant passer pour vous.", "Domaine protégé contre les faux e-mails"),
    "versions": ("Le site affiche les versions de ses logiciels", "Visible par tous : {names}. Cela aide les attaquants à chercher une faille connue.", "Versions des logiciels non affichées"),
}


CONTACTS = {
    "phone": "Téléphone", "whatsapp": "WhatsApp", "email": "E-mail", "address": "Adresse", "hours": "Horaires",
    "map": "Plan d'accès", "form": "Formulaire de contact", "facebook": "Facebook", "instagram": "Instagram",
}


POSTER_CATEGORIES = {
    "modern": ("Style moderne", "Ressemble-t-elle aux affiches qui attirent aujourd'hui ?"),
    "message": ("Message", "Sait-on ce que vous vendez et comment vous joindre ?"),
    "read": ("Lisibilité", "Peut-on tout lire du premier coup d'œil ?"),
    "image": ("Fichier", "L'image est-elle prête à être publiée ou imprimée ?"),
    "style": ("Style", "La mise en page est-elle claire et soignée ?"),
    "authentic": ("Allure", "L'affiche paraît-elle unique, ou faite par une IA ?"),
}
POSTER_USES = {"social": "Sur les réseaux", "print": "Imprimée"}

# id: (problem, why it matters, title when it passes, how to improve it: shown to the owner and in the designer's brief)
POSTER_CHECKS = {
    "style_text": ("Il y a trop de texte", "Votre affiche contient {mine} lignes de texte. Nos exemples modernes en ont environ {good}.", "Peu de texte", "Garder le titre, l'offre, le prix et le contact. Mettre le reste dans la légende de la publication."),
    "style_space": ("L'affiche manque d'espace vide", "Environ {mine} % de la surface est libre, contre {good} % dans nos exemples modernes. L'œil ne sait pas où se poser.", "De l'espace pour respirer", "Choisir une seule grande image et laisser du vide autour du titre."),
    "style_details": ("Il y a trop de petits détails", "Ils couvrent environ {mine} % de l'affiche, contre {good} % dans nos exemples modernes. Elle paraît chargée.", "Une image simple", "Retirer les icônes, les cadres et les effets qui n'aident pas à vendre."),
    "style_colors": ("Il y a trop de couleurs différentes", "Environ {mine} couleurs se partagent l'affiche, contre {good} dans nos exemples modernes.", "Des couleurs bien choisies", "Garder une couleur principale et une couleur d'accent, puis du blanc, du noir ou du gris."),
    "text": ("Nous n'avons trouvé aucun texte", "Sans texte lisible, on ne sait ni ce que vous vendez ni comment vous joindre.", "", "Ajouter l'offre, le nom et le contact."),
    "reach": ("Nous n'avons pas trouvé de contact", "Pas de téléphone, de page ni de site repéré. Un client intéressé ne sait pas comment acheter.", "Contact visible", "Ajouter le numéro WhatsApp en bas, en grand, avec le nom de la page."),
    "price": ("Nous n'avons pas trouvé de prix", "Beaucoup de clients veulent une idée du prix avant d'écrire. Un « à partir de » suffit souvent.", "Prix ou remise visible", "Placer un prix, ou « à partir de », juste à côté de l'offre."),
    "action": ("L'affiche ne dit pas quoi faire ensuite", "Un mot comme « Réservez » ou « Commandez » guide le client vers vous.", "Prochaine étape claire", "Écrire « Réservez », « Commandez » ou « Appelez » juste avant le contact."),
    "tiny": ("Du texte sera trop petit sur un téléphone", "Il faudra agrandir l'image pour le lire. Lignes concernées : {count}.", "Texte assez grand sur un téléphone", "Agrandir les lignes importantes et supprimer les autres."),
    "tiny_print": ("Du texte sera trop petit une fois imprimé", "Il fera moins de 3 mm de haut sur une feuille A4. Lignes concernées : {count}.", "Texte assez grand pour l'impression", "Agrandir les lignes importantes et supprimer les autres."),
    "faint": ("Du texte se confond avec le fond", "Il devient difficile à lire en plein soleil ou sur un écran peu lumineux. Lignes concernées : {count}.", "Texte bien détaché du fond", "Foncer le texte, éclaircir le fond ou placer une bande de couleur unie derrière."),
    "wordy": ("Il y a beaucoup de texte", "Environ {words} mots. On regarde une affiche quelques secondes seulement.", "Texte court", "Garder l'offre, le prix et le contact. Mettre le reste dans la légende de la publication."),
    "focus": ("Aucun texte ne ressort vraiment", "Les lignes ont presque toutes la même taille. L'œil ne sait pas par où commencer.", "Un titre qui ressort", "Doubler la taille du titre par rapport au reste."),
    "resolution_print": ("L'image est trop petite pour l'impression", "Elle mesure {width} x {height} pixels. Elle risque d'être floue en A4 ou plus grand.", "Taille suffisante pour une feuille A4", "Repartir du fichier source, 300 dpi au format final."),
    "resolution": ("L'image est trop petite", "Elle mesure {width} x {height} pixels. Elle sera floue une fois agrandie ou imprimée.", "Taille suffisante pour les réseaux", "Repartir du fichier source. 1080 x 1350 px au minimum pour les réseaux, 300 dpi pour l'impression."),
    "format": ("Le format n'est pas standard", "Avec {width} x {height} pixels, les réseaux risquent de couper les bords, donc parfois le prix ou le téléphone.", "Format adapté", "Préparer une version 4:5 pour les publications et une version 9:16 pour les stories."),
    "compression": ("L'image est abîmée par la compression", "Des bavures apparaissent autour du texte. Cela arrive quand une image est renvoyée plusieurs fois.", "Fichier peu compressé", "Exporter depuis le fichier source, en PNG ou en JPG de haute qualité."),
    "sharpness": ("L'image manque de netteté", "Le texte et les détails paraissent flous, surtout sur un téléphone.", "Image nette", "Remplacer la photo floue et réexporter l'affiche depuis le fichier d'origine."),
    "tones": ("L'image paraît terne", "Les zones claires et sombres se ressemblent. L'affiche se remarque moins dans un fil d'actualité.", "Contrastes francs", "Renforcer l'écart entre le fond et le texte."),
    "busy": ("L'affiche est très chargée", "{percent} % de l'image contient des détails marqués. L'œil ne sait pas où se poser.", "Assez d'espace pour respirer", "Retirer les éléments secondaires et laisser du vide autour de l'offre."),
    "palette": ("Trop de couleurs vives", "{count} familles de couleurs vives se partagent l'affiche. Votre marque devient plus difficile à reconnaître.", "Couleurs maîtrisées", "Garder une couleur principale, une couleur d'accent, puis du blanc, du noir ou du gris."),
}
AI_LOOK = {
    "low": "Peu de signes visibles d'IA",
    "medium": "Quelques éléments font penser à une IA",
    "high": "L'affiche donne une forte impression d'IA",
}


SITE_VERDICTS = (
    (9, "Votre site a des bases solides. L'étape suivante : se démarquer de vos concurrents."),
    (7, "Votre site a de bonnes bases, mais des points importants restent à corriger."),
    (5, "Votre site est encore flou pour les moteurs. Des clients peuvent passer sans vous voir."),
    (0, "Votre site est très difficile à lire pour les moteurs. Commencez par les problèmes ci-dessous."),
)
QUIZ_VERDICTS = (
    (8, "Votre visibilité repose sur de bonnes bases. Il reste quelques détails à régler."),
    (5, "Vous avez déjà des bases, mais des clients peuvent se perdre en chemin."),
    (0, "Un nouveau client peut avoir du mal à vous trouver ou à vous choisir. Commencez par les points ci-dessous."),
)
POSTER_VERDICTS = {
    "before": {"print": "de l'imprimer", "social": "de la publier"},
    "crowded": "Votre affiche paraît chargée à côté des affiches modernes. Allégez-la avant {before}.",
    "unread": "L'image est claire. Faites relire le texte avant {before}.",
    "ready": "Votre affiche est prête. Montrez-la à quelqu'un avant {before}.",
    "fix": "Corrigez quelques points avant {before}.",
    "wait": "Attendez avant {before}. Commencez par les points ci-dessous.",
}

QUIZ_CATEGORIES = {
    "find": ("Trouver", "Un nouveau client tombe-t-il sur vous ?"),
    "contact": ("Contacter", "Peut-il vous joindre sans chercher ?"),
    "trust": ("Convaincre", "A-t-il envie de vous choisir ?"),
}
SERVICES = {
    "seo": "Référencement Google et IA",
    "website": "Création ou refonte de site",
    "poster": "Création d'affiches",
    "plan": "Plan marketing",
}

# Options are (answer shown in the quiz, title shown in the report).
QUIZ = {
    "maps": {
        "ask": "Votre commerce a-t-il une fiche sur Google Maps ?",
        "options": {
            "full": ("Oui, complète et à jour", "Fiche Google Maps à jour"),
            "partial": ("Oui, mais incomplète ou ancienne", "Votre fiche Google Maps est incomplète"),
            "no": ("Non", "Vous n'êtes pas sur Google Maps"),
            "unknown": ("Je ne sais pas", "Votre présence sur Google Maps est à vérifier"),
            "online": ("Je vends uniquement en ligne", ""),
        },
        "impact": "Quand quelqu'un cherche un commerce près de lui, Google affiche souvent la carte en premier.",
        "step": "Cherchez votre commerce sur Google Maps. Créez la fiche ou demandez-en l'accès, puis ajoutez horaires, téléphone et photos. C'est gratuit.",
    },
    "search": {
        "ask": "Si on tape votre activité et votre ville sur Google, vous voit-on ?",
        "hint": "Par exemple « pâtisserie Sousse », sans écrire votre nom.",
        "options": {
            "top": ("Oui, sur la première page", "Visible sur la première page de Google"),
            "far": ("Oui, mais il faut chercher", "Vous apparaissez trop loin sur Google"),
            "no": ("Non", "Google ne vous montre pas aux nouveaux clients"),
            "unknown": ("Je ne sais pas", "Votre place sur Google est à vérifier"),
        },
        "impact": "Ceux qui ne connaissent pas encore votre nom risquent de trouver d'abord vos concurrents.",
        "step": "Faites la recherche en navigation privée et notez qui apparaît avant vous. Comparez leurs fiches et leurs avis aux vôtres.",
    },
    "website": {
        "ask": "Avez-vous un site web ?",
        "options": {
            "good": ("Oui, à jour et lisible sur téléphone", "Site web à jour"),
            "old": ("Oui, mais il est ancien ou peu pratique", "Votre site web a vieilli"),
            "no": ("Non, ou seulement une page Facebook ou Instagram", "Vous n'avez pas de site à vous"),
        },
        "impact": "Un site répond aux questions des clients même quand vous êtes fermé, et il donne à Google et aux IA de quoi parler de vous.",
        "step": "Écrivez sur une page ce que vous vendez, vos prix, votre adresse et vos horaires. Une seule page claire suffit pour commencer.",
    },
    "contact": {
        "ask": "Votre numéro ou WhatsApp est-il visible partout où l'on vous trouve ?",
        "hint": "Google, Facebook, Instagram, site et affiches.",
        "options": {
            "everywhere": ("Oui, partout", "Numéro visible partout"),
            "some": ("À certains endroits", "Votre numéro manque à certains endroits"),
            "no": ("Non, il faut m'écrire ou chercher", "Votre numéro est difficile à trouver"),
        },
        "impact": "Un client pressé qui ne trouve pas votre numéro peut appeler le commerce suivant.",
        "step": "Mettez le même numéro sur toutes vos pages et ajoutez le bouton WhatsApp sur Facebook et Instagram.",
    },
    "info": {
        "ask": "Trouve-t-on vos horaires, votre adresse et vos prix sans vous écrire ?",
        "hint": "Si vous vendez en ligne, pensez à la livraison plutôt qu'à l'adresse.",
        "options": {
            "all": ("Oui, tout est affiché", "Informations pratiques affichées"),
            "some": ("Une partie seulement", "Il manque des informations pratiques"),
            "no": ("Non", "Vos informations pratiques ne sont pas affichées"),
        },
        "impact": "Chaque question sans réponse demande un effort au client. Certains abandonnent sans vous le dire.",
        "step": "Notez les trois questions que l'on vous pose le plus, puis affichez les réponses en haut de vos pages.",
    },
    "reply": {
        "ask": "En combien de temps répondez-vous aux messages ?",
        "options": {
            "hour": ("Moins d'une heure en journée", "Réponses rapides"),
            "day": ("Dans la journée", "Vos réponses peuvent être plus rapides"),
            "later": ("Le lendemain ou plus tard", "Vos clients attendent trop longtemps une réponse"),
        },
        "impact": "Un client écrit souvent à plusieurs commerces. Le premier qui répond a une longueur d'avance.",
        "step": "Activez un message d'accueil dans WhatsApp Business et préparez des réponses rapides pour les prix et les horaires.",
    },
    "reviews": {
        "ask": "Avez-vous des avis de clients sur Google ou Facebook ?",
        "options": {
            "many": ("Oui, plus de 10, dont des récents", "Avis nombreux et récents"),
            "few": ("Quelques-uns, ou des anciens", "Vous avez trop peu d'avis récents"),
            "no": ("Aucun", "Vous n'avez aucun avis en ligne"),
        },
        "impact": "Entre deux commerces inconnus, les avis aident à choisir.",
        "step": "Envoyez le lien d'avis à vos cinq derniers clients satisfaits et répondez à chaque avis. N'achetez jamais de faux avis.",
    },
    "social": {
        "ask": "Quand avez-vous publié pour la dernière fois sur vos réseaux ?",
        "options": {
            "week": ("Cette semaine", "Réseaux actifs"),
            "month": ("Ce mois-ci", "Vos publications sont trop espacées"),
            "no": ("Il y a plus longtemps, ou jamais", "Vos réseaux paraissent abandonnés"),
        },
        "impact": "Une page sans nouvelles laisse un doute : est-ce encore ouvert ?",
        "step": "Prévoyez une publication par semaine : un produit, un client content, une nouveauté.",
    },
    "posters": {
        "ask": "Vos affiches et publications montrent-elles l'offre, le prix et le contact ?",
        "options": {
            "always": ("Toujours", "Affiches complètes"),
            "sometimes": ("Pas toujours", "Vos affiches oublient parfois l'essentiel"),
            "rarely": ("Rarement", "Vos affiches ne disent pas quoi acheter ni comment"),
            "none": ("Je n'en fais pas", ""),
        },
        "impact": "Une belle affiche sans prix ni contact attire le regard, mais n'indique pas quoi faire ensuite.",
        "step": "Montrez votre dernière affiche trois secondes à quelqu'un. Demandez-lui ce que vous vendez et comment commander.",
    },
    "brand": {
        "ask": "Reconnaît-on votre commerce d'une publication à l'autre ?",
        "hint": "Même logo, mêmes couleurs, même style.",
        "options": {
            "yes": ("Oui", "Image reconnaissable"),
            "partly": ("Plus ou moins", "Votre image change d'une publication à l'autre"),
            "no": ("Non, chaque publication est différente", "On ne reconnaît pas votre commerce"),
        },
        "impact": "Si tout change à chaque fois, le client voit vos publications sans retenir votre nom.",
        "step": "Choisissez un logo, deux couleurs et une police, puis gardez-les partout pendant trois mois.",
    },
}

VALUES = {}  # the checks already speak French
