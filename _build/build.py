# -*- coding: utf-8 -*-
"""Сборка многоязычного сайта MusicHub.

Использование:  python3 build.py https://твой-домен.com/ [папка_вывода]
"""
import json, re, sys, os, shutil
from html import escape
from translations import LANGS, META, T

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://example.com/").rstrip("/") + "/"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "dist")

template = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()


def page_url(lang):
    return BASE if lang == "ru" else f"{BASE}{lang}/"


def hreflang_block():
    lines = []
    for l in LANGS:
        lines.append(f'    <link rel="alternate" hreflang="{META[l]["hreflang"]}" href="{page_url(l)}">')
    lines.append(f'    <link rel="alternate" hreflang="x-default" href="{page_url("en")}">')
    return "\n".join(lines)


def og_alt_block(lang):
    return "\n".join(
        f'    <meta property="og:locale:alternate" content="{META[l]["og"]}">'
        for l in LANGS if l != lang
    )


def switcher(lang, p):
    items = []
    for l in LANGS:
        href = (p if l == "ru" else f"{p}{l}/")
        if l == "ru" and p == "":
            href = "./"
        cur = ' aria-current="true"' if l == lang else ""
        items.append(
            f'                        <a href="{href}" hreflang="{META[l]["hreflang"]}" lang="{META[l]["hreflang"]}"{cur}>{META[l]["name"]}</a>'
        )
    return f"""                <details class="lang">
                    <summary aria-label="{escape(T[lang]["lang_aria"])}">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
                        <span>{lang.upper()}</span>
                    </summary>
                    <div class="lang-menu">
{chr(10).join(items)}
                    </div>
                </details>"""


def jsonld(lang):
    t = T[lang]
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "MusicHub",
        "applicationCategory": "MultimediaApplication",
        "operatingSystem": "Windows 10, Windows 11",
        "description": t["jsonld_desc"],
        "inLanguage": META[lang]["hreflang"],
        "url": page_url(lang),
        "image": BASE + "img/main-screenshot.png",
        "downloadUrl": "https://download.mawba-1230.workers.dev/",
        "codeRepository": "https://github.com/Mamba1230/MusicHub",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "author": {"@type": "Person", "name": "Mamba1230", "url": "https://github.com/Mamba1230"},
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def render(lang):
    t = T[lang]
    p = "" if lang == "ru" else "../"
    urls = ["music.yandex.ru", t["url2"], t["url3"], "music.youtube.com/explore"]
    vals = dict(t)
    vals.update(
        lang=META[lang]["hreflang"],
        canonical=page_url(lang),
        hreflang=hreflang_block(),
        og_locale=META[lang]["og"],
        og_alt=og_alt_block(lang),
        jsonld=jsonld(lang),
        lang_switcher=switcher(lang, p),
        p=p,
        base=BASE,
        urls_json=json.dumps(urls, ensure_ascii=False),
    )
    # атрибуты — экранируем кавычки
    for k in ("title", "desc", "og_desc", "keywords"):
        vals[k] = escape(vals[k], quote=True)

    def sub(m):
        key = m.group(1)
        if key not in vals:
            raise KeyError(f"[{lang}] нет ключа {key}")
        return vals[key]

    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    for lang in LANGS:
        d = OUT if lang == "ru" else os.path.join(OUT, lang)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(render(lang))

    shutil.copy(os.path.join(HERE, "lang.css"), os.path.join(OUT, "lang.css"))

    # sitemap.xml с hreflang-связками
    alts = "\n".join(
        f'    <xhtml:link rel="alternate" hreflang="{META[l]["hreflang"]}" href="{page_url(l)}"/>' for l in LANGS
    ) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{page_url("en")}"/>'
    urls = "\n".join(
        f"  <url>\n    <loc>{page_url(l)}</loc>\n{alts}\n    <changefreq>monthly</changefreq>\n    <priority>{'1.0' if l == 'ru' else '0.8'}</priority>\n  </url>"
        for l in LANGS
    )
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            f"{urls}\n</urlset>\n"
        )

    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")

    print("OK ->", OUT, "| base:", BASE)


if __name__ == "__main__":
    main()
