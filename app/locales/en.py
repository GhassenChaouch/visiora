"""English wording. Same names and keys as fr.py; a test checks that nothing is missing."""

ERRORS = {
    "invalid": "This address doesn't look right. Try something like mysite.tn.",
    "dns": "We can't find this website. Check the spelling of the address.",
    "blocked": "We can't check this address. Enter a public website.",
    "timeout": "The website takes too long to answer. Try again in a few minutes.",
    "ssl": "The website's security certificate is not valid. Your visitors probably see a warning.",
    "unreachable": "We can't reach this website. Check that it is online.",
    "too_big": "The page is too heavy to check.",
    "redirects": "The website redirects in a loop. Your visitors probably have the same problem.",
    "refused": "The website blocks automatic checks. We prefer to give no score rather than a wrong one.",
    "parked": "This domain seems to be for sale, or has no active website.",
    "http_error": "This page returns an error. Try the home page.",
    "not_html": "This address doesn't lead to a web page.",
    "internal": "We couldn't check this page. The problem is in our tool, not your website.",
    "overloaded": "Many checks are running. Try again in a minute.",
    "competitor": "A competitor's address doesn't look right. Try something like competitor.tn.",
    "busy": "You have run a lot of checks. Try again in an hour.",
    "no_image": "Choose an image to check.",
    "bad_image": "This file is not an image we can read. Use a JPG, PNG or WebP.",
    "image_too_big": "This image is too heavy. The limit is 10 MB.",
    "image_too_small": "This image is too small to check. Send the original.",
    "quiz_missing": "An answer is missing. Answer every question and enter your business name.",
    "contact": "Enter a valid WhatsApp number or email.",
    "consent": "Tick the box so that we can contact you.",
}

CATEGORIES = {
    "seo": ("Google", "Can Google find and understand your website easily?"),
    "geo": ("AI", "Can ChatGPT, Perplexity and others read and quote your website?"),
    "ux": ("Visitors", "Can visitors contact you and use the website without trouble?"),
    "design": ("Design", "Is the website clear, tidy and up to date on phones and computers?"),
    "security": ("Security", "Are the protections we can see from outside in place?"),
}

CHECKS = {
    "indexable": ("Your page asks Google not to show it", "While this setting is on, the page can't appear in search results.", "Google is allowed to show the page"),
    "https": ("Your website is not secure", "Browsers show “Not secure”, which scares customers away before they read anything.", "Secure connection"),
    "title": ("Your page title is missing or the wrong length", "It is the first line people read on Google. Current length: {length} characters, aim for 15 to 65.", "Page title has a good length"),
    "description": ("The description for Google is missing or the wrong length", "Google may then show a random extract. Current length: {length} characters, aim for 70 to 170.", "Description has a good length"),
    "h1": ("The page doesn't have one single main title", "Google and AI tools find it harder to understand your business. Main titles found: {count}.", "One clear main title"),
    "content": ("Your page has little text", "With {count} readable words, there is little to match what your customers search for.", "Enough text for Google"),
    "speed": ("Your server answers slowly", "It took {seconds} s to answer during our test. On a phone, many visitors won't wait.", "The server answers quickly"),
    "sitemap": ("No sitemap found", "Google may take longer to discover your pages.", "Sitemap found"),
    "canonical": ("The page's official address is not given", "If the page exists at several addresses, Google may hesitate between them.", "Official address given"),
    "image_alt": ("Some images have no description", "{missing} of {total} images say nothing to Google or to people with poor eyesight.", "Images are described"),
    "site_titles": ("Some pages don't have their own title", "Their title is missing or the same as another page's, so Google can't tell them apart. Pages affected: {count} of {total}.", "Every page has its own title"),
    "site_descriptions": ("Some pages don't have their own description", "Their description is missing or copied. Pages affected: {count} of {total}.", "Every page has its own description"),
    "thin_pages": ("Some pages are almost empty", "They show robots fewer than 80 words, even if the screen looks full, and may not come up in searches. Pages affected: {count} of {total}.", "Pages have enough content"),
    "broken_links": ("Some links lead to a missing page", "Broken links found: {count}. A customer who clicks gets an error and leaves.", "No broken link found"),
    "ai_bots": ("Your website blocks AI search engines", "These robots are not allowed to read the page: {bots}. They may recommend your competitors instead.", "AI search engines can read the page"),
    "readable": ("AI tools see an almost empty page", "Only {count} words can be read without running the website's code. Many robots see nothing more.", "AI tools can read the text"),
    "schema": ("Your business is not described for machines", "No structured data clearly gives your name, activity and address.", "Business described in structured data"),
    "questions": ("You don't answer your customers' questions", "AI tools like to quote clear answers. Questions found on the website: {count}.", "The website answers questions"),
    "social_links": ("Your social pages are not linked to the website", "These links help confirm that the website and your pages belong to the same business.", "Social pages are linked"),
    "identity": ("Your contact details are missing or incomplete", "A visible phone number and email reassure customers and confirm that the business exists.", "Contact details are visible"),
    "lang": ("The page's language is not given", "Search engines have to guess it, which is risky when French and Arabic are mixed.", "Language is given"),
    "mobile": ("Your website is not ready for phones", "On a phone, the text may be tiny and the buttons hard to tap.", "Made to work on phones"),
    "contact": ("It takes too much effort to contact you", "This page has no direct link to call, write or open WhatsApp.", "Contact in one tap"),
    "share_image": ("Your website is shared without a chosen image", "On Facebook or WhatsApp, the link may look empty or careless.", "Sharing image is ready"),
    "favicon": ("Your website doesn't declare an icon", "It is harder to spot among open tabs.", "Icon found"),
    "placeholder": ("Filler text is still online", "A visible “lorem ipsum” makes people doubt how serious the business is.", "No filler text"),
    "image_size": ("The page may jump while it loads", "{missing} of {total} images don't give their size, which can move things under the finger.", "Image sizes are given"),
    "small_text": ("The text is too small on a phone", "{percent}% of the text is under 12 pixels. Visitors have to zoom in to read it.", "Text is readable on a phone"),
    "contrast": ("Some of the text is hard to read", "{percent}% of the text we measured is too pale for its background, especially on a phone in the sun.", "Text has good contrast"),
    "overflow": ("The page is wider than the phone screen", "It is {pixels} pixels too wide. People have to slide it sideways to see everything.", "The page fits the phone screen"),
    "tap_size": ("Some buttons are too small for a finger", "{percent}% of links and buttons are smaller than recommended. It is easy to tap the wrong one.", "Buttons are easy to tap"),
    "crowded": ("The first screen is overloaded", "{count} links and buttons compete for attention at once. Visitors don't know where to click.", "Clear first screen"),
    "fonts": ("Too many different fonts", "{count} fonts are mixed on the page, which looks messy.", "Consistent fonts"),
    "colors": ("Too many different colours", "{count} families of bright colours are used. Your brand becomes hard to remember.", "Consistent colours"),
    "stretched": ("Some images are distorted", "Stretched or squashed images: {count} of {total}. Your products look less serious.", "Images have the right proportions"),
    "blurry": ("Some images are blurry", "Images too small for their space: {count} of {total}.", "Sharp images"),
    "long_lines": ("Some lines of text are too long", "On a computer, the eye gets lost going to the next line. Paragraphs affected: {count}.", "Comfortable line length"),
    "dated": ("The website looks old", "Old techniques found: {signs}. People may doubt that the business is still active.", "Modern build"),
    "generic": ("The website looks like a ready-made template", "Things often seen in templates and generated websites: {signs}. You may look like everyone else. This doesn't prove that AI was used.", "Few signs of a ready-made template"),
    "forces_https": ("People can visit your website without protection", "The http:// address doesn't lead to the secure version. On public Wi-Fi, others can read what your customers type.", "Secure version is enforced"),
    "certificate": ("Your security certificate expires soon", "Days left: {days}. If it expires, a big warning will block your visitors.", "Certificate is valid"),
    "mixed_content": ("Some items are loaded without security", "Images, scripts or styles called with http://: {count}. The browser may block them and break the page.", "Everything is loaded securely"),
    "safe_forms": ("A form sends data without protection", "Your customers' information can be read while it is sent. Forms affected: {count}.", "No unsafe form found"),
    "old_software": ("The website uses outdated software", "Versions no longer maintained, or with known flaws: {names}. An update is recommended.", "No outdated software found"),
    "cookies": ("Login cookies are poorly protected", "A protection is missing on: {names}. A session could be stolen more easily if the website has another flaw.", "Login cookies are protected"),
    "protections": ("Some browser protections are not turned on", "Missing: {names}. These are not flaws, but useful barriers in case of attack.", "Browser protections are on"),
    "email_spoofing": ("Your domain is poorly protected against fake emails", "Without a strict DMARC setting, a scammer can more easily write to your customers pretending to be you.", "Domain protected against fake emails"),
    "versions": ("The website shows its software versions", "Visible to everyone: {names}. This helps attackers look for a known flaw.", "Software versions are hidden"),
}

CONTACTS = {
    "phone": "Phone", "whatsapp": "WhatsApp", "email": "Email", "address": "Address", "hours": "Opening hours",
    "map": "Map", "form": "Contact form", "facebook": "Facebook", "instagram": "Instagram",
}

POSTER_CATEGORIES = {
    "modern": ("Modern style", "Does it look like the posters that attract people today?"),
    "message": ("Message", "Is it clear what you sell and how to reach you?"),
    "read": ("Easy to read", "Can people read everything at first glance?"),
    "image": ("File", "Is the image ready to post or print?"),
    "style": ("Style", "Is the layout clear and tidy?"),
    "authentic": ("Look", "Does the poster look unique, or made by AI?"),
}
POSTER_USES = {"social": "On social media", "print": "In print"}

POSTER_CHECKS = {
    "style_text": ("There is too much text", "Your poster has {mine} lines of text. Our modern examples have about {good}.", "Little text", "Keep the title, offer, price and contact. Put the rest in the caption of your post."),
    "style_space": ("The poster needs more empty space", "About {mine}% of it is free, against {good}% in our modern examples. The eye has nowhere to rest.", "Room to breathe", "Choose one big image and leave space around the title."),
    "style_details": ("There are too many small details", "They cover about {mine}% of the poster, against {good}% in our modern examples. It looks crowded.", "A simple image", "Remove icons, frames and effects that don't help you sell."),
    "style_colors": ("There are too many different colours", "About {mine} colours share the poster, against {good} in our modern examples.", "Well-chosen colours", "Keep one main colour and one accent, then white, black or grey."),
    "text": ("We found no text", "Without readable text, people don't know what you sell or how to reach you.", "", "Add the offer, your name and a contact."),
    "reach": ("We found no contact details", "No phone, page or website spotted. An interested customer doesn't know how to buy.", "Contact is visible", "Add your WhatsApp number at the bottom, in large type, with your page name."),
    "price": ("We found no price", "Many customers want an idea of the price before they write. “From” a price is often enough.", "Price or discount is visible", "Put a price, or “from” a price, right next to the offer."),
    "action": ("The poster doesn't say what to do next", "A word like “Book” or “Order” guides the customer to you.", "Clear next step", "Write “Book”, “Order” or “Call” just before the contact."),
    "tiny": ("Some text will be too small on a phone", "People will have to zoom in to read it. Lines affected: {count}.", "Text is big enough on a phone", "Make the important lines bigger and remove the others."),
    "tiny_print": ("Some text will be too small in print", "It will be under 3 mm high on an A4 sheet. Lines affected: {count}.", "Text is big enough for print", "Make the important lines bigger and remove the others."),
    "faint": ("Some text blends into the background", "It becomes hard to read in the sun or on a dim screen. Lines affected: {count}.", "Text stands out from the background", "Darken the text, lighten the background or put a plain band of colour behind it."),
    "wordy": ("There is a lot of text", "About {words} words. People look at a poster for only a few seconds.", "Short text", "Keep the offer, price and contact. Put the rest in the caption of your post."),
    "focus": ("No text really stands out", "The lines are almost all the same size. The eye doesn't know where to start.", "The title stands out", "Make the title twice as big as the rest."),
    "resolution_print": ("The image is too small to print", "It is {width} x {height} pixels. It may be blurry at A4 or larger.", "Big enough for an A4 sheet", "Start again from the source file, 300 dpi at the final size."),
    "resolution": ("The image is too small", "It is {width} x {height} pixels. It will be blurry when enlarged or printed.", "Big enough for social media", "Start again from the source file. At least 1080 x 1350 px for social media, 300 dpi for print."),
    "format": ("The shape is unusual", "At {width} x {height} pixels, social networks may cut the edges, and sometimes the price or phone number.", "The shape fits", "Prepare a 4:5 version for posts and a 9:16 version for stories."),
    "compression": ("The image is damaged by compression", "Smudges appear around the text. This happens when an image is forwarded many times.", "Little compression", "Export from the source file, as PNG or high-quality JPG."),
    "sharpness": ("The image is not sharp", "The text and details look blurry, especially on a phone.", "Sharp image", "Replace the blurry photo and export the poster again from the original file."),
    "tones": ("The image looks dull", "Light and dark areas look alike. The poster is easier to miss in a feed.", "Strong contrast", "Increase the difference between the background and the text."),
    "busy": ("The poster is very crowded", "{percent}% of the image is full of strong details. The eye has nowhere to rest.", "Enough room to breathe", "Remove secondary items and leave space around the offer."),
    "palette": ("Too many bright colours", "{count} families of bright colours share the poster. Your brand becomes harder to recognise.", "Colours under control", "Keep one main colour, one accent, then white, black or grey."),
}
AI_LOOK = {"low": "Few visible signs of AI", "medium": "Some things make people think of AI", "high": "The poster strongly looks like AI"}

SITE_VERDICTS = (
    (9, "Your website has a solid base. Next step: stand out from your competitors."),
    (7, "Your website has a good base, but some important points need fixing."),
    (5, "Search engines still find your website unclear. Customers may pass by without seeing you."),
    (0, "Search engines find your website very hard to read. Start with the problems below."),
)
QUIZ_VERDICTS = (
    (8, "Your visibility has a good base. A few details are left to fix."),
    (5, "You already have a base, but some customers may get lost on the way."),
    (0, "A new customer may struggle to find you or choose you. Start with the points below."),
)
POSTER_VERDICTS = {
    "before": {"print": "printing it", "social": "posting it"},
    "crowded": "Your poster looks crowded next to modern ones. Simplify it before {before}.",
    "unread": "The image is clear. Have someone check the text before {before}.",
    "ready": "Your poster is ready. Show it to someone before {before}.",
    "fix": "Fix a few points before {before}.",
    "wait": "Wait before {before}. Start with the points below.",
}

QUIZ_CATEGORIES = {
    "find": ("Find", "Does a new customer come across you?"),
    "contact": ("Contact", "Can they reach you without searching?"),
    "trust": ("Convince", "Do they feel like choosing you?"),
}
SERVICES = {"seo": "Google and AI visibility", "website": "New or redesigned website", "poster": "Poster design", "plan": "Marketing plan"}

QUIZ = {
    "maps": {
        "ask": "Is your business on Google Maps?",
        "options": {
            "full": ("Yes, complete and up to date", "Google Maps profile is up to date"),
            "partial": ("Yes, but incomplete or old", "Your Google Maps profile is incomplete"),
            "no": ("No", "You are not on Google Maps"),
            "unknown": ("I don't know", "Check whether you are on Google Maps"),
            "online": ("I only sell online", ""),
        },
        "impact": "When someone looks for a business nearby, Google often shows the map first.",
        "step": "Look for your business on Google Maps. Create the profile or ask for access, then add opening hours, phone and photos. It's free.",
    },
    "search": {
        "ask": "If someone types your activity and city into Google, do they see you?",
        "hint": "For example “pastry shop Sousse”, without your name.",
        "options": {
            "top": ("Yes, on the first page", "Visible on Google's first page"),
            "far": ("Yes, but they have to look for it", "You appear too far down on Google"),
            "no": ("No", "Google doesn't show you to new customers"),
            "unknown": ("I don't know", "Check your place on Google"),
        },
        "impact": "People who don't know your name yet may find your competitors first.",
        "step": "Search in a private window and note who comes before you. Compare their profiles and reviews with yours.",
    },
    "website": {
        "ask": "Do you have a website?",
        "options": {
            "good": ("Yes, up to date and easy to read on a phone", "Website is up to date"),
            "old": ("Yes, but it is old or hard to use", "Your website has aged"),
            "no": ("No, or only a Facebook or Instagram page", "You don't have a website of your own"),
        },
        "impact": "A website answers customers even when you are closed, and gives Google and AI tools something to say about you.",
        "step": "On one page, write what you sell, your prices, your address and your opening hours. One clear page is enough to start.",
    },
    "contact": {
        "ask": "Is your phone or WhatsApp number visible everywhere people find you?",
        "hint": "Google, Facebook, Instagram, website and posters.",
        "options": {
            "everywhere": ("Yes, everywhere", "Number visible everywhere"),
            "some": ("In some places", "Your number is missing in some places"),
            "no": ("No, they have to write to me or search", "Your number is hard to find"),
        },
        "impact": "A customer in a hurry who can't find your number may call the next shop.",
        "step": "Put the same number on all your pages and add the WhatsApp button on Facebook and Instagram.",
    },
    "info": {
        "ask": "Can people find your hours, address and prices without writing to you?",
        "hint": "If you sell online, think of delivery instead of the address.",
        "options": {
            "all": ("Yes, everything is shown", "Practical information is shown"),
            "some": ("Only part of it", "Some practical information is missing"),
            "no": ("No", "Your practical information is not shown"),
        },
        "impact": "Every unanswered question costs the customer effort. Some give up without telling you.",
        "step": "Write down the three questions people ask you most, then show the answers at the top of your pages.",
    },
    "reply": {
        "ask": "How quickly do you answer messages?",
        "options": {
            "hour": ("Within an hour during the day", "Quick replies"),
            "day": ("The same day", "Your replies could be quicker"),
            "later": ("The next day or later", "Your customers wait too long for a reply"),
        },
        "impact": "A customer often writes to several businesses. The first to answer has a head start.",
        "step": "Turn on a greeting message in WhatsApp Business and prepare quick replies for prices and opening hours.",
    },
    "reviews": {
        "ask": "Do you have customer reviews on Google or Facebook?",
        "options": {
            "many": ("Yes, more than 10, some recent", "Many recent reviews"),
            "few": ("A few, or old ones", "You have too few recent reviews"),
            "no": ("None", "You have no online reviews"),
        },
        "impact": "Between two unknown businesses, reviews help people choose.",
        "step": "Send the review link to your last five happy customers and answer every review. Never buy fake reviews.",
    },
    "social": {
        "ask": "When did you last post on social media?",
        "options": {
            "week": ("This week", "Active social pages"),
            "month": ("This month", "Your posts are too far apart"),
            "no": ("Longer ago, or never", "Your social pages look abandoned"),
        },
        "impact": "A page with no news makes people wonder: is it still open?",
        "step": "Plan one post a week: a product, a happy customer, something new.",
    },
    "posters": {
        "ask": "Do your posters and posts show the offer, price and contact?",
        "options": {
            "always": ("Always", "Complete posters"),
            "sometimes": ("Not always", "Your posters sometimes forget the essentials"),
            "rarely": ("Rarely", "Your posters don't say what to buy or how"),
            "none": ("I don't make any", ""),
        },
        "impact": "A beautiful poster with no price or contact gets attention, but doesn't say what to do next.",
        "step": "Show your latest poster to someone for three seconds. Ask them what you sell and how to order.",
    },
    "brand": {
        "ask": "Do people recognise your business from one post to the next?",
        "hint": "Same logo, same colours, same style.",
        "options": {
            "yes": ("Yes", "Recognisable look"),
            "partly": ("More or less", "Your look changes from one post to the next"),
            "no": ("No, every post is different", "People don't recognise your business"),
        },
        "impact": "If everything changes each time, customers see your posts without remembering your name.",
        "step": "Choose one logo, two colours and one font, then keep them everywhere for three months.",
    },
}

# Words the checks put inside a sentence.
VALUES = {
    "texte défilant": "scrolling text", "balises font": "font tags", "balises center": "center tags", "cadres frameset": "frames",
    "mise en page en tableaux": "layout made of tables", "couleurs codées dans les tableaux": "colours set inside tables",
    "nombreuses images GIF": "many GIF images", "police fantaisie": "novelty font", "trace d'un générateur de sites IA": "trace of an AI website builder",
    "dégradés violet et bleu": "purple and blue gradients", "titres en dégradé": "gradient titles", "emojis utilisés comme icônes": "emojis used as icons",
    "déclaration d'origine du fichier": "the file's own origin statement", "réglages d'un générateur d'images": "settings of an image generator",
}
