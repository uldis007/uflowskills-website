"""Build the static site: python _src/build.py. To publish an Amazon edition, append
{"lang":"en","format":"paperback","url":"https://www.amazon.com/dp/<ASIN>"}
to editions.json (Tapo), parents-editions.json (Unspinning Parenthood) or
bruno-editions.json (Close at Any Distance by Bruno Doran) using the verified product URL. QR generation requires reportlab.
"""
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from learning import learning_route, labels as learning_labels, catalog as learning_catalog, series as learning_series, game_link, CASE_PATH

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
ORIGIN = "https://www.uflowskills.com"
LANGS = {"en":"English", "es":"Español", "lv":"Latviešu", "de":"Deutsch", "fr":"Français"}
COPY = json.loads((SRC / "copy.json").read_text(encoding="utf-8"))
EXCERPTS = json.loads((SRC / "excerpts.json").read_text(encoding="utf-8"))
FORM_KEY = (SRC / "contact-key.txt").read_text().strip()
READ_TEXT = dict(en="Read the text", es="Leer el texto", lv="Lasīt tekstu", de="Text lesen", fr="Lire le texte")
ENLARGE = dict(en="Enlarge page", es="Ampliar página", lv="Palielināt lappusi", de="Seite vergrößern", fr="Agrandir la page")
EDITION_HOSTS = {"www.amazon."+suffix for suffix in ("com","co.uk","de","fr","es","it","nl","pl","se","com.be","ca","com.au","co.jp","in","com.br","com.mx","ie")}
ICON = '<span class="arrow" aria-hidden="true">↗</span>'

def route(lang, book=False):
    if book in ("learning", "thinking-lab"):
        return learning_route(lang, book)
    return "/" + ("" if lang == "en" else lang + "/") + ("parents/" if book == "parents" else "bruno-doran/" if book == "bruno" else "tapo/" if book else "")

def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip()+"\n", encoding="utf-8")

def editions_with_qr(entries, prefix="amazon"):
    seen = set()
    for entry in entries:
        lang, fmt, url = (entry[key] for key in ("lang", "format", "url"))
        parts = urlsplit(url)
        if (lang not in LANGS or fmt not in ("paperback","hardcover","kindle") or parts.scheme != "https"
                or parts.netloc not in EDITION_HOSTS or parts.query or parts.fragment
                or not re.fullmatch(r"/dp/[A-Z0-9]{10}/?", parts.path)):
            raise ValueError(f"Expected a canonical Amazon product URL and supported edition: {entry}")
        if (lang,fmt) in seen:
            raise ValueError(f"Duplicate edition: {lang} {fmt}")
        seen.add((lang,fmt))
        from reportlab.graphics.barcode import qrencoder
        qr = qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
        qr.addData(url)
        qr.make()
        size = qr.getModuleCount()+8
        pixels = " ".join(f"M{x+4} {y+4}h1v1h-1z" for y,row in enumerate(qr.modules) for x,dark in enumerate(row) if dark)
        entry["qr"] = f"/art/{prefix}-{lang}-{fmt}.svg"
        write(ROOT / entry["qr"].lstrip("/"), f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges"><rect width="{size}" height="{size}" fill="white"/><path d="{pixels}"/></svg>')
    return entries

def brand(home):
    return f'<a class="brand" href="{home}" aria-label="UFlow Skills"><img src="/favicon.svg" alt="" width="39" height="39"><span>UFlow <b>Skills</b></span></a>'

def header(l, t, book):
    home = route(l)
    # Home pages have unchanged contact form markup; shared site.js adds the localized nav link there.
    learning_nav = (f'<a href="{learning_route(l)}" data-learning-nav {"aria-current=page" if book in ("learning","thinking-lab") else ""}>{escape(learning_labels(l)["nav"])}</a>' if book else "")
    choices = "".join(f'<a href="{route(code,book)}" lang="{code}" hreflang="{code}" data-language="{code}"'+(' aria-current="true"' if code==l else '')+f'>{name}</a>' for code,name in LANGS.items())
    return f'''<a class="skip" href="#main">{t['skip']}</a><header><div class="wrap mast">{brand(home)}
<nav aria-label="{t['home']}"><a href="{home}#topics">{t['navBooks']}</a><a href="{route(l,True)}" {'aria-current="page"' if book is True else ''}>Tapo</a>{learning_nav}<a href="{route(l,"bruno")}" {'aria-current="page"' if book == "bruno" else ''}>Bruno Doran</a><a href="{home}#about">{t['navAbout']}</a><a href="{home}#contact">{t['navContact']}</a></nav>
<details class="languages"><summary aria-label="{t['language']} · {LANGS[l]}"><span aria-hidden="true">◎</span> {l.upper()} <span aria-hidden="true">⌄</span></summary><div>{choices}</div></details></div></header>'''

def instagram_link(account, label):
    icon = '<svg aria-hidden="true" focusable="false" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.4" cy="6.8" r="1" fill="currentColor" stroke="none"/></svg>'
    return f'<a class="instagram-link" href="https://www.instagram.com/{account}/" aria-label="{label}: {account}">{icon}<span>{account}</span></a>'


def contact(l,t):
    optvals = ("Jautājums","Grāmatas tēmas ideja","Sadarbības piedāvājums","Cits")
    opts = "".join(f'<option value="{v}">{t[k]}</option>' for v,k in zip(optvals,("f_topic_q","f_topic_idea","f_topic_partner","f_topic_other")))
    return f'''<section id="contact" class="contact"><div class="wrap split"><div><h2>{t['contactTitle']}</h2><p>{t['contactBody']}</p><div class="instagram-links">{instagram_link('tapodetective', t['tapoInstagram'])}{instagram_link('linetteflorin', t['linetteInstagram'])}{instagram_link('brunodoranbooks', t['brunoInstagram'])}</div></div>
<form action="https://api.web3forms.com/submit" method="post" id="contact-form" data-sending="{t['f_sending']}" data-success="{t['f_success']}" data-error="{t['f_error']}">
<input type="hidden" name="access_key" value="{escape(FORM_KEY)}"><input type="hidden" name="from_name" value="UFlow Skills"><input type="hidden" name="subject" value="UFlow Skills"><input type="hidden" name="valoda" value="{l.upper()}">
<input class="trap" type="checkbox" name="botcheck" tabindex="-1" aria-hidden="true" autocomplete="off">
<div class="field-pair"><label>{t['f_name']}<input name="name" autocomplete="name" required maxlength="100"></label><label>{t['f_email']}<input type="email" name="email" autocomplete="email" required maxlength="150"></label></div>
<label>{t['f_topic']}<select name="tema">{opts}</select></label><label>{t['f_message']}<textarea name="message" rows="4" required maxlength="3000" placeholder="{t['f_message_ph']}"></textarea></label>
<p class="fine">{t['f_privacy']}</p><button class="button">{t['f_send']} {ICON}</button><p class="form-status" role="status" aria-live="polite"></p></form></div></section>'''

def homepage(l,t):
    tapo=route(l,True)
    cards = []
    for key,href,action,cover,w,h in (
        ("topic1",tapo,t['shelfTapo'],f'/art/cover-{l}.webp',660,825),
        ("topic2",route(l,"parents"),t['shelfParents'],'/art/unspinning-parenthood-cover.webp',760,1150),
        ("brunoTopic",route(l,"bruno"),t['shelfParents'],'/art/close-at-any-distance-cover.webp',760,1216)
    ):
        cards.append(f'''<article class="shelf-card"><a class="shelf-card-link" href="{href}"><img src="{cover}" alt="" loading="lazy" decoding="async" width="{w}" height="{h}"><div><h3>{t[key]}</h3><p>{t[key+"Body"]}</p><span class="shelf-card-action">{action} {ICON}</span></div></a></article>''')
    return f'''<section id="top" class="homehero"><div class="wrap intro">
<div class="intro-copy"><h1>{t['homeTitle']}</h1><p class="lead">{t['homeLead']}</p><a class="button" href="{tapo}">{t['meet']} {ICON}</a></div>
<figure class="garden"><img src="/art/tapo-garden.webp" alt="{t['gardenAlt']}" width="1280" height="1096" fetchpriority="high"><figcaption><span>{t['series']}</span><span>Linette Florin</span></figcaption></figure></div></section>
<section id="tapo" class="feature"><div class="wrap feature-inner"><a class="thumb" href="{tapo}" aria-label="{t['bookTitle']}"><img src="/art/cover-{l}.webp" width="660" height="825" loading="lazy" alt=""></a>
<div><p class="eyebrow">{t['series']} · {t['bookOne']}</p><h2>{t['bookTitle']}</h2><p>{t['heroLine']}</p><a class="textlink" href="{tapo}#sample">{t['sample']} {ICON}</a></div></div></section>
<section id="topics" class="wrap catalog"><h2>{t['topics']}</h2><div class="subjects shelf-cards">{"".join(cards)}</div></section>
<section class="info"><div class="wrap infogrid"><article id="about"><h2>{t['aboutTitle']}</h2><p>{t['aboutBody']}</p></article><article id="formats"><h2>{t['formats']}</h2><p>{t['formatsBody']}</p></article></div></section>{contact(l,t)}'''

def book_video(t):
    return f'''<section id="trailers" class="wrap story-video" aria-labelledby="story-video-title">
<div class="story-video-copy"><h2 id="story-video-title">{t['videoHeading']}</h2><p>{t['videoLead']}</p><a class="textlink" href="/art/tapo-trailer-1.mp4">{t['openVideo']} {ICON}</a></div>
<video controls playsinline preload="none" width="720" height="1280" poster="/art/tapo-trailer-1.webp" aria-labelledby="story-video-title"><source src="/art/tapo-trailer-1.mp4" type="video/mp4"></video>
</section>'''

def edition_cards(l,t,editions, *, book_name="Tapo", shared_language=None):
    lv_languages = {"en":"Angļu valodā","de":"Vācu valodā","fr":"Franču valodā","es":"Spāņu valodā"}
    groups=[]
    group_by_language = l == "lv" and shared_language is None
    for code in (lv_languages if group_by_language else (shared_language or l,)):
        label=escape(lv_languages[code]) if group_by_language else ""
        cards=[]
        for e in editions:
            if e['lang'] != code:
                continue
            fmt=t[e['format']]
            context=f"{label} · {fmt}" if label else fmt
            cards.append(f'''<div class="edition-card"><h{'4' if label else '3'}>{fmt}</h{'4' if label else '3'}><a class="button edition-buy" href="{e['url']}" aria-label="{t['purchase']} · {context}">{t['purchase']} {ICON}</a><a class="edition-qr" href="{e['qr']}" download="{book_name}-{code}-{e['format']}-QR.svg" aria-label="{t['downloadQr']} · {context}"><img src="{e['qr']}" width="88" height="88" alt="" loading="lazy"><span>{t['downloadQr']}</span></a></div>''')
        if cards:
            grid=f'<div class="edition-grid">{"".join(cards)}</div>'
            groups.append(f'<section class="edition-language" aria-labelledby="ed-{code}"><h3 id="ed-{code}">{label}</h3>{grid}</section>' if label else grid)
    if not groups and t["pending"]:
        return f'<p>{t["pending"]}</p>'
    return '<div class="edition-languages">' + "".join(groups) + '</div>' if group_by_language else "".join(groups)

def pinterest_section(t):
    return f'''<section id="activities" class="wrap tapo-activities" aria-labelledby="activities-title">
<div class="tapo-activities-card"><div><h2 id="activities-title">{t['pinterestTitle']}</h2><p>{t['pinterestDesc']}</p></div>
<a class="pinterest-link" href="https://www.pinterest.com/tapodetective/"><svg aria-hidden="true" focusable="false" width="30" height="30" viewBox="0 0 24 24" fill="#e60023"><path d="M12 0a12 12 0 0 0-4.373 23.173c-.06-.949-.012-2.085.237-3.157l1.544-6.53s-.383-.765-.383-1.894c0-1.774 1.028-3.1 2.308-3.1 1.088 0 1.613.817 1.613 1.796 0 1.094-.697 2.729-1.057 4.244-.3 1.267.636 2.301 1.885 2.301 2.263 0 4.002-2.386 4.002-5.826 0-3.048-2.191-5.18-5.32-5.18-3.623 0-5.752 2.718-5.752 5.528 0 1.094.422 2.268.949 2.906.104.126.12.236.088.364l-.353 1.443c-.056.233-.184.283-.424.171-1.581-.736-2.569-3.047-2.569-4.904 0-3.995 2.902-7.664 8.365-7.664 4.391 0 7.804 3.129 7.804 7.31 0 4.361-2.751 7.872-6.57 7.872-1.283 0-2.49-.667-2.903-1.454l-.789 3.007c-.285 1.099-1.056 2.476-1.572 3.315A12 12 0 1 0 12 0z"/></svg><span>{t['pinterestCta']}<small>@tapodetective</small></span>{ICON}</a></div>
</section>'''

def author_profile(t, bio_key, portrait="linette-florin-portrait", alt_key="authorPortraitAlt"):
    paragraphs = "".join(f"<p>{paragraph}</p>" for paragraph in t[bio_key].split("\n\n"))
    return f'''<div class="author-profile"><img class="author-portrait" src="/art/{portrait}.webp" width="640" height="640" loading="lazy" decoding="async" alt="{t[alt_key]}"><div class="author-bio">{paragraphs}</div></div>'''

def bookpage(l,t,editions):
    cover_language = "de" if l == "de" else "en"
    cards=[]
    for n,key in [(2,"firstPageAlt"),(3,"secondPageAlt")]:
        img=f"/art/page-{n}-{l}.webp"
        cards.append(f'''<article class="sample-page"><a class="page-image" href="{img}" data-preview="{n}" aria-label="{ENLARGE[l]} {n}"><img width="920" height="1150" src="{img}" loading="lazy" alt="{t[key]}"><span aria-hidden="true">⤢</span></a>
<div class="page-label">{t['page']} {n}</div><details class="transcript"><summary>{READ_TEXT[l]}</summary><p>{escape(EXCERPTS[l][n-2])}</p></details></article>''')
    sales=edition_cards(l,t,editions)
    return f'''<section class="bookhero"><div class="wrap bookgrid">
<div class="jacket"><img src="/art/cover-{l}.webp" width="660" height="825" alt="{t['coverAlt']} «{t['bookTitle']}»" fetchpriority="high"></div>
<div class="bookintro"><p class="eyebrow"><span class="rule"></span>{t['series']}</p><p class="booknumber">{t['bookOne']} <span>·</span> {t['age']}</p><h1>{t['bookTitle']}</h1>
<p class="author">{t['by']} <a href="#author"><strong>Linette Florin</strong></a></p><p class="lead">{t['heroLine']}</p><div class="actions"><a class="button" href="#sample">{t['sample']} <span aria-hidden="true">↓</span></a><a class="textlink" href="#trailers">{t['videoLink']}</a><a class="textlink" href="#editions">{t['buyTitle']}</a><a class="textlink" href="#activities">{t['pinterestQuick']}</a></div><div class="tapo-game-link">{game_link(l)}</div></div></div>
{book_video(t)}
</section>
<section id="sample" class="wrap preview"><div class="section-title"><h2>{t['look']}</h2><p>{LANGS[l]} <span>·</span> {t['page']} 2–3</p></div><div class="pages">{''.join(cards)}</div></section>
{pinterest_section(t)}
<section class="wrap infogrid book-information">
<article><h2>{t['audienceTitle']}</h2><p>{t['audienceBody']}</p></article>
<article id="author"><h2>{t['authorTitle']}</h2>{author_profile(t, 'authorBio')}{instagram_link('tapodetective', t['tapoInstagram'])}</article>
</section>
<section class="info editions-section" id="editions" aria-labelledby="editions-title"><div class="wrap"><h2 id="editions-title">{t['buyTitle']}</h2>{sales}</div></section>
<section class="wrap next-book-section" id="next-book" aria-labelledby="next-book-title"><h2 id="next-book-title">{t['bookTwo']}</h2><div class="next-book-content"><figure class="next-cover"><img src="/art/cover-tapo2-{cover_language}.webp" width="560" height="700" alt="{t['coverAlt']} «{t['bookTwo']}»" loading="lazy" decoding="async"></figure><p>{t['nextBody']}</p></div></section>
<dialog id="reader" aria-label="{t['sample']}"><div class="reader-tools"><button type="button" data-prev aria-label="{t['previous']}">←</button><span data-reader-page aria-live="polite"></span><button type="button" data-next aria-label="{t['next']}">→</button><button type="button" data-close>{t['close']} ×</button></div><div class="reader-scroll"><img alt="" data-reader-image></div></dialog>'''

def parentspage(l,t,editions):
    sales = edition_cards(l,t,editions,book_name="Unspinning-Parenthood",shared_language="en")
    return f'''<section class="parents-hero"><div class="wrap parents-layout">
<div class="parents-copy"><a class="textlink parents-back" href="{route(l)}#topics"><span aria-hidden="true">←</span> {t['parentsBack']}</a><p class="eyebrow"><span class="rule"></span>{t['topic2']}</p>
<h1 lang="en">Unspinning Parenthood</h1><p class="parents-subtitle" lang="en">Raising Independent Children Without Losing Yourself</p>
<p class="parents-author">{t['by']} <a href="#author"><strong>Linette Florin</strong></a></p>{instagram_link('linetteflorin', t['linetteInstagram'])}<p class="parents-tag">{t['parentsTag']}</p><p class="lead">{t['parentsDesc']}</p>
<div class="parents-purchase"><a class="button" href="#editions">{t['parentsAvailable']} <span aria-hidden="true">↓</span></a></div></div>
<figure class="parents-cover"><img src="/art/unspinning-parenthood-cover.webp" width="760" height="1150" fetchpriority="high" alt="{t['coverAlt']} «Unspinning Parenthood»"></figure></div></section>
<section class="parents-editions editions-section" id="editions" aria-labelledby="editions-title"><div class="wrap"><h2 id="editions-title">{t['buyTitle']}</h2>{sales}</div></section>
<section class="wrap parents-inside" aria-labelledby="parents-inside-title"><h2 id="parents-inside-title">{t['parentsInside']}</h2><ul><li>{t['parentsMethod']}</li><li>{t['parentsMissions']}</li><li>{t['parentsExperiment']}</li></ul></section>
<section class="wrap parents-author-section" id="author" aria-labelledby="author-title"><h2 id="author-title">{t['authorTitle']}</h2>{author_profile(t, 'authorBioMedium')}</section>'''

def brunopage(l,t,editions):
    sales = edition_cards(l,t,editions,book_name="Close-at-Any-Distance",shared_language="en")
    inside = "".join(f"<li>{t[key]}</li>" for key in ("brunoRhythm","brunoScripts","brunoAges","brunoTech","brunoParcels","brunoPlan"))
    language = f'<p class="book-language">{t["brunoLanguage"]}</p>' if t["brunoLanguage"] else ""
    return f'''<section class="parents-hero"><div class="wrap parents-layout">
<div class="parents-copy"><a class="textlink parents-back" href="{route(l)}#topics"><span aria-hidden="true">←</span> {t['parentsBack']}</a><p class="eyebrow"><span class="rule"></span><span lang="en">The Grown Family Handbooks</span></p>
<h1 lang="en">Close at Any Distance</h1><p class="parents-subtitle" lang="en">How to Stay Connected With Your Adult Children and Grandchildren When You Live Far Apart</p>
<p class="parents-author">{t['brunoBy']} <a href="#author"><strong>Bruno Doran</strong></a></p>{instagram_link('brunodoranbooks', t['brunoInstagram'])}<p class="parents-tag">{t['brunoTag']}</p><p class="lead">{t['brunoDesc']}</p>{language}
<div class="parents-purchase"><a class="button" href="#editions">{t['parentsAvailable']} <span aria-hidden="true">↓</span></a></div></div>
<figure class="parents-cover"><img src="/art/close-at-any-distance-cover.webp" width="760" height="1216" fetchpriority="high" alt="{t['coverAlt']} «Close at Any Distance»"></figure></div></section>
<section class="parents-editions editions-section bruno-editions" id="editions" aria-labelledby="editions-title"><div class="wrap"><h2 id="editions-title">{t['buyTitle']}</h2>{sales}</div></section>
<section class="wrap parents-inside" aria-labelledby="parents-inside-title"><h2 id="parents-inside-title">{t['parentsInside']}</h2><ul>{inside}</ul></section>
<section class="wrap parents-author-section" id="author" aria-labelledby="author-title"><h2 id="author-title">{t['brunoAuthorTitle']}</h2>{author_profile(t, 'brunoBio', 'bruno-doran-portrait', 'brunoPortraitAlt')}</section>'''

def html(l,book,editions,parents_editions,bruno_editions):
    t = {k:escape(v,quote=True) for k,v in COPY[l].items()}
    href = route(l,book)
    title = (t['series']+' | ' if book else '')+'UFlow Skills'+('' if book else ' · '+t['homeTitle'])
    desc = t['heroLine'] if book else t['homeLead']
    image = '/art/cover-'+l+'.webp' if book else '/art/tapo-garden.webp'
    if book == 'parents':
        title = 'Unspinning Parenthood | UFlow Skills'
        desc = t['parentsDesc']
        image = '/art/unspinning-parenthood-cover.webp'
    if book == 'bruno':
        title = 'Close at Any Distance · Bruno Doran | UFlow Skills'
        desc = t['brunoDesc']
        image = '/art/close-at-any-distance-cover.webp'
    if book in ("learning","thinking-lab"):
        lt = learning_labels(l)
        title = ('Tapo’s Thinking Lab' if book == "thinking-lab" else lt["catalogTitle"]) + ' | UFlow Skills'
        desc = escape(lt["seriesIntro"] if book == "thinking-lab" else lt["catalogIntro"],quote=True)
        image = '/art/tapo-garden.webp'
    publisher = {"@type":"Organization","@id":ORIGIN+"/#organization","name":"UFlow Skills","url":ORIGIN+"/","logo":ORIGIN+"/logo-512.png"}
    website = {"@type":"WebSite","@id":ORIGIN+"/#website","url":ORIGIN+"/","name":"UFlow Skills","inLanguage":list(LANGS),"publisher":{"@id":publisher["@id"]}}
    graph = [publisher, website]
    if book == 'parents':
        graph.append({'@type':'Book','name':'Unspinning Parenthood','inLanguage':'en','url':ORIGIN+href,'image':ORIGIN+image,'author':{'@type':'Person','name':'Linette Florin'},'publisher':{'@id':publisher['@id']}})
    elif book == 'bruno':
        graph.append({'@type':'Book','name':'Close at Any Distance','alternativeHeadline':'How to Stay Connected With Your Adult Children and Grandchildren When You Live Far Apart','inLanguage':'en','url':ORIGIN+href,'image':ORIGIN+image,'author':{'@type':'Person','name':'Bruno Doran'},'isPartOf':{'@type':'BookSeries','name':'The Grown Family Handbooks'},'publisher':{'@id':publisher['@id']}})
    elif book is True:
        graph.append({"@type":"Book","name":COPY[l]["bookTitle"],"inLanguage":l,"url":ORIGIN+href,"image":ORIGIN+image,"author":{"@type":"Person","name":"Linette Florin"},"isPartOf":{"@type":"BookSeries","name":COPY[l]["series"]},"publisher":{"@id":publisher["@id"]}})
    structured = json.dumps({"@context":"https://schema.org","@graph":graph},ensure_ascii=False).replace("<","\\u003c")
    alternate = "\n".join(f'<link rel="alternate" hreflang="{code}" href="{ORIGIN}{route(code,book)}">' for code in LANGS)
    return f'''<!doctype html>
<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#192f43">
<link rel="canonical" href="{ORIGIN}{href}">{alternate}
<link rel="alternate" hreflang="x-default" href="{ORIGIN}{route('en',book)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="UFlow Skills"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{ORIGIN}{href}"><meta property="og:image" content="{ORIGIN}{image}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{structured}</script>
<link rel="stylesheet" href="/assets/site.css"><script defer src="/assets/site.js"></script>
</head><body>{header(l,t,book)}<main id="main">{learning_catalog(l, tapo_url=route(l, True)) if book == 'learning' else learning_series(l) if book == 'thinking-lab' else parentspage(l,t,parents_editions) if book == 'parents' else brunopage(l,t,bruno_editions) if book == 'bruno' else bookpage(l,t,editions) if book else homepage(l,t)}</main>
<footer><div class="wrap">{brand(route(l))}<span>© 2026 UFlow Skills</span><a href="{route(l)}#contact">{t['navContact']}</a></div></footer></body></html>'''

def main():
    editions = editions_with_qr(json.loads((SRC / "editions.json").read_text(encoding="utf-8")))
    parents_editions = editions_with_qr(json.loads((SRC / "parents-editions.json").read_text(encoding="utf-8")), prefix="amazon-unspinning-parenthood")
    bruno_editions = editions_with_qr(json.loads((SRC / "bruno-editions.json").read_text(encoding="utf-8")), prefix="amazon-close-at-any-distance")
    links = []
    for l in LANGS:
        for book in (False, True, "parents", "bruno", "learning", "thinking-lab"):
            path = route(l, book)
            write(ROOT / path.strip("/") / "index.html", html(l, book, editions, parents_editions, bruno_editions))
            links.append(f"  <url><loc>{ORIGIN}{path}</loc></url>")
    links.append(f"  <url><loc>{ORIGIN}{CASE_PATH}</loc></url>")
    write(ROOT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"\n".join(links)+'\n</urlset>')

if __name__ == "__main__":
    main()
