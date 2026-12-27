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
from learning import learning_route, labels as learning_labels, catalog as learning_catalog, series as learning_series, game_link, CASE_PATH, CASE_TITLE, GAME_IMAGE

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
PINTEREST = "https://www.pinterest.com/tapodetective/"
BRUNO_SITE = "https://brunodoran.com/"
BRUNO_ACCOUNTS = {"Facebook":"https://www.facebook.com/brunodoranbooks", "Instagram":"https://www.instagram.com/brunodoranbooks/", "Threads":"https://www.threads.com/@brunodoranbooks"}
# Shared addresses: never change /parents/ or /learning/.
# /tapo/ is printed in the first Tapo book. It must always work; it forwards to /children/.
PATHS = {False:"", "children":"children/", True:"children/missing-blue-things/", "parents":"parents/", "bruno":"grown-family/", "authors":"authors/", "about":"about/"}
CHILDREN_PAGES = ("children", True, "learning", "thinking-lab")
SHEETS = (("garden-maze","sheetMaze",480,680), ("crumbs","sheetCrumbs",480,720), ("sock","sheetSock",480,720), ("mission-12","sheetMission",480,600))
# There is no Latvian edition, so Latvian pages offer every other language.
LV_EDITIONS = {"en":"Angļu valodā","de":"Vācu valodā","fr":"Franču valodā","es":"Spāņu valodā"}
ICON = '<span class="arrow" aria-hidden="true">↗</span>'

def route(lang, book=False):
    if book in ("learning", "thinking-lab"):
        return learning_route(lang, book)
    return "/" + ("" if lang == "en" else lang + "/") + PATHS[book]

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
    current = "children" if book in CHILDREN_PAGES else book
    nav = "".join(f'<a href="{route(l,page)}"'+(' aria-current="'+('page' if page == book else 'true')+'"' if page == current else '')+f'>{t[key]}</a>'
        for page,key in (("children","navChildren"),("parents","navParents"),("bruno","brunoTopic"),("authors","navAuthors"),("about","navAbout")))
    choices = "".join(f'<a href="{route(code,book)}" lang="{code}" hreflang="{code}" data-language="{code}"'+(' aria-current="true"' if code==l else '')+f'>{name}</a>' for code,name in LANGS.items())
    return f'''<a class="skip" href="#main">{t['skip']}</a><header id="top"><div class="wrap mast">{brand(home)}
<nav aria-label="UFlow Skills">{nav}</nav>
<details class="languages"><summary aria-label="{t['language']} · {LANGS[l]}"><span aria-hidden="true">◎</span> {l.upper()} <span aria-hidden="true">⌄</span></summary><div>{choices}</div></details></div></header>'''

def footer(l, t, book):
    def column(title, links):
        return f'<div><h2>{title}</h2><ul>' + "".join(f'<li><a href="{url}">{label}</a></li>' for label,url in links) + '</ul></div>'
    columns = (
        column(t['navChildren'], ((t['booksTitle'],route(l,"children")), (t['clubTitle'],route(l,"learning")), ("Tapo Instagram","https://www.instagram.com/tapodetective/"), ("Tapo Pinterest",PINTEREST)))
        + column(t['navParents'], (("Unspinning Parenthood",route(l,"parents")), ("Linette Florin Instagram","https://www.instagram.com/linetteflorin/")))
        + column(t['brunoTopic'], (("Close at Any Distance",route(l,"bruno")), ("brunodoran.com",BRUNO_SITE), *((f"Bruno {name}",url) for name,url in BRUNO_ACCOUNTS.items())))
        + column("UFlow Skills", ((t['navAuthors'],route(l,"authors")), (t['footerAbout'],route(l,"about")))))
    old_anchors = (' id="contact"', ' id="about"') if book is False else ('', '')
    # Home links with #contact and #about were shared before the About page existed.
    return f'''<footer{old_anchors[0]}><div class="wrap footer-columns"{old_anchors[1]}>{columns}</div><div class="wrap footer-end">{brand(route(l))}<span>© 2026 UFlow Skills</span></div></footer>'''

def instagram_link(account, label):
    icon = '<svg aria-hidden="true" focusable="false" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.4" cy="6.8" r="1" fill="currentColor" stroke="none"/></svg>'
    return f'<a class="instagram-link" href="https://www.instagram.com/{account}/" aria-label="{label}: {account}">{icon}<span>{account}</span></a>'


def aboutpage(l,t):
    optvals = ("Jautājums","Grāmatas tēmas ideja","Sadarbības piedāvājums","Cits")
    opts = "".join(f'<option value="{v}">{t[k]}</option>' for v,k in zip(optvals,("f_topic_q","f_topic_idea","f_topic_partner","f_topic_other")))
    return f'''<section id="contact" class="contact"><div class="wrap split"><div><h1>{t['aboutTitle']}</h1><p class="lead">{t['aboutBody']}</p><h2>{t['contactTitle']}</h2><p>{t['contactBody']}</p></div>
<form action="https://api.web3forms.com/submit" method="post" id="contact-form" data-sending="{t['f_sending']}" data-success="{t['f_success']}" data-error="{t['f_error']}">
<input type="hidden" name="access_key" value="{escape(FORM_KEY)}"><input type="hidden" name="from_name" value="UFlow Skills"><input type="hidden" name="subject" value="UFlow Skills"><input type="hidden" name="valoda" value="{l.upper()}">
<input class="trap" type="checkbox" name="botcheck" tabindex="-1" aria-hidden="true" autocomplete="off">
<div class="field-pair"><label>{t['f_name']}<input name="name" autocomplete="name" required maxlength="100"></label><label>{t['f_email']}<input type="email" name="email" autocomplete="email" required maxlength="150"></label></div>
<label>{t['f_topic']}<select name="tema">{opts}</select></label><label>{t['f_message']}<textarea name="message" rows="4" required maxlength="3000" placeholder="{t['f_message_ph']}"></textarea></label>
<p class="fine">{t['f_privacy']}</p><button class="button">{t['f_send']} {ICON}</button><p class="form-status" role="status" aria-live="polite"></p></form></div></section>'''

def homepage(l,t,bruno_editions):
    doors = "".join(f'''<a class="door shelf-{color}" href="{route(l,page)}"><img src="{cover}" alt="" width="{w}" height="{h}"><div><h2>{t[title]}</h2><p>{t[body]}</p></div><span class="door-action">{t[action]}</span></a>'''
        for color,page,cover,w,h,title,body,action in (
            ("sun","children",f"/art/cover-{l}.webp",660,825,"navChildren","doorChildren","shelfTapo"),
            ("red","parents","/art/unspinning-parenthood-cover.webp",760,1150,"navParents","doorParents","doorParentsGo"),
            ("navy","bruno","/art/close-at-any-distance-cover.webp",760,1216,"brunoTopic","doorGrown","doorGrownGo")))
    see_book = f'''<a class="button ghost" href="{route(l,"bruno")}">{t['doorGrownBook']}</a>'''
    # The newest book: change the cover, title and text here after each launch.
    return f'''<section class="wrap block" id="topics"><h1>{t['homeTitle']}</h1><p class="lead">{t['homeLead']}</p><div class="doors">{doors}</div></section>
<section class="band"><div class="wrap block newest"><img class="book-cover" src="/art/close-at-any-distance-cover.webp" alt="{t['coverAlt']} «Close at Any Distance»" width="760" height="1216" loading="lazy" decoding="async"><div><p class="tag">{t['newest']}</p><h2 lang="en">Close at Any Distance</h2><p class="lead">{t['brunoDesc']}</p>{book_language(t)}{buy_buttons(t,bruno_editions,see_book)}</div></div></section>
<section class="wrap block">{club(l,t)}</section>
<section class="band"><div class="wrap block"><h2>{t['authorsTitle']}</h2>{author_cards(l,t)}</div></section>'''

def book_language(t):
    return f'<p class="book-language">{t["brunoLanguage"]}</p>' if t["brunoLanguage"] else ""

def sheets(t):
    return '<div class="sheets">' + "".join(f'<a href="{PINTEREST}"><img src="/art/sheet-{name}.webp" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{t[key]}. {t["opensPinterest"]}"></a>' for name,key,w,h in SHEETS) + '</div>'

def sheets_card(t, level=3):
    return f'''<article class="card"><h{level}>{t['printTitle']}</h{level}><p>{t['printBody']}</p>{sheets(t)}<a class="button" href="{PINTEREST}">{t['printAll']}</a></article>'''

def club(l,t):
    play = escape(learning_labels(l)["play"])
    return f'''<h2><a class="quiet" href="{route(l,"learning")}">{t['clubTitle']}</a></h2><p class="lead">{t['clubLead']}</p><div class="pair"><article class="card picture-card"><img src="{GAME_IMAGE}" width="1200" height="900" alt="" loading="lazy" decoding="async"><div><h3 lang="en">{CASE_TITLE}</h3><p>{t['gameBody']}</p><a class="button" href="{CASE_PATH}" hreflang="en" aria-label="{play}: {CASE_TITLE}">{play}</a></div></article>{sheets_card(t)}</div>'''

def author_cards(l,t):
    def card(name, portrait, alt_key, bio_key, links):
        return f'''<article class="card author-card"><img src="/art/{portrait}.webp" width="640" height="640" loading="lazy" decoding="async" alt="{t[alt_key]}"><div><h3>{name}</h3><p>{t[bio_key]}</p><div class="buttons">{links}</div></div></article>'''
    return ('<div class="pair">'
        + card("Linette Florin","linette-florin-portrait","authorPortraitAlt","authorBioMedium",f'''<a class="button" href="{route(l,"children")}">{t['booksTitle']}</a><a class="button" href="{route(l,"parents")}">{t['doorParentsGo']}</a>''')
        + card("Bruno Doran","bruno-doran-portrait","brunoPortraitAlt","brunoBio",f'''<a class="button" href="{route(l,"bruno")}">{t['brunoBooks']}</a><a class="button ghost" href="{BRUNO_SITE}">brunodoran.com</a>''')
        + '</div>')

def authorspage(l,t):
    return f'''<section class="wrap block"><h1>{t['navAuthors']}</h1>{author_cards(l,t)}</section>'''

def onward(t, *links):
    """Links at the end of a section on long pages: where to go next, then back to the top."""
    items = "".join(f'<a href="{target}">{label} <span aria-hidden="true">{arrow}</span></a>' for target,label,arrow in links)
    return f'''<p class="onward">{items}<a href="#top">{t['backTop']} <span aria-hidden="true">↑</span></a></p>'''

def childrenpage(l,t,editions):
    to_club = onward(t, ("#club",t['clubTitle'],"↓"))
    to_books = onward(t, ("#books",t['booksTitle'],"↑"))
    club_link = f'''<a class="button ghost" href="#club">{t['clubTitle']}</a>'''
    hero_links = (f'''<div class="buttons"><a class="button" href="#books">{t['booksTitle']}</a>{club_link}</div>''' if l == "lv"
        else buy_buttons(t,[e for e in editions if e['lang'] == l],club_link))
    cover_language = "de" if l == "de" else "en"
    return f'''<section class="shelf-sun"><div class="wrap block shelf-hero"><div><h1>{t['series']}</h1><p class="lead">{t['childrenLead']}</p>{hero_links}</div><img class="scene" src="/art/tapo-garden.webp" alt="{t['gardenAlt']}" width="1280" height="1096" fetchpriority="high"></div></section>
<section class="wrap block" id="books"><h2>{t['booksTitle']}</h2><div class="pair">
<article class="card book-card"><img src="/art/cover-{l}.webp" width="660" height="825" alt="" loading="lazy" decoding="async"><div><h3>{t['bookTitle']}</h3><p>{t['bookOneBody']}</p>{buy_tapo(l,t,editions)}<a class="textlink" href="{route(l,True)}#sample">{t['sample']}</a></div></article>
<article class="card book-card"><img src="/art/cover-tapo2-{cover_language}.webp" width="560" height="700" alt="" loading="lazy" decoding="async"><div><h3>{t['bookTwo']}</h3><p>{t['nextBody']}</p></div></article></div>{to_club}</section>
<section class="band" id="club"><div class="wrap block">{club(l,t)}<article class="card follow-card"><div><h3>Tapo Instagram</h3><p>{t['tapoInstagramBody']}</p></div>{instagram_link('tapodetective', t['tapoInstagram'])}</article><p class="author">{t['by']} <a href="{route(l,"authors")}"><strong>Linette Florin</strong></a></p>{to_books}</div></section>'''

def book_video(t):
    return f'''<section id="trailers" class="wrap story-video" aria-labelledby="story-video-title">
<div class="story-video-copy"><h2 id="story-video-title">{t['videoHeading']}</h2><p>{t['videoLead']}</p><a class="textlink" href="/art/tapo-trailer-1.mp4">{t['openVideo']} {ICON}</a></div>
<video controls playsinline preload="none" width="720" height="1280" poster="/art/tapo-trailer-1.webp" aria-labelledby="story-video-title"><source src="/art/tapo-trailer-1.mp4" type="video/mp4"></video>
</section>'''

def edition_cards(l,t,editions, *, book_name="Tapo", shared_language=None):
    groups=[]
    group_by_language = l == "lv" and shared_language is None
    for code in (LV_EDITIONS if group_by_language else (shared_language or l,)):
        label=escape(LV_EDITIONS[code]) if group_by_language else ""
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

def activities_section(l,t):
    return f'''<section id="activities" class="wrap block" aria-labelledby="activities-title"><h2 id="activities-title">{t['clubTitle']}</h2>{sheets_card(t)}{onward(t, ("#author",t['authorTitle'],"↓"), ("#editions",t['purchase'],"↓"))}</section>'''

def buy_links(t, editions, context=""):
    # Compact language rows show just "Kindle"; the full name stays in the label.
    text = lambda fmt: "Kindle" if context and fmt == "kindle" else t[fmt]
    order = ("paperback","hardcover","kindle")
    return "".join(f'''<a class="button" href="{e['url']}" aria-label="{t['purchase']} · {context}{t[e['format']]}">{text(e['format'])}</a>''' for e in sorted(editions, key=lambda e: order.index(e['format'])))

def buy_buttons(t, editions, extra=""):
    """Direct Amazon buttons, one per format. QR codes stay in the editions section."""
    return f'''<p class="tag">{t['purchase']}</p><div class="buttons">{buy_links(t,editions)}{extra}</div>'''

def buy_tapo(l, t, editions):
    if l != "lv":
        return buy_buttons(t, [e for e in editions if e['lang'] == l])
    rows = "".join(f'''<li><span>{name}</span><div class="buttons">{buy_links(t,[e for e in editions if e['lang'] == code],name+" · ")}</div></li>''' for code,name in LV_EDITIONS.items())
    return f'''<p class="tag">{t['purchase']}</p><ul class="buy-languages">{rows}</ul>'''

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
    buy=("#editions",t['purchase'],"↓")
    return f'''<section class="bookhero"><div class="wrap bookgrid">
<div class="jacket"><img src="/art/cover-{l}.webp" width="660" height="825" alt="{t['coverAlt']} «{t['bookTitle']}»" fetchpriority="high"></div>
<div class="bookintro"><p class="eyebrow"><span class="rule"></span><a class="quiet" href="{route(l,"children")}">{t['series']}</a></p><p class="booknumber">{t['bookOne']} <span>·</span> {t['age']}</p><h1>{t['bookTitle']}</h1>
<p class="author">{t['by']} <a href="#author"><strong>Linette Florin</strong></a></p><p class="lead">{t['heroLine']}</p>{buy_tapo(l,t,editions)}<div class="actions"><a class="textlink" href="#sample">{t['sample']}</a><a class="textlink" href="#trailers">{t['videoLink']}</a><a class="textlink" href="#activities">{t['pinterestQuick']}</a></div><div class="tapo-game-link">{game_link(l)}</div></div></div>
{book_video(t)}
<div class="wrap">{onward(t, ("#sample",t['look'],"↓"), buy)}</div>
</section>
<section id="sample" class="wrap preview"><div class="section-title"><h2>{t['look']}</h2><p>{LANGS[l]} <span>·</span> {t['page']} 2–3</p></div><div class="pages">{''.join(cards)}</div>{onward(t, ("#activities",t['clubTitle'],"↓"), buy)}</section>
{activities_section(l,t)}
<section class="wrap infogrid book-information">
<article><h2>{t['audienceTitle']}</h2><p>{t['audienceBody']}</p></article>
<article id="author"><h2>{t['authorTitle']}</h2>{author_profile(t, 'authorBioMedium')}{instagram_link('tapodetective', t['tapoInstagram'])}</article>
{onward(t, buy)}</section>
<section class="info editions-section" id="editions" aria-labelledby="editions-title"><div class="wrap"><h2 id="editions-title">{t['buyTitle']}</h2>{sales}{onward(t, ("#next-book",t['bookTwo'],"↓"))}</div></section>
<section class="wrap next-book-section" id="next-book" aria-labelledby="next-book-title"><h2 id="next-book-title">{t['bookTwo']}</h2><div class="next-book-content"><figure class="next-cover"><img src="/art/cover-tapo2-{cover_language}.webp" width="560" height="700" alt="{t['coverAlt']} «{t['bookTwo']}»" loading="lazy" decoding="async"></figure><p>{t['nextBody']}</p></div>{onward(t)}</section>
<dialog id="reader" aria-label="{t['sample']}"><div class="reader-tools"><button type="button" data-prev aria-label="{t['previous']}">←</button><span data-reader-page aria-live="polite"></span><button type="button" data-next aria-label="{t['next']}">→</button><button type="button" data-close>{t['close']} ×</button></div><div class="reader-scroll"><img alt="" data-reader-image></div></dialog>'''

def inside(t, keys):
    return f'''<section class="wrap parents-inside" aria-labelledby="inside-title"><h2 id="inside-title">{t['parentsInside']}</h2><ul>{"".join(f"<li>{t[key]}</li>" for key in keys)}</ul></section>'''

def editions_section(t, sales, cls=""):
    return f'''<section class="parents-editions editions-section {cls}" id="editions" aria-labelledby="editions-title"><div class="wrap"><h2 id="editions-title">{t['buyTitle']}</h2>{sales}</div></section>'''

def parentspage(l,t,editions):
    sales = edition_cards(l,t,editions,book_name="Unspinning-Parenthood",shared_language="en")
    return f'''<section class="shelf-red"><div class="wrap block shelf-hero"><div>
<h1 lang="en">Unspinning Parenthood</h1><p class="shelf-subtitle" lang="en">Raising Independent Children Without Losing Yourself</p>
<p class="author">{t['by']} <a href="#author"><strong>Linette Florin</strong></a></p><p class="tag">{t['parentsTag']}</p><p class="lead">{t['parentsDesc']}</p>{book_language(t)}{buy_buttons(t,editions)}</div>
<img class="book-cover" src="/art/unspinning-parenthood-cover.webp" width="760" height="1150" fetchpriority="high" alt="{t['coverAlt']} «Unspinning Parenthood»"></div></section>
{inside(t,("parentsMethod","parentsMissions","parentsExperiment"))}
{editions_section(t,sales,"three-formats")}
<section class="wrap block" id="author" aria-labelledby="author-title"><h2 id="author-title">{t['authorTitle']}</h2>{author_profile(t, 'authorBioMedium')}</section>
<section class="band"><div class="wrap block"><h2>{t['followLinette']}</h2><p class="lead">{t['followLinetteBody']}</p><div class="buttons"><a class="button" href="https://www.instagram.com/linetteflorin/">Instagram @linetteflorin</a><a class="button ghost" href="{route(l,"children")}">{t['booksTitle']}</a></div></div></section>'''

def brunopage(l,t,editions):
    sales = edition_cards(l,t,editions,book_name="Close-at-Any-Distance",shared_language="en")
    accounts = "".join(f'<a class="button" href="{url}">{name}</a>' for name,url in BRUNO_ACCOUNTS.items())
    return f'''<div class="larger-text"><section class="shelf-navy"><div class="wrap block shelf-hero"><div>
<h1>{t['brunoTopic']}</h1><p class="lead">{t['grownLead']}</p>
<p class="tag">{t['firstBook']}</p><h2 lang="en">Close at Any Distance</h2><p class="shelf-subtitle" lang="en">How to Stay Connected With Your Adult Children and Grandchildren When You Live Far Apart</p>
<p class="lead">{t['brunoDesc']}</p>{book_language(t)}{buy_buttons(t,editions)}</div>
<img class="book-cover" src="/art/close-at-any-distance-cover.webp" width="760" height="1216" fetchpriority="high" alt="{t['coverAlt']} «Close at Any Distance»"></div></section>
{inside(t,("brunoRhythm","brunoScripts","brunoAges","brunoTech","brunoParcels","brunoPlan"))}
{editions_section(t,sales,"three-formats")}
<section class="wrap block" id="author" aria-labelledby="author-title"><h2 id="author-title">{t['brunoAuthorTitle']}</h2>{author_profile(t, 'brunoBio', 'bruno-doran-portrait', 'brunoPortraitAlt')}</section>
<section class="band"><div class="wrap block"><h2>{t['followBruno']}</h2><p class="lead">{t['followBrunoBody']}</p><div class="buttons"><a class="button" href="{BRUNO_SITE}">brunodoran.com</a>{accounts}</div><p class="more-soon">{t['moreSoon']}</p></div></section></div>'''

def html(l,book,editions,parents_editions,bruno_editions):
    t = {k:escape(v,quote=True) for k,v in COPY[l].items()}
    href = route(l,book)
    title = (t['series']+' | ' if book is True else '')+'UFlow Skills'+(' · '+t['homeTitle'] if book is False else '')
    desc = t['heroLine'] if book is True else t['homeLead']
    image = '/art/cover-'+l+'.webp' if book is True else '/art/tapo-garden.webp'
    if book in ('children','authors','about'):
        heading, desc = {'children':(t['navChildren']+' · '+t['series'],t['childrenLead']), 'authors':(t['authorsTitle']+' · Linette Florin, Bruno Doran',t['aboutBody']), 'about':(t['footerAbout'],t['aboutBody'])}[book]
        title = heading+' | UFlow Skills'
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
    content = {
        False: lambda: homepage(l,t,bruno_editions),
        "children": lambda: childrenpage(l,t,editions),
        True: lambda: bookpage(l,t,editions),
        "parents": lambda: parentspage(l,t,parents_editions),
        "bruno": lambda: brunopage(l,t,bruno_editions),
        "authors": lambda: authorspage(l,t),
        "about": lambda: aboutpage(l,t),
        "learning": lambda: learning_catalog(l, tapo_url=route(l,True), sheets=sheets_card(t,2)),
        "thinking-lab": lambda: learning_series(l),
    }[book]()
    return f'''<!doctype html>
<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#192f43">
<link rel="canonical" href="{ORIGIN}{href}">{alternate}
<link rel="alternate" hreflang="x-default" href="{ORIGIN}{route('en',book)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="UFlow Skills"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{ORIGIN}{href}"><meta property="og:image" content="{ORIGIN}{image}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{structured}</script>
<link rel="stylesheet" href="/assets/site.css?v=3"><script defer src="/assets/site.js?v=2"></script>
</head><body>{header(l,t,book)}<main id="main">{content}</main>
{footer(l,t,book)}</body></html>'''

def tapo_forward(l):
    """Page for the printed /tapo/ address. Old links to a section go on to the book page."""
    t = {k:escape(v,quote=True) for k,v in COPY[l].items()}
    children, book = route(l,"children"), route(l,True)
    return f'''<!doctype html>
<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t['series']} | UFlow Skills</title><link rel="canonical" href="{ORIGIN}{children}"><link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script>location.replace((/^#(sample|trailers|activities|author|editions|next-book)$/.test(location.hash)?"{book}":"{children}")+location.search+location.hash)</script>
<noscript><meta http-equiv="refresh" content="0;url={children}"></noscript>
<link rel="stylesheet" href="/assets/site.css?v=3"></head><body><main class="wrap block"><p><a class="textlink" href="{children}">{t['series']}</a></p></main></body></html>'''

def main():
    editions = editions_with_qr(json.loads((SRC / "editions.json").read_text(encoding="utf-8")))
    parents_editions = editions_with_qr(json.loads((SRC / "parents-editions.json").read_text(encoding="utf-8")), prefix="amazon-unspinning-parenthood")
    bruno_editions = editions_with_qr(json.loads((SRC / "bruno-editions.json").read_text(encoding="utf-8")), prefix="amazon-close-at-any-distance")
    links = []
    for l in LANGS:
        for book in (*PATHS, "learning", "thinking-lab"):
            path = route(l, book)
            write(ROOT / path.strip("/") / "index.html", html(l, book, editions, parents_editions, bruno_editions))
            links.append(f"  <url><loc>{ORIGIN}{path}</loc></url>")
        write(ROOT / route(l).strip("/") / "tapo" / "index.html", tapo_forward(l))
    links.append(f"  <url><loc>{ORIGIN}{CASE_PATH}</loc></url>")
    write(ROOT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"\n".join(links)+'\n</urlset>')

if __name__ == "__main__":
    main()
