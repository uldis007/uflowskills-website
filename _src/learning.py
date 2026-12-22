"""Render the localized Learning catalogue and series pages."""
import json
from html import escape
from pathlib import Path

LEARNING = json.loads((Path(__file__).parent / "learning-copy.json").read_text(encoding="utf-8"))
SERIES = "Tapo’s Thinking Lab"
CASE_TITLE = "The Empty Bird Feeder"
CASE_PATH = "/learning/tapos-thinking-lab/case-001/"
ILLUSTRATION = "/art/tapo-garden.webp"

def learning_route(lang, page="learning"):
    return "/" + ("" if lang == "en" else lang + "/") + ("learning/tapos-thinking-lab/" if page == "thinking-lab" else "learning/")

def labels(lang):
    return LEARNING[lang]

def esc(v):
    return escape(v, quote=True)

def list_cards(items, cls):
    return f'<div class="{cls}">' + "".join(f'<article><h3>{esc(title)}</h3><p>{esc(body)}</p></article>' for title, body in items) + "</div>"

def catalog(lang):
    t = labels(lang)
    return f'''<section class="learning-intro wrap">
<h1>{esc(t["catalogTitle"])}</h1><p class="lead">{esc(t["catalogIntro"])}</p>
</section>
<section class="wrap learning-catalog" aria-label="{esc(t["seriesLabel"])}"><article class="learning-feature">
<img src="{ILLUSTRATION}" alt="{esc(t["imageAlt"])}" width="1280" height="1096" fetchpriority="high">
<div class="learning-feature-copy"><p class="eyebrow">{esc(t["seriesLabel"])} · {esc(t["age"])}</p><h2 lang="en">{SERIES}</h2><p>{esc(t["seriesIntro"])}</p>
<a class="button" href="{learning_route(lang, "thinking-lab")}">{esc(t["seriesAction"])} <span aria-hidden="true">→</span></a></div>
</article></section>'''

def series(lang):
    t = labels(lang)
    return f'''<section class="learning-series-hero"><div class="wrap learning-series-grid">
<div><a class="textlink" href="{learning_route(lang)}"><span aria-hidden="true">←</span> {esc(t["backCatalog"])}</a>
<p class="eyebrow learning-age">{esc(t["age"])}</p><h1 lang="en">{SERIES}</h1><p class="lead">{esc(t["seriesIntro"])}</p></div>
<img src="{ILLUSTRATION}" alt="{esc(t["imageAlt"])}" width="1280" height="1096" fetchpriority="high">
</div></section>
<section class="wrap learning-section"><h2>{esc(t["skillsTitle"])}</h2>{list_cards(t["skills"],"learning-skills")}</section>
<section class="info learning-format"><div class="wrap learning-section"><h2>{esc(t["formatTitle"])}</h2>{list_cards(t["format"],"learning-steps")}</div></section>
<section class="wrap learning-section"><h2>{esc(t["firstAdventure"])}</h2>
<article class="learning-case"><h3 lang="en">{CASE_TITLE}</h3><p class="eyebrow">{esc(t["caseLanguage"])}</p><a class="button" href="{CASE_PATH}" hreflang="en">{esc(t["caseAction"])} <span aria-hidden="true">→</span></a></article></section>'''
