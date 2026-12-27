"""Render the localized Learning catalogue and series pages."""
import json
from html import escape
from pathlib import Path

LEARNING = json.loads((Path(__file__).parent / "learning-copy.json").read_text(encoding="utf-8"))
SERIES = "Tapo’s Thinking Lab"
CASE_TITLE = "The Empty Bird Feeder"
CASE_PATH = "/learning/tapos-thinking-lab/case-001/"
GAME_IMAGE = "/art/thinking-lab-empty-bird-feeder.webp"

def learning_route(lang, page="learning"):
    return "/" + ("" if lang == "en" else lang + "/") + ("learning/tapos-thinking-lab/" if page == "thinking-lab" else "learning/")

def labels(lang):
    return LEARNING[lang]

def esc(v):
    return escape(v, quote=True)

def list_cards(items, cls):
    return f'<div class="{cls}">' + "".join(f'<article><h3>{esc(title)}</h3><p>{esc(body)}</p></article>' for title, body in items) + "</div>"

def game_link(lang, *, eager=False):
    """Render the same accessible image link on Learning and Tapo pages."""
    t = labels(lang)
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'''<a class="game-tile" href="{CASE_PATH}" hreflang="en" target="_blank" rel="noopener">
<img src="{GAME_IMAGE}" width="1200" height="900" alt="" {loading}>
<span class="game-tile-caption"><span class="game-tile-play"><span aria-hidden="true">▶</span> {esc(t["play"])}</span>
<strong lang="en">{CASE_TITLE}</strong><span class="game-tile-note">{esc(t["caseLanguage"])} · {esc(t["newTab"])}</span></span></a>'''

def catalog(lang, *, tapo_url, sheets):
    t = labels(lang)
    return f'''<section class="learning-intro wrap">
<h1>{esc(t["catalogTitle"])}</h1>
{game_link(lang, eager=True)}
<p class="lead">{esc(t["catalogIntro"])}</p>
</section>
<section class="wrap learning-catalog" aria-label="{esc(t["seriesLabel"])}">
<article class="learning-feature">
<p class="eyebrow">{esc(t["seriesLabel"])} · {esc(t["age"])}</p><h2 lang="en">{SERIES}</h2><p>{esc(t["seriesIntro"])}</p>
<a class="textlink" href="{learning_route(lang, "thinking-lab")}">{esc(t["seriesAction"])} <span aria-hidden="true">→</span></a>
</article>
<a class="learning-book-link" href="{tapo_url}">
<img src="/art/cover-{lang}.webp" width="660" height="825" alt="" loading="lazy" decoding="async">
<strong>{esc(t["meetTapo"])} <span aria-hidden="true">→</span></strong></a></section>
<section class="band"><div class="wrap block">{sheets}</div></section>'''

def series(lang):
    t = labels(lang)
    return f'''<section class="learning-series-hero"><div class="wrap learning-series-grid">
<div><a class="textlink" href="{learning_route(lang)}"><span aria-hidden="true">←</span> {esc(t["backCatalog"])}</a>
<p class="eyebrow learning-age">{esc(t["age"])}</p><h1 lang="en">{SERIES}</h1><p class="lead">{esc(t["seriesIntro"])}</p></div>
{game_link(lang, eager=True)}
</div></section>
<section class="wrap learning-section"><h2>{esc(t["skillsTitle"])}</h2>{list_cards(t["skills"],"learning-skills")}</section>
<section class="info learning-format"><div class="wrap learning-section"><h2>{esc(t["formatTitle"])}</h2>{list_cards(t["format"],"learning-steps")}</div></section>'''
