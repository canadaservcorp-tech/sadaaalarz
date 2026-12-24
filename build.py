#!/usr/bin/env python3
"""Build sadaalarz.com — Arabic newspaper static site. Stdlib only.

Usage: python build.py
Reads articles/*.md (YAML front-matter + Markdown), writes the site to docs/.
"""
import re, sys, html, shutil, time, sqlite3
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent
ARTICLES = ROOT / "articles"
OUT = ROOT / "docs"
JOBS_DB = ROOT.parent / "career-agent" / "data" / "jobs.db"
MATRAQA = ROOT / "matraqa.md"

SECTIONS = {
    "politics": {"ar": "سياسة", "fr": "Politique", "en": "Politics"},
    "society": {"ar": "مجتمع", "fr": "Société", "en": "Society"},
    "activities": {"ar": "أنشطة", "fr": "Activités", "en": "Events"},
    "lebanese-canada": {"ar": "لبنانيون في كندا", "fr": "Libanais au Canada", "en": "Lebanese in Canada"},
    "lebanon": {"ar": "لبنان", "fr": "Liban", "en": "Lebanon"},
    "opinion": {"ar": "رأي", "fr": "Opinion", "en": "Opinion"},
}

SITE_NAME = "صدى الأرز"
ISSN = "ISSN 3111-6183"  # ISSN Canada, online edition; required wording: no colon or #

LANGS = {
    "ar": {
        "dir": "rtl", "locale": "ar-LB",
        "home": "الصفحة الرئيسية",
        "tagline": "صوتٌ مستقل للبنانيين في الوطن والمهجر — لا حزبيّ ولا طائفيّ",
        "matraqa": "المطرقة", "jobs": "وظائف", "about": "عن الصحيفة",
        "apply": "قدّم الآن",
        "lead_note": "الخبر الرئيسي في هذا العدد — تابعوا صدى الأرز لتغطية مستقلة لأخبار اللبنانيين في الوطن والمهجر.",
        "no_arts": "لا مقالات في هذا القسم بعد.",
        "no_arts_all": "لا مقالات بعد.",
        "more_in": "المزيد في قسم",
        "author_default": "صدى الأرز",
        "jobs_title": "وظائف في كندا",
        "jobs_note": "فرص عمل محدّثة يوميًا — مخصّصة لأبناء الجالية. للتقديم، اضغط على المسمّى الوظيفي أو «قدّم الآن». المصادر: Guichet-Emplois (Job Bank)، البلديات والمؤسسات العامة في كيبيك.",
        "jobs_cols": ["الوظيفة", "جهة العمل", "المكان", "الراتب", "التاريخ"],
        "jobs_empty": "لا وظائف حاليًا — تحديث يومي.",
        "matraqa_more": "كل ملاحظات المطرقة ←",
        "matraqa_intro": "ملاحظات يومية في سطور عابرة — نقدٌ حرّ لما يُفسِد مجتمعنا: عاداتٌ بالية، عنصرية، تعصّب، وكلّ استغلالٍ للدين والثقافة. بلا مجاملة، وفي سطورٍ قصيرة.",
        "matraqa_empty": "لا ملاحظات بعد.",
        "archive": "الأرشيف", "press": "من الصحافة الكندية",
        "newsletter": "النشرة البريدية", "subscribe": "اشترك",
        "sub_note": "نشرة أسبوعية تصلك كل أحد — أبرز مقالات العدد وملاحظات المطرقة. مجانية، وبلا إعلانات. للإلغاء: ردّ على أي نشرة بكلمة «إلغاء».",
        "sub_thanks": "شكرًا — تمّ تسجيل اشتراكك في نشرة «صدى الأرز» الأسبوعية. ستصلك النشرة كل أحد.",
        "press_note": "مختارات من تغطية الصحافة الكندية لشؤون لبنان والجالية اللبنانية — ننقل العنوان والرابط فقط، والحقوق محفوظة للمصادر الأصلية.",
        "press_src": "المصدر",
        "events": "فعاليات الجالية",
        "ev_note": "مواعيد ونشاطات الجالية اللبنانية في مونتريال ولافال — لإضافة نشاطكم: info@sadaalarz.com",
        "ev_when": "الموعد", "ev_where": "المكان", "ev_none": "لا فعاليات معلنة حاليًا — أرسلوا نشاطكم لنشره مجانًا.",
        "directory": "دليل الجالية",
        "dir_note": "أبرز مؤسسات ومحلات الجالية اللبنانية في مونتريال ولافال — لإضافة مؤسستكم: info@sadaalarz.com",
        "fx_label": "دولار كندي ≈",
        "wx_city": "مونتريال", "clock_cities": ("مونتريال", "بيروت"),
        "rights": "جميع الحقوق محفوظة",
        "other_langs": {"fr": "Version française", "en": "English version"},
    },
    "fr": {
        "dir": "ltr", "locale": "fr-CA",
        "home": "Accueil",
        "tagline": "Une voix indépendante pour les Libanais d'ici et du Liban — sans parti, sans secte",
        "matraqa": "المطرقة", "jobs": "Emplois", "about": "À propos",
        "apply": "Postuler",
        "lead_note": "La une de cette édition — suivez Sadaa Alarz pour une couverture indépendante des Libanais d'ici et du Liban.",
        "no_arts": "Aucun article dans cette section pour le moment.",
        "no_arts_all": "Aucun article pour le moment.",
        "more_in": "Plus dans la section",
        "author_default": "Sadaa Alarz",
        "jobs_title": "Emplois au Canada",
        "jobs_note": "Offres d'emploi mises à jour quotidiennement — pour la communauté. Pour postuler, cliquez sur le titre ou « Postuler ». Sources : Guichet-Emplois (Job Bank), municipalités et organismes publics du Québec.",
        "jobs_cols": ["Poste", "Employeur", "Lieu", "Salaire", "Date"],
        "jobs_empty": "Aucune offre pour le moment — mise à jour quotidienne.",
        "matraqa_more": "Toutes les notes de المطرقة →",
        "matraqa_intro": "Notes quotidiennes en quelques lignes — une critique libre de ce qui abîme notre société : vieilles habitudes, racisme, extrémisme, et toute exploitation de la religion et de la culture. Sans ménagement, en lignes courtes.",
        "matraqa_empty": "Aucune note pour le moment.",
        "archive": "Archives", "press": "Revue de presse",
        "newsletter": "Infolettre", "subscribe": "S'abonner",
        "sub_note": "Infolettre hebdomadaire chaque dimanche — les articles de l'édition et les notes de المطرقة. Gratuite, sans publicité. Pour vous désabonner : répondez « unsubscribe » à n'importe quelle infolettre.",
        "sub_thanks": "Merci — votre abonnement à l'infolettre hebdomadaire de « Sadaa Alarz » est enregistré. Vous la recevrez chaque dimanche.",
        "press_note": "Sélection de la couverture du Liban et de la diaspora libanaise par la presse canadienne — titre et lien seulement, droits réservés aux sources originales.",
        "press_src": "Source",
        "events": "Événements",
        "ev_note": "Activités de la communauté libanaise à Montréal et Laval — pour annoncer votre événement : info@sadaalarz.com",
        "ev_when": "Date", "ev_where": "Lieu", "ev_none": "Aucun événement annoncé — envoyez le vôtre pour le publier gratuitement.",
        "directory": "Répertoire",
        "dir_note": "Institutions et commerces de la communauté libanaise à Montréal et Laval — pour y ajouter votre organisme : info@sadaalarz.com",
        "fx_label": "1 CAD ≈",
        "wx_city": "Montréal", "clock_cities": ("Montréal", "Beyrouth"),
        "rights": "Tous droits réservés",
        "other_langs": {"ar": "النسخة العربية", "en": "English version"},
    },
    "en": {
        "dir": "ltr", "locale": "en-CA",
        "home": "Home",
        "tagline": "An independent voice for Lebanese at home and abroad — non-partisan, non-sectarian",
        "matraqa": "المطرقة", "jobs": "Jobs", "about": "About",
        "apply": "Apply now",
        "lead_note": "This edition's headline — follow Sadaa Alarz for independent coverage of Lebanese at home and abroad.",
        "no_arts": "No articles in this section yet.",
        "no_arts_all": "No articles yet.",
        "more_in": "More in",
        "author_default": "Sadaa Alarz",
        "jobs_title": "Jobs in Canada",
        "jobs_note": "Job postings updated daily — for the community. To apply, click the title or « Apply now ». Sources: Job Bank, Quebec municipalities and public institutions.",
        "jobs_cols": ["Position", "Employer", "Location", "Salary", "Date"],
        "jobs_empty": "No postings right now — updated daily.",
        "matraqa_more": "All المطرقة notes →",
        "matraqa_intro": "Daily notes in passing lines — a free critique of what corrodes our society: stale habits, racism, extremism, and every exploitation of religion and culture. No flattery, in short lines.",
        "matraqa_empty": "No notes yet.",
        "archive": "Archive", "press": "Canadian press review",
        "newsletter": "Newsletter", "subscribe": "Subscribe",
        "sub_note": "A weekly digest every Sunday — the edition's articles and Matraqa notes. Free, no ads. To unsubscribe: reply « unsubscribe » to any digest.",
        "sub_thanks": "Thank you — your subscription to the «Sadaa Alarz» weekly newsletter is registered. It arrives every Sunday.",
        "press_note": "Selected Canadian press coverage of Lebanon and the Lebanese diaspora — headlines and links only; rights remain with the original outlets.",
        "press_src": "Source",
        "events": "Community events",
        "ev_note": "Lebanese community events in Montreal and Laval — to announce yours: info@sadaalarz.com",
        "ev_when": "Date", "ev_where": "Venue", "ev_none": "No events announced — send yours to be listed free.",
        "directory": "Community directory",
        "dir_note": "Lebanese community institutions and businesses in Montreal and Laval — to add yours: info@sadaalarz.com",
        "fx_label": "1 CAD ≈",
        "wx_city": "Montreal", "clock_cities": ("Montreal", "Beirut"),
        "rights": "All rights reserved",
        "other_langs": {"ar": "النسخة العربية", "fr": "Version française"},
    },
}

MONTHS = {
    "ar": ["كانون الثاني", "شباط", "آذار", "نيسان", "أيار", "حزيران",
           "تموز", "آب", "أيلول", "تشرين الأول", "تشرين الثاني", "كانون الأول"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin",
           "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "en": ["January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"],
}

PRESS_TSV = ROOT / "press" / "items.tsv"
EVENTS_TSV = ROOT / "events" / "items.tsv"
DIR_TSV = ROOT / "directory" / "items.tsv"

DIR_CATS = {
    "worship": {"ar": "دور عبادة", "fr": "Lieux de culte", "en": "Places of worship"},
    "org": {"ar": "جمعيات ومؤسسات", "fr": "Associations et organismes", "en": "Associations & organizations"},
    "food": {"ar": "مطاعم وأطعمة", "fr": "Restaurants et épiceries", "en": "Restaurants & grocery"},
    "annual": {"ar": "مواعيد سنوية", "fr": "Rendez-vous annuels", "en": "Annual fixtures"},
}


def _read_tsv(path, min_cols):
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        while len(parts) < min_cols:
            parts.append("")
        rows.append([p.strip() for p in parts[:min_cols]])
    return rows


def events_items():
    """Community events: date-or-recurring<TAB>title<TAB>place<TAB>url<TAB>note."""
    return _read_tsv(EVENTS_TSV, 5)


def dir_items():
    """Community directory: category<TAB>name<TAB>area<TAB>detail<TAB>url."""
    return _read_tsv(DIR_TSV, 5)


def press_items():
    """Curated Canadian-press picks: date<TAB>title<TAB>source<TAB>url<TAB>note."""
    rows = []
    if PRESS_TSV.exists():
        for line in PRESS_TSV.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split("\t")
            if len(p) >= 4:
                rows.append((p[0], p[1], p[2], p[3], p[4] if len(p) > 4 else ""))
    return sorted(rows, reverse=True)

OWNER = {"ar": "هشام زين الدين", "fr": "Hicham Zein Eddine", "en": "Hicham Zein Eddine"}

MASTHEAD = {
    "ar": "هيئة التحرير", "fr": "Comité de rédaction", "en": "Masthead",
}
ETHICS = {
    "ar": "ميثاق الشرف التحريري", "fr": "Charte éthique", "en": "Editorial Code",
}

MASTHEAD_BODY = {
    "ar": f"""<p><strong>الناشر ورئيس التحرير:</strong> {OWNER['ar']}</p>
<p><strong>الصحيفة:</strong> «صدى الأرز» — صحيفة إلكترونية مستقلّة، مونتريال (كيبيك، كندا). <bdi dir="ltr">{ISSN}</bdi></p>
<p><strong>عمود «المطرقة»:</strong> يوميات نقديّة بقلم «صدى الأرز».</p>
<p><strong>المراسلة والمساهمة:</strong> <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>
<p>الآراء المنشورة في زاوية «رأي» تُعبّر عن كتّابها ولا تُلزم الصحيفة بالضرورة.</p>""",
    "fr": f"""<p><strong>Éditeur et rédacteur en chef :</strong> {OWNER['fr']}</p>
<p><strong>Le journal :</strong> « Sadaa Alarz » — journal numérique indépendant, Montréal (Québec, Canada). <bdi dir="ltr">{ISSN}</bdi></p>
<p><strong>Chronique « المطرقة » :</strong> notes quotidiennes de critique par « Sadaa Alarz ».</p>
<p><strong>Correspondance et contributions :</strong> <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>
<p>Les opinions publiées dans la section « Opinion » sont celles de leurs auteurs et n'engagent pas nécessairement le journal.</p>""",
    "en": f"""<p><strong>Publisher and Editor-in-Chief:</strong> {OWNER['en']}</p>
<p><strong>The newspaper:</strong> «Sadaa Alarz» — independent online newspaper, Montreal (Quebec, Canada). <bdi dir="ltr">{ISSN}</bdi></p>
<p><strong>«المطرقة» column:</strong> daily critical notes by «Sadaa Alarz».</p>
<p><strong>Correspondence and contributions:</strong> <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>
<p>Opinions published in the «Opinion» section are those of their authors and do not necessarily commit the newspaper.</p>""",
}

# Visitor counter: GoatCounter (free, no cookies, no personal data). Account: sadaalarz.goatcounter.com
COUNTER_TAG = '<script data-goatcounter="https://sadaalarz.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'

ETHICS_BODY = {
    "ar": """<p>تلتزم «صدى الأرز» بالمبادئ التالية في كلّ ما تنشر:</p>
<ul>
<li><strong>استقلالية كاملة:</strong> لا انتماء حزبيًا ولا طائفيًا. لا نتلقّى توجيهات من أيّ جهة سياسية أو دينية. الإعلانات موسومة، وبعضها لمؤسسات مرتبطة بالناشر، ولا تؤثّر على التحرير.</li>
<li><strong>نقدٌ بلا إهانة:</strong> ننتقد الأفكار والمؤسسات والعادات والسياسات — لا الأشخاص ولا الشعوب. الرأي الحادّ جائز، الإساءة ممنوعة.</li>
<li><strong>الفصل بين الخبر والرأي:</strong> التغطيات الإخبارية تقوم على الوقائع والمصادر؛ الرأي موسومٌ بوصفه رأيًا.</li>
<li><strong>الدقّة والتصحيح:</strong> إن أخطأنا نصحّح علنًا وبسرعة، مع إشارة واضحة إلى التصحيح في نصّ المادة.</li>
<li><strong>حقّ الردّ:</strong> لكلّ شخص أو جهة نُقدُها الحقّ في الردّ، وننشر الردود الموضوعية.</li>
<li><strong>لا خطاب كراهية:</strong> لا ننشر ما يحرّض على العنف أو التمييز ضدّ أيّ جماعة إثنية أو دينية أو ثقافية.</li>
<li><strong>حماية المصادر:</strong> لا نكشف هوية مصادرنا إلّا بموافقتها أو بأمرٍ قضائي.</li>
</ul>
<h2>الخصوصية</h2>
<p>نحصي الزيارات بأداة GoatCounter من دون ملفات تعريف الارتباط (cookies). إذا اشتركت في النشرة نجمع بريدك الإلكتروني عبر خدمة FormSubmit ونستعمله لإرسال النشرة فقط (ترسل عبر Resend). تتصل صفحاتنا بخدمات خارجية (الطقس وسعر الصرف والخطوط) قد تتلقّى عنوان IP الخاص بك.</p>
<p><strong>المسؤول عن حماية المعلومات الشخصية:</strong> الناشر، <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a>. يمكنك طلب الاطّلاع على معلوماتك أو تصحيحها أو حذفها.</p>""",
    "fr": """<p>« Sadaa Alarz » s'engage à respecter les principes suivants dans toutes ses publications :</p>
<ul>
<li><strong>Indépendance totale :</strong> aucune affiliation partisane ou confessionnelle. Nous ne recevons de consignes d'aucune entité politique ou religieuse. Les publicités sont identifiées ; certaines annoncent des entreprises liées à l'éditeur, sans effet sur la rédaction.</li>
<li><strong>Critique sans insulte :</strong> nous critiquons les idées, les institutions, les habitudes et les politiques — jamais les personnes ni les peuples. L'opinion tranchée est permise, l'insulte interdite.</li>
<li><strong>Distinction fait/opinion :</strong> nos couvertures reposent sur les faits et les sources ; l'opinion est toujours identifiée comme telle.</li>
<li><strong>Exactitude et correction :</strong> si nous nous trompons, nous corrigeons publiquement et rapidement, avec une mention claire dans le texte.</li>
<li><strong>Droit de réponse :</strong> toute personne ou entité critiquée a le droit de répondre ; nous publions les réponses de fond.</li>
<li><strong>Aucun discours haineux :</strong> nous ne publions rien qui incite à la violence ou à la discrimination envers un groupe ethnique, religieux ou culturel.</li>
<li><strong>Protection des sources :</strong> nous ne révélons l'identité de nos sources qu'avec leur accord ou sur ordre d'un tribunal.</li>
</ul>
<h2>Confidentialité</h2>
<p>Nous comptons les visites avec GoatCounter, sans témoins (cookies). Si vous vous abonnez à l'infolettre, nous recueillons votre adresse courriel au moyen du service FormSubmit et l'utilisons uniquement pour l'envoi de l'infolettre (acheminée par Resend). Nos pages font appel à des services externes (météo, taux de change, polices) qui peuvent recevoir votre adresse IP.</p>
<p><strong>Responsable de la protection des renseignements personnels :</strong> l'éditeur, <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a>. Vous pouvez demander à consulter, corriger ou supprimer vos renseignements.</p>""",
    "en": """<p>«Sadaa Alarz» commits to the following principles in everything it publishes:</p>
<ul>
<li><strong>Full independence:</strong> no partisan or sectarian affiliation. We take no direction from any political or religious body. Advertisements are labelled; some are for businesses linked to the publisher and have no influence on editorial work.</li>
<li><strong>Criticism without insult:</strong> we criticize ideas, institutions, habits and policies — never persons or peoples. Sharp opinion is allowed; abuse is not.</li>
<li><strong>Facts vs opinion:</strong> our reporting rests on facts and sources; opinion is always labeled as such.</li>
<li><strong>Accuracy and correction:</strong> if we err, we correct publicly and promptly, with a clear note in the text.</li>
<li><strong>Right of reply:</strong> any person or entity we criticize has the right to respond; we publish substantive replies.</li>
<li><strong>No hate speech:</strong> we publish nothing inciting violence or discrimination against any ethnic, religious or cultural group.</li>
<li><strong>Source protection:</strong> we do not reveal our sources' identity except with their consent or by court order.</li>
</ul>
<h2>Privacy</h2>
<p>We count visits with GoatCounter, without cookies. If you subscribe to the newsletter, we collect your email address through FormSubmit and use it only to send the newsletter (delivered through Resend). Our pages call external services (weather, exchange rate, fonts) that may receive your IP address.</p>
<p><strong>Person responsible for personal information:</strong> the publisher, <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a>. You may ask to see, correct or delete your information.</p>""",
}

# Sponsored slots — left/right rails on the homepage.
# To sell a slot later: add an entry here (name, url, tagline per language).
ADS = [
    {
        "key": "bouclier",
        "name": "Bouclier Radon",
        "url": "https://bouclier-radon.com",
        "glyph": "🛡️",
        "tag": {
            "ar": "فحص الرادون المعتمد — احمِ منزلك وعائلتك",
            "fr": "Test de radon certifié — protégez votre maison",
            "en": "Certified radon testing — protect your home",
        },
    },
    {
        "key": "atelier",
        "name": "Atelier Sur Mesure",
        "url": "https://www.ateliersurmesure.ca",
        "glyph": "💻",
        "tag": {
            "ar": "تصميم مواقع إلكترونية للشركات بالعربية والفرنسية والإنجليزية",
            "fr": "Création de sites web pour PME — dès 490 $",
            "en": "Website design for small businesses — from 490 $",
        },
    },
]
AD_LABEL = {"ar": "إعلان · مؤسسة مرتبطة بالناشر", "fr": "Publicité · entreprise liée à l'éditeur", "en": "Advertisement · business linked to the publisher"}
AD_CTA = {"ar": "زوروا الموقع", "fr": "Visiter le site", "en": "Visit site"}

def adbox(ad, lang):
    return f"""<aside class="adbox">
  <p class="adlabel">{AD_LABEL[lang]}</p>
  <p class="adglyph">{ad['glyph']}</p>
  <p class="adname">{html.escape(ad['name'])}</p>
  <p class="adtag">{html.escape(ad['tag'][lang])}</p>
  <a class="adcta" href="{ad['url']}" target="_blank" rel="noopener sponsored">{AD_CTA[lang]}</a>
</aside>"""

ABOUT = {
    "ar": """<p><strong>صدى الأرز</strong> صحيفة إلكترونية مستقلّة تُعنى بأخبار اللبنانيين في الوطن والمهجر، وبخاصة الجالية اللبنانية في كندا.</p>
<p>نلتزم بخطّ تحريري لا حزبيّ ولا طائفيّ: ننقل الخبر بمهنية، ونفتح صفحاتنا للنقد البنّاء والرأي الحرّ بعيدًا عن اصطفافات الأحزاب.</p>
<p>للتواصل والمساهمة: <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>""",
    "fr": """<p><strong>Sadaa Alarz</strong> (صدى الأرز) est un journal numérique indépendant consacré aux nouvelles des Libanais d'ici et du Liban, en particulier de la communauté libanaise au Canada.</p>
<p>Notre ligne éditoriale est non partisane et laïque : nous rapportons les faits avec professionnalisme et ouvrons nos pages à la critique constructive et à la libre opinion, loin des alignements partisans.</p>
<p>Pour nous joindre ou contribuer : <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>""",
    "en": """<p><strong>Sadaa Alarz</strong> (صدى الأرز) is an independent online newspaper covering news of Lebanese at home and abroad, especially the Lebanese community in Canada.</p>
<p>Our editorial line is non-partisan and secular: we report the news professionally and open our pages to constructive criticism and free opinion, away from party alignments.</p>
<p>To reach us or contribute: <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>""",
}

# Lebanese flag — red/white/red with cedar (الأرز) in the middle band
_CEDAR_FLAG = """<path fill="#009543" d="M-13 -12 H13 C12 -9 9 -8 7 -7 C10 -6 12 -5 13 -3 C11 -2 8 -2 6 -1 C8 0 10 1 11 3 C9 4 6 3 4 4 C5 5 6 5 7 7 C5 8 3 7 2 7 L2 10 L5 13 H-5 L-2 10 L-2 7 C-3 7 -5 8 -7 7 C-6 5 -5 5 -4 4 C-6 3 -9 4 -11 3 C-10 1 -8 0 -6 -1 C-8 -2 -11 -2 -13 -3 C-12 -5 -10 -6 -7 -7 C-9 -8 -12 -9 -13 -12 Z"/>"""

# waving Lebanese flag photo (masthead mark)
LOGO_MARK = '<img class="mark flag-photo" src="/assets/flag.jpg" alt="العلم اللبناني">'

# flat flag (favicon — crisp at 16px)
FAVICON = f"""data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 90 60'><rect width='90' height='60' rx='6' fill='%23fff'/><rect width='90' height='15' fill='%23EE161F'/><rect y='45' width='90' height='15' fill='%23EE161F'/><g transform='translate(45,30)'><path fill='%23009543' d='M-13 -12 H13 C12 -9 9 -8 7 -7 C10 -6 12 -5 13 -3 C11 -2 8 -2 6 -1 C8 0 10 1 11 3 C9 4 6 3 4 4 C5 5 6 5 7 7 C5 8 3 7 2 7 L2 10 L5 13 H-5 L-2 10 L-2 7 C-3 7 -5 8 -7 7 C-6 5 -5 5 -4 4 C-6 3 -9 4 -11 3 C-10 1 -8 0 -6 -1 C-8 -2 -11 -2 -13 -3 C-12 -5 -10 -6 -7 -7 C-9 -8 -12 -9 -13 -12 Z'/></g></svg>"""

LIVE_JS = """<script>
(function () {
  var LOCALE = "__LOCALE__", CITY = "__CITY__", C1 = "__C1__", C2 = "__C2__";
  function tick() {
    var o = { hour: "2-digit", minute: "2-digit" };
    var mtl = new Intl.DateTimeFormat(LOCALE, Object.assign({ timeZone: "America/Toronto" }, o)).format(new Date());
    var bey = new Intl.DateTimeFormat(LOCALE, Object.assign({ timeZone: "Asia/Beirut" }, o)).format(new Date());
    document.getElementById("clocks").textContent = C1 + " " + mtl + "  |  " + C2 + " " + bey;
    document.getElementById("ar-date").textContent = new Intl.DateTimeFormat(LOCALE, { weekday: "long", year: "numeric", month: "long", day: "numeric" }).format(new Date());
  }
  tick(); setInterval(tick, 30000);
  var W = {0:"☀️",1:"🌤️",2:"⛅",3:"☁️",45:"🌫️",48:"🌫️",51:"🌦️",53:"🌦️",55:"🌦️",61:"🌧️",63:"🌧️",65:"🌧️",71:"🌨️",73:"🌨️",75:"❄️",77:"❄️",80:"🌦️",81:"🌧️",82:"🌧️",85:"🌨️",86:"🌨️",95:"⛈️",96:"⛈️",99:"⛈️"};
  fetch("https://api.open-meteo.com/v1/forecast?latitude=45.5019&longitude=-73.5674&current=temperature_2m,weather_code&timezone=America%2FToronto")
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var c = d.current;
      document.getElementById("wx").textContent = CITY + " " + (W[c.weather_code] || "🌡️") + " " + Math.round(c.temperature_2m) + "°";
    })
    .catch(function () { document.getElementById("wx").textContent = ""; });
  fetch("https://open.er-api.com/v6/latest/CAD")
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var v = d && d.rates && d.rates.LBP;
      if (v) document.getElementById("fx").textContent = FX + " " + Math.round(v).toLocaleString(LOCALE) + " LBP";
      else document.getElementById("fx").textContent = "";
    })
    .catch(function () { document.getElementById("fx").textContent = ""; });
})();
</script>"""

def live_js(lang):
    import json
    L = LANGS[lang]
    js = (LIVE_JS.replace("__LOCALE__", L["locale"])
                  .replace("__CITY__", L["wx_city"])
                  .replace("__C1__", L["clock_cities"][0])
                  .replace("__C2__", L["clock_cities"][1]))
    inject = "var FX = " + _js_str(L["fx_label"]) + ";\n  "
    return js.replace("(function () {\n", "(function () {\n  " + inject, 1)

def _js_str(s):
    import json as _j
    return _j.dumps(s, ensure_ascii=False)

# ---------- tiny front-matter + markdown ----------

def parse_frontmatter(text):
    meta, body = {}, text
    if text.startswith("---"):
        end = text.index("\n---", 3)
        for line in text[3:end].strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
        body = text[end + 4:].lstrip("\n")
    return meta, body

def md_inline(s):
    s = html.escape(s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1" loading="lazy">', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s

def md_to_html(md):
    out, para, inlist = [], [], False
    def flush_para():
        if para:
            out.append("<p>" + md_inline(" ".join(para)) + "</p>")
            para.clear()
    def close_list():
        nonlocal inlist
        if inlist:
            out.append("</ul>")
            inlist = False
    for line in md.splitlines():
        s = line.strip()
        if not s:
            flush_para(); close_list(); continue
        if s.startswith("### "):
            flush_para(); close_list(); out.append(f"<h3>{md_inline(s[4:])}</h3>")
        elif s.startswith("## "):
            flush_para(); close_list(); out.append(f"<h2>{md_inline(s[3:])}</h2>")
        elif s.startswith("# "):
            flush_para(); close_list(); out.append(f"<h2>{md_inline(s[2:])}</h2>")
        elif s.startswith("> "):
            flush_para(); close_list(); out.append(f"<blockquote>{md_inline(s[2:])}</blockquote>")
        elif s.startswith(("- ", "* ")):
            flush_para()
            if not inlist:
                out.append("<ul>"); inlist = True
            out.append(f"<li>{md_inline(s[2:])}</li>")
        elif s == "---":
            flush_para(); close_list(); out.append("<hr>")
        else:
            para.append(s)
    flush_para(); close_list()
    return "\n".join(out)

# ---------- pages ----------

def lang_root(lang):
    return "/" if lang == "ar" else f"/{lang}/"

BASE_URL = "https://sadaalarz.com"

def page(title, content, section=None, lang="ar", switch=None, desc=None,
         canonical=None, og_type="website", jsonld=None):
    """switch: dict lang->url for the language switcher (default: homepages)."""
    L = LANGS[lang]
    root = lang_root(lang)
    nav = "".join(
        f'<a href="{root}{slug}/"' + (' class="active"' if slug == section else '') + f'>{names[lang]}</a>'
        for slug, names in SECTIONS.items()
    )
    if switch is None:
        switch = {lg: lang_root(lg) for lg in LANGS}
    langlinks = "".join(
        f'<a class="lang{" on" if lg == lang else ""}" href="{u}">{lg.upper()}</a>'
        for lg, u in switch.items()
    )
    desc = desc or L["tagline"]
    canonical = canonical or (BASE_URL + root)
    altlang = "".join(
        f'<link rel="alternate" hreflang="{lg}" href="{BASE_URL}{u}">'
        for lg, u in switch.items()
    ) + f'<link rel="alternate" hreflang="x-default" href="{BASE_URL}/">'
    og_locale = {"ar": "ar_LB", "fr": "fr_CA", "en": "en_CA"}[lang]
    jsonld_tag = ""
    if jsonld:
        import json
        jsonld_tag = '\n<script type="application/ld+json">' + json.dumps(
            jsonld, ensure_ascii=False) + "</script>"
    return f"""<!DOCTYPE html>
<html dir="{L['dir']}" lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | {SITE_NAME}</title>
<meta name="description" content="{html.escape(desc)[:160]}">
<meta name="keywords" content="صدى الأرز, Sadaa Alarz, Lebanese newspaper, journal libanais, جريدة لبنانية, Lebanese community Canada, Libanais au Canada, diaspora libanaise, Montreal, مونتريال">
<meta name="geo.region" content="CA-QC">
<meta name="geo.placename" content="Montreal">
<link rel="canonical" href="{canonical}">
{altlang}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE_NAME} — Sadaa Alarz">
<meta property="og:title" content="{html.escape(title)} | {SITE_NAME}">
<meta property="og:description" content="{html.escape(desc)[:200]}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{og_locale}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{html.escape(title)} | {SITE_NAME}">
<meta name="twitter:description" content="{html.escape(desc)[:200]}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cairo:wght@400;600;700;900&family=Noto+Naskh+Arabic:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME} RSS" href="{root}feed.xml">
<link rel="icon" href="{FAVICON}">{jsonld_tag}
{COUNTER_TAG}
</head>
<body>
<div class="topbar"><div class="inner">
  <span>sadaalarz.com</span>
  <span class="langswitch">{langlinks}</span>
  <span id="ar-date">{date.today().strftime("%Y-%m-%d")}</span>
</div></div>
<header class="masthead"><div class="inner">
  <h1 class="brand"><a class="logo" href="{root}"><span class="wordmark">{SITE_NAME}<small class="latin">SADAA ALARZ</small></span>{LOGO_MARK}</a></h1>
  <p class="tagline">{L['tagline']}</p>
  <p class="issn" dir="ltr">{ISSN}</p>
</div></header>
<nav class="sections"><div class="inner">{nav}<a href="/matraqa/"{' class="active"' if section == "matraqa" else ""}>{L['matraqa']}</a><a href="{root}jobs/"{' class="active"' if section == "jobs" else ""}>{L['jobs']}</a><a href="{root}events/"{' class="active"' if section == "events" else ""}>{L['events']}</a><a href="{root}about/"{' class="active"' if section == "about" else ""}>{L['about']}</a></div></nav>
<div class="livebar"><div class="inner">
  <span id="wx">…</span>
  <span id="clocks">…</span>
  <span id="fx">…</span>
</div></div>
{live_js(lang)}
<main>
{content}
</main>
<footer>
  <p class="logo-sm">{SITE_NAME}</p>
  <p>{L['tagline']}</p>
  <p class="footlinks"><a href="{root}subscribe/">{L['newsletter']}</a> · <a href="{root}archive/">{L['archive']}</a> · <a href="{root}press/">{L['press']}</a> · <a href="{root}events/">{L['events']}</a> · <a href="{root}directory/">{L['directory']}</a> · <a href="{root}masthead/">{MASTHEAD[lang]}</a> · <a href="{root}ethics/">{ETHICS[lang]}</a> · <a href="{root}about/">{L['about']}</a> · <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>
  <p class="fine">© {date.today().year} sadaalarz.com — {L['rights']} · <bdi dir="ltr">{ISSN}</bdi></p>
</footer>
</body>
</html>"""

def card(a, lead=False, lang="ar"):
    L = LANGS[lang]
    root = lang_root(lang)
    sec = SECTIONS.get(a["section"], {}).get(lang, a["section"])
    author = a.get("author", L["author_default"])
    if lead:
        return f"""<article class="card lead">
  <div class="lead-body">
    <a class="sec-tag" href="{root}{a['section']}/">{sec}</a>
    <h3><a href="{root}a/{a['slug']}.html">{html.escape(a['title'])}</a></h3>
    <p class="summary">{html.escape(a.get('summary', ''))}</p>
    <p class="meta">{author} · {a.get('date', '')}</p>
  </div>
  <div class="lead-side">{L['lead_note']}</div>
</article>"""
    return f"""<article class="card">
  <a class="sec-tag" href="{root}{a['section']}/">{sec}</a>
  <h3><a href="{root}a/{a['slug']}.html">{html.escape(a['title'])}</a></h3>
  <p class="summary">{html.escape(a.get('summary', ''))}</p>
  <p class="meta">{author} · {a.get('date', '')}</p>
</article>"""

def matraqa_html(lines):
    """Each non-empty line is its own published note — المطرقة is one-liners."""
    return "\n".join(f"<p>{md_inline(l.strip())}</p>" for l in lines if l.strip())

def parse_matraqa():
    """matraqa.md -> list of (date_str, html) entries, newest first."""
    if not MATRAQA.exists():
        return []
    text = MATRAQA.read_text(encoding="utf-8")
    entries = []
    cur_date, cur_lines = None, []
    for line in text.splitlines():
        m = re.match(r"^##\s+(\d{4}-\d{2}-\d{2})\s*$", line.strip())
        if m:
            if cur_date:
                entries.append((cur_date, matraqa_html(cur_lines)))
            cur_date, cur_lines = m.group(1), []
        elif cur_date is not None:
            cur_lines.append(line)
        # comment lines (# ...) before the first ## are ignored
    if cur_date:
        entries.append((cur_date, matraqa_html(cur_lines)))
    return entries

def main():
    # articles/<slug>.md = ar ; <slug>.fr.md / <slug>.en.md = translations
    versions = {}  # slug -> {lang: meta}
    for f in sorted(ARTICLES.glob("*.md")):
        stem, lang = f.stem, "ar"
        for suf in (".fr", ".en"):
            if stem.endswith(suf):
                stem, lang = stem[: -len(suf)], suf[1:]
        meta, body = parse_frontmatter(f.read_text(encoding="utf-8"))
        meta["slug"], meta["lang"] = stem, lang
        meta["body"] = md_to_html(body)
        versions.setdefault(stem, {})[lang] = meta

    saved_jobs = {}
    if not JOBS_DB.exists():
        for lg in LANGS:
            jp = (OUT if lg == "ar" else OUT / lg) / "jobs" / "index.html"
            if jp.exists():
                saved_jobs[lg] = jp.read_text(encoding="utf-8")

    for attempt in range(4):  # OneDrive peut verrouiller docs/ quelques secondes
        try:
            if OUT.exists():
                shutil.rmtree(OUT)
            break
        except PermissionError:
            if attempt == 3:
                for f in OUT.rglob("*"):
                    if f.is_file():
                        f.unlink()
            else:
                time.sleep(2)
    OUT.mkdir(exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    (OUT / "a").mkdir(exist_ok=True)
    (OUT / "CNAME").write_text("sadaalarz.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    matraqa = parse_matraqa()

    # ---- المطرقة (Arabic only — the column stays in Arabic) ----
    d = OUT / "matraqa"
    d.mkdir(exist_ok=True)
    L = LANGS["ar"]
    mbody = f"""<article class="article matraqa-page">
<h1>{L['matraqa']}</h1>
<p class="matraqa-intro">{L['matraqa_intro']}</p>
<p class="matraqa-byline">بقلم: {SITE_NAME}</p>
"""
    if matraqa:
        for mdate, mhtml in matraqa:
            mbody += f'<div class="matraqa-entry"><h3 class="matraqa-entry-date">{mdate}</h3>{mhtml}</div>\n'
    else:
        mbody += f"<p>{L['matraqa_empty']}</p>"
    mbody += "</article>"
    (d / "index.html").write_text(
        page(L["matraqa"], mbody, section="matraqa", lang="ar"), encoding="utf-8")

    # ---- per-language trees: ar at root, fr + en under /fr/ /en/ ----
    for lang in ("ar", "fr", "en"):
        L = LANGS[lang]
        root = lang_root(lang)
        base = OUT if lang == "ar" else OUT / lang
        base.mkdir(exist_ok=True)
        (base / "a").mkdir(exist_ok=True)
        arts = sorted(
            (v[lang] for v in versions.values() if lang in v),
            key=lambda a: a.get("date", ""), reverse=True)

        # homepage: matraqa box (ar only) + lead + grid
        idx = ""
        if lang == "ar" and matraqa:
            mdate, mhtml = matraqa[0]
            idx += f"""<aside class="matraqa-box">
  <div class="matraqa-head"><span class="matraqa-title">{L['matraqa']} <small>بقلم: {SITE_NAME}</small></span><span class="matraqa-date">{mdate}</span></div>
  <div class="matraqa-body">{mhtml}</div>
  <p class="matraqa-more"><a href="/matraqa/">{L['matraqa_more']}</a></p>
</aside>"""
        if arts:
            idx += card(arts[0], lead=True, lang=lang) + '<div class="grid">' + "".join(
                card(a, lang=lang) for a in arts[1:]) + "</div>"
        else:
            idx += f"<p>{L['no_arts_all']}</p>"
        idx = f"""<div class="with-ads">
  <aside class="adrail">{adbox(ADS[0], lang)}</aside>
  <div class="maincol">{idx}</div>
  <aside class="adrail">{adbox(ADS[1], lang)}</aside>
</div>"""
        newspaper_ld = {
            "@context": "https://schema.org", "@type": "Newspaper",
            "name": SITE_NAME, "alternateName": "Sadaa Alarz",
            "url": BASE_URL, "inLanguage": ["ar", "fr", "en"],
            "description": L["tagline"],
            "publisher": {"@type": "Organization", "name": "Journal Sadaa Alarz",
                          "email": "info@sadaalarz.com"},
            "founder": {"@type": "Person", "name": "Hicham Zein Eddine"},
            "publishingPrinciples": BASE_URL + root + "ethics/",
        }
        (base / "index.html").write_text(
            page(L["home"], idx, lang=lang, jsonld=newspaper_ld), encoding="utf-8")

        # section pages
        for slug, names in SECTIONS.items():
            d = base / slug
            d.mkdir(exist_ok=True)
            sel = [a for a in arts if a.get("section") == slug]
            body = f'<h2 class="section-title">{names[lang]}</h2>' + (
                '<div class="grid">' + "".join(card(a, lang=lang) for a in sel) + "</div>"
                if sel else f"<p>{L['no_arts']}</p>")
            switch = {lg: lang_root(lg) + slug + "/" for lg in LANGS}
            (d / "index.html").write_text(
                page(names[lang], body, section=slug, lang=lang, switch=switch),
                encoding="utf-8")

        # article pages — cross-link translations that exist
        for a in arts:
            sec = SECTIONS.get(a["section"], {}).get(lang, a["section"])
            switch = {}
            for lg in LANGS:
                if lg == lang:
                    switch[lg] = lang_root(lg) + f"a/{a['slug']}.html"
                elif lg in versions[a["slug"]]:
                    switch[lg] = lang_root(lg) + f"a/{a['slug']}.html"
                else:
                    switch[lg] = lang_root(lg)
            other = " · ".join(
                f'<a href="{lang_root(lg)}a/{a["slug"]}.html">{name}</a>'
                for lg, name in L["other_langs"].items() if lg in versions[a["slug"]])
            other_html = f'  <p class="lang-note">{other}</p>\n' if other else ""
            body = f"""<article class="article">
  <a class="sec-tag" href="{root}{a['section']}/">{sec}</a>
  <h1>{html.escape(a['title'])}</h1>
  <p class="meta">{a.get('author', L['author_default'])} · {a.get('date', '')}</p>
{other_html}  <hr>
{a['body']}
  <p class="back"><a href="{root}{a['section']}/">→ {L['more_in']} {sec}</a></p>
</article>"""
            canon = BASE_URL + root + f"a/{a['slug']}.html"
            art_ld = {
                "@context": "https://schema.org", "@type": "NewsArticle",
                "headline": a["title"],
                "description": a.get("summary", ""),
                "datePublished": a.get("date", ""),
                "inLanguage": lang, "articleSection": sec,
                "author": {"@type": "Organization", "name": a.get("author", L["author_default"])},
                "publisher": {"@type": "Organization", "name": "Journal Sadaa Alarz"},
                "mainEntityOfPage": canon,
            }
            (base / "a" / f"{a['slug']}.html").write_text(
                page(a["title"], body, lang=lang, switch=switch,
                     desc=a.get("summary", ""), canonical=canon,
                     og_type="article", jsonld=art_ld), encoding="utf-8")

        # jobs page (preserve existing generated page if JOBS_DB is unavailable, e.g. in CI)
        d = base / "jobs"
        d.mkdir(exist_ok=True)
        if not JOBS_DB.exists() and lang in saved_jobs:
            (d / "index.html").write_text(saved_jobs[lang], encoding="utf-8")
        else:
            jobs = []
            if JOBS_DB.exists():
                db = sqlite3.connect(str(JOBS_DB))
                for r in db.execute(
                    "SELECT title, employer, location, url, salary_text, posted "
                    "FROM jobs WHERE url != '' ORDER BY first_seen DESC LIMIT 60"
                ):
                    jobs.append(r)
                db.close()
            rows, seen = [], set()
            for title, employer, location, url, salary, posted in jobs:
                k = (title or "").strip().lower() + "|" + (employer or "").strip().lower()
                if k in seen:
                    continue
                seen.add(k)
                salary = re.sub(r"\s+", " ", salary or "").replace("Salary", "").strip(" :\t")
                rows.append(f"""<tr>
  <td><a href="{html.escape(url)}" target="_blank" rel="noopener"><strong>{html.escape(title or '')}</strong></a></td>
  <td>{html.escape(employer or '')}</td>
  <td>{html.escape(location or '')}</td>
  <td>{html.escape(salary)}</td>
  <td>{html.escape(posted or '')}</td>
  <td><a class="apply" href="{html.escape(url)}" target="_blank" rel="noopener">{L['apply']}</a></td>
</tr>""")
            c = L["jobs_cols"]
            jbody = f"""<article class="article jobs-page">
<h1>{L['jobs_title']}</h1>
<p class="jobs-note">{L['jobs_note']}</p>
""" + (f"<table class='jobs'><tr><th>{c[0]}</th><th>{c[1]}</th><th>{c[2]}</th><th>{c[3]}</th><th>{c[4]}</th><th></th></tr>" + "".join(rows) + "</table>" if rows else f"<p>{L['jobs_empty']}</p>") + "</article>"
            (d / "index.html").write_text(
                page(L["jobs_title"], jbody, section="jobs", lang=lang), encoding="utf-8")

        # about page
        d = base / "about"
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(
            page(L["about"], f'<article class="article"><h1>{L["about"]}</h1>\n{ABOUT[lang]}</article>',
                 section="about", lang=lang), encoding="utf-8")

        # masthead + ethics (grant applications need a named masthead)
        for name, bodydict in (("masthead", MASTHEAD_BODY), ("ethics", ETHICS_BODY)):
            d = base / name
            d.mkdir(exist_ok=True)
            title = MASTHEAD[lang] if name == "masthead" else ETHICS[lang]
            (d / "index.html").write_text(
                page(title, f'<article class="article"><h1>{title}</h1>\n{bodydict[lang]}</article>',
                     lang=lang), encoding="utf-8")

        # archive — every article ever published, grouped by month
        # (publication history: keeps the record visible + proves track record)
        d = base / "archive"
        d.mkdir(exist_ok=True)
        bymonth = {}
        for a in arts:
            bymonth.setdefault(a.get("date", "")[:7], []).append(a)
        abody = f'<article class="article"><h1>{L["archive"]}</h1>\n'
        for ym in sorted(bymonth, reverse=True):
            if not ym:
                continue
            y, m = ym.split("-")
            abody += f'<h3 class="arch-month">{MONTHS[lang][int(m) - 1]} {y}</h3><ul class="arch-list">'
            for a in bymonth[ym]:
                sec = SECTIONS.get(a["section"], {}).get(lang, a["section"])
                abody += (f'<li><span class="arch-date">{a.get("date", "")}</span> '
                          f'<a href="{root}a/{a["slug"]}.html">{html.escape(a["title"])}</a> '
                          f'<span class="arch-sec">{sec}</span></li>\n')
            abody += "</ul>"
        abody += "</article>"
        (d / "index.html").write_text(
            page(L["archive"], abody, lang=lang), encoding="utf-8")

        # press review — curated Canadian-press links (press_scan.py feeds the
        # inbox; editors copy picks into press/items.tsv)
        d = base / "press"
        d.mkdir(exist_ok=True)
        picks = press_items()
        pbody = (f'<article class="article"><h1>{L["press"]}</h1>\n'
                 f'<p class="jobs-note">{L["press_note"]}</p>\n')
        if picks:
            pbody += '<ul class="press-list">\n'
            for pdate, ptitle, psrc, purl, pnote in picks:
                note = f' <em>— {html.escape(pnote)}</em>' if pnote else ""
                pbody += (f'<li><span class="arch-date">{pdate}</span> '
                          f'<a href="{html.escape(purl)}" target="_blank" rel="noopener">'
                          f'{html.escape(ptitle)}</a> '
                          f'<span class="arch-sec">{L["press_src"]}: {html.escape(psrc)}</span>{note}</li>\n')
            pbody += "</ul>"
        else:
            pbody += f"<p>{L['no_arts_all']}</p>"
        pbody += "</article>"
        (d / "index.html").write_text(
            page(L["press"], pbody, lang=lang), encoding="utf-8")

        # community events — events/items.tsv: date<TAB>title<TAB>place<TAB>url<TAB>note
        d = base / "events"
        d.mkdir(exist_ok=True)
        evs = events_items()
        ebody = (f'<article class="article"><h1>{L["events"]}</h1>\n'
                 f'<p class="jobs-note">{L["ev_note"]}</p>\n')
        if evs:
            ebody += '<ul class="press-list">\n'
            for edate, etitle, eplace, eurl, enote in evs:
                ttl = (f'<a href="{html.escape(eurl)}" target="_blank" rel="noopener">'
                       f'{html.escape(etitle)}</a>' if eurl else html.escape(etitle))
                en = f' <em>— {html.escape(enote)}</em>' if enote else ""
                ebody += (f'<li><span class="arch-date">{html.escape(edate)}</span> {ttl}'
                          f' <span class="arch-sec">{L["ev_where"]}: {html.escape(eplace)}</span>{en}</li>\n')
            ebody += "</ul>"
        else:
            ebody += f"<p>{L['ev_none']}</p>"
        ebody += "</article>"
        (d / "index.html").write_text(
            page(L["events"], ebody, section="events", lang=lang), encoding="utf-8")

        # community directory — directory/items.tsv:
        # category<TAB>name<TAB>area<TAB>detail<TAB>url
        d = base / "directory"
        d.mkdir(exist_ok=True)
        ents = dir_items()
        db2 = (f'<article class="article"><h1>{L["directory"]}</h1>\n'
               f'<p class="jobs-note">{L["dir_note"]}</p>\n')
        if ents:
            groups = {}
            for cat, name, area, detail, url in ents:
                groups.setdefault(cat, []).append((name, area, detail, url))
            for cat in DIR_CATS:
                if cat not in groups:
                    continue
                db2 += f'<h2 class="dir-cat">{DIR_CATS[cat][lang]}</h2>\n<ul class="press-list">\n'
                for name, area, detail, url in groups[cat]:
                    nm = (f'<a href="{html.escape(url)}" target="_blank" rel="noopener">'
                          f'{html.escape(name)}</a>' if url else f'<strong>{html.escape(name)}</strong>')
                    det = f' <em>— {html.escape(detail)}</em>' if detail else ""
                    db2 += f'<li>{nm} <span class="arch-sec">{html.escape(area)}</span>{det}</li>\n'
                db2 += "</ul>"
        else:
            db2 += f"<p>{L['no_arts_all']}</p>"
        db2 += "</article>"
        (d / "index.html").write_text(
            page(L["directory"], db2, lang=lang), encoding="utf-8")

        # newsletter signup — posts to formsubmit -> info@sadaalarz.com,
        # subscribers.py harvests it into subscribers.txt, digest.py mails Sundays
        d = base / "subscribe"
        d.mkdir(exist_ok=True)
        sbody = f"""<article class="article">
<h1>{L['newsletter']}</h1>
<p class="jobs-note">{L['sub_note']}</p>
<form class="subform" action="https://formsubmit.co/info@sadaalarz.com" method="POST">
  <input type="hidden" name="_subject" value="اشتراك نشرة صدى الأرز">
  <input type="hidden" name="_captcha" value="false">
  <input type="hidden" name="_template" value="box">
  <input type="hidden" name="_next" value="{BASE_URL}{root}thanks/">
  <input type="text" name="_honey" style="display:none">
  <input type="email" name="Email" required placeholder="name@example.com">
  <button type="submit">{L['subscribe']}</button>
</form>
</article>"""
        (d / "index.html").write_text(
            page(L["newsletter"], sbody, lang=lang), encoding="utf-8")
        d = base / "thanks"
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(
            page(L["newsletter"], f'<article class="article"><h1>{L["newsletter"]}</h1><p class="jobs-note">{L["sub_thanks"]}</p><p class="back"><a href="{root}">→ {L["home"]}</a></p></article>',
                 lang=lang), encoding="utf-8")

    total = sum(len(v) for v in versions.values())

    # ---- sitemap.xml + robots.txt (SEO) ----
    today = date.today().isoformat()
    urls = []
    for slug, names in SECTIONS.items():
        urls += [(lang_root(lg) + slug + "/", None) for lg in LANGS]
    for slug, vers in versions.items():
        for lg in vers:
            urls.append((lang_root(lg) + "a/" + slug + ".html", vers[lg].get("date")))
    for lg in LANGS:
        for p in ("", "jobs/", "about/", "masthead/", "ethics/", "archive/", "press/",
                  "subscribe/", "events/", "directory/"):
            urls.append((lang_root(lg) + p, None))
    urls.append(("/matraqa/", None))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u, d in urls:
        sm.append("  <url>")
        sm.append(f"    <loc>{BASE_URL}{u}</loc>")
        if d:
            sm.append(f"    <lastmod>{d}</lastmod>")
        else:
            sm.append(f"    <lastmod>{today}</lastmod>")
        sm.append("  </url>")
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: " + BASE_URL + "/sitemap.xml\n"
        "Sitemap: " + BASE_URL + "/news-sitemap.xml\n",
        encoding="utf-8")

    # ---- RSS feeds (one per language) + Google News sitemap ----
    from email.utils import format_datetime
    from datetime import datetime, timezone, timedelta
    for lang in LANGS:
        base = OUT if lang == "ar" else OUT / lang
        arts = sorted(
            (v[lang] for v in versions.values() if lang in v),
            key=lambda a: a.get("date", ""), reverse=True)
        items = []
        for a in arts[:60]:
            u = BASE_URL + lang_root(lang) + "a/" + a["slug"] + ".html"
            try:
                dt = datetime.strptime(a.get("date", ""), "%Y-%m-%d").replace(
                    tzinfo=timezone.utc)
                pub = format_datetime(dt)
            except Exception:
                pub = format_datetime(datetime.now(timezone.utc))
            items.append(
                "  <item><title>" + html.escape(a["title"]) + "</title>"
                "<link>" + u + "</link>"
                '<guid isPermaLink="true">' + u + "</guid>"
                "<pubDate>" + pub + "</pubDate>"
                "<description>" + html.escape(a.get("summary", "")) + "</description>"
                "</item>")
        feed = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<rss version="2.0"><channel>'
                "<title>" + SITE_NAME + " — Sadaa Alarz</title>"
                "<link>" + BASE_URL + lang_root(lang) + "</link>"
                "<description>" + html.escape(LANGS[lang]["tagline"]) + "</description>"
                "<language>" + lang + "</language>"
                "<lastBuildDate>" + format_datetime(datetime.now(timezone.utc)) + "</lastBuildDate>"
                + "\n".join(items) + "</channel></rss>")
        (base / "feed.xml").write_text(feed, encoding="utf-8")

    # Google News sitemap — only articles from the last 48h
    cutoff = date.today() - timedelta(days=2)
    ns = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
    for slug, vers in versions.items():
        for lg, meta in vers.items():
            try:
                pub_d = datetime.strptime(meta.get("date", ""), "%Y-%m-%d").date()
            except Exception:
                continue
            if pub_d < cutoff:
                continue
            ns.append("  <url>")
            ns.append(f"    <loc>{BASE_URL}{lang_root(lg)}a/{slug}.html</loc>")
            ns.append("    <news:news>")
            ns.append('      <news:publication><news:name>Sadaa Alarz</news:name>'
                      f"<news:language>{lg}</news:language></news:publication>")
            ns.append(f"      <news:publication_date>{pub_d.isoformat()}</news:publication_date>")
            ns.append(f"      <news:title>{html.escape(meta['title'])}</news:title>")
            ns.append("    </news:news>")
            ns.append("  </url>")
    ns.append("</urlset>")
    (OUT / "news-sitemap.xml").write_text("\n".join(ns), encoding="utf-8")

    shutil.copy(ROOT / "style.css", OUT / "assets" / "style.css")
    if (ROOT / "flag.jpg").exists():
        shutil.copy(ROOT / "flag.jpg", OUT / "assets" / "flag.jpg")
    print(f"Built {len(versions)} articles ({total} versions) -> docs/")

if __name__ == "__main__":
    sys.exit(main())
