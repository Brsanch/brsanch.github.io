#!/usr/bin/env python3
"""Generate the static site from data/results.json. Standard library only.

    python3 build.py        # writes index.html, results/<slug>/index.html,
                            # results.json, llms.txt, sitemap.xml, robots.txt
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "results.json").read_text(encoding="utf-8"))
SITE = DATA["site"]
RESULTS = DATA["results"]
BASE = SITE["base_url"].rstrip("/")
COLLECTION = f"{BASE}/publications/"
PUBLICATIONS = [r for r in RESULTS if r.get("publication")]

DISCOVERABILITY_SLUGS = {"hqsw-halfplane-profile-enclosure", "ccf-fractional-blowup"}

CSS = """
:root{--bg:#fbfaf7;--fg:#1c1b19;--muted:#5d5a55;--line:#dcd8cf;--accent:#1f5f8b;--code:#f1eee7;--ok:#2f6b3a;--warn:#8a5a12}
@media (prefers-color-scheme: dark){:root{--bg:#161614;--fg:#ecebe6;--muted:#a5a199;--line:#34322e;--accent:#8fc1e3;--code:#22211e;--ok:#8fcf9a;--warn:#e0b467}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 Georgia,'Iowan Old Style','Times New Roman',serif}
main,header.site,footer{max-width:46rem;margin:0 auto;padding:0 16px}
header.site{padding-top:28px;padding-bottom:8px;font:15px/1.4 system-ui,-apple-system,'Segoe UI',sans-serif}
header.site a{color:var(--muted);text-decoration:none}
h1{font-size:1.6rem;line-height:1.25;margin:.6em 0 .4em}
h2{font:600 .82rem/1.3 system-ui,-apple-system,'Segoe UI',sans-serif;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:2.2em 0 .5em;border-top:1px solid var(--line);padding-top:1em}
a{color:var(--accent)}
p{margin:.6em 0}
ul{padding-left:1.2em;margin:.4em 0}
li{margin:.45em 0}
.meta{font:14px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif;color:var(--muted)}
.lede{font-size:1.1rem}
pre{background:var(--code);padding:12px 14px;border-radius:6px;overflow-x:auto;font:13.5px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;margin:.6em 0}
code{font:.9em ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.entry{border-top:1px solid var(--line);padding:1.1em 0}
.entry h3{font-size:1.12rem;line-height:1.3;margin:0 0 .25em}
.entry h3 a{text-decoration:none}
.entry p{margin:.25em 0}
.yes h2{color:var(--ok)}.no h2{color:var(--warn)}
.terms{font:13.5px/1.6 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--muted)}
footer{margin-top:3em;padding-top:1em;padding-bottom:3em;border-top:1px solid var(--line);font:14px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif;color:var(--muted)}
"""


def e(text: str) -> str:
    return html.escape(text, quote=True)


def jsonld_script(obj: dict | list) -> str:
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


def citation_doi(r: dict) -> str | None:
    """Paper DOI for Highwire and ScholarlyArticle sameAs. Prefer an explicit
    citation_doi, then a doi.org paper link, then links.doi."""
    links = r.get("links") or {}
    if links.get("citation_doi"):
        return links["citation_doi"]
    paper = links.get("paper") or ""
    prefix = "https://doi.org/"
    if paper.startswith(prefix):
        return paper[len(prefix):]
    return links.get("doi")


def citation_pdf_url(r: dict) -> str | None:
    """Only a URL that was checked to return a PDF (see links.citation_pdf_url)."""
    return (r.get("links") or {}).get("citation_pdf_url")


def page(
    title: str,
    description: str,
    canonical: str,
    body: str,
    jsonld: dict | list | None = None,
    *,
    citation_title: str | None = None,
    publication_date: str | None = None,
    pdf_url: str | None = None,
    doi: str | None = None,
    og_type: str = "article",
    discoverability_tags: bool = False,
) -> str:
    extra = []
    extra.append(f'<meta property="og:title" content="{e(citation_title or title)}">')
    extra.append(f'<meta property="og:description" content="{e(description)}">')
    extra.append(f'<meta property="og:url" content="{e(canonical)}">')
    extra.append(f'<meta property="og:type" content="{e(og_type)}">')
    if citation_title and publication_date:
        # Highwire: author is always "Sanchez, Bryan"; date as YYYY/MM/DD.
        hw_date = publication_date.replace("-", "/")
        extra.append(f'<meta name="citation_title" content="{e(citation_title)}">')
        extra.append('<meta name="citation_author" content="Sanchez, Bryan">')
        extra.append(f'<meta name="citation_publication_date" content="{e(hw_date)}">')
        if pdf_url:
            extra.append(f'<meta name="citation_pdf_url" content="{e(pdf_url)}">')
        if doi:
            extra.append(f'<meta name="citation_doi" content="{e(doi)}">')
        if discoverability_tags:
            extra.append(f'<meta name="citation_author_orcid" content="{e(SITE["orcid"])}">')
    if discoverability_tags:
        extra.append('<meta name="twitter:card" content="summary">')
        extra.append(f'<meta name="twitter:title" content="{e(citation_title or title)}">')
        extra.append(f'<meta name="twitter:description" content="{e(description)}">')
    ld = ""
    if jsonld is not None:
        if isinstance(jsonld, list):
            ld = "".join(jsonld_script(item) for item in jsonld)
        else:
            ld = jsonld_script(jsonld)
    metas = "\n".join(extra) + "\n"
    return (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{e(title)}</title>\n"
        f'<meta name="description" content="{e(description)}">\n'
        f'<meta name="author" content="{e(SITE["author"])}">\n'
        f'<link rel="canonical" href="{e(canonical)}">\n'
        f"{metas}"
        f"<style>{CSS}</style>\n{ld}"
        "</head>\n<body>\n"
        f'<header class="site"><a href="{BASE}/">{e(SITE["author"])} · verified results</a></header>\n'
        f"<main>\n{body}</main>\n"
        "<footer>"
        f'{e(SITE["author"])} · Independent researcher · '
        f'<a href="https://orcid.org/{e(SITE["orcid"])}">ORCID {e(SITE["orcid"])}</a> · '
        f'<a href="{e(SITE["github"])}">GitHub</a> · '
        f'<a href="{BASE}/results.json">results.json</a>'
        "</footer>\n</body>\n</html>\n"
    )


def ul(items: list[str]) -> str:
    return "<ul>\n" + "".join(f"<li>{e(i)}</li>\n" for i in items) + "</ul>\n"


def result_url(r: dict) -> str:
    return f"{BASE}/results/{r['slug']}/"


def reading_links(r: dict) -> str:
    """Use the same URLs for the collection and the article byline."""
    links = r["links"]
    items = [(links["citation_pdf_url"], "Read PDF")]
    if links.get("alphaxiv"):
        items.append((links["alphaxiv"], "alphaXiv"))
    items.extend([(f'https://doi.org/{links["doi"]}', "Zenodo DOI"), (links["repo"], "Code")])
    return " · ".join(f'<a href="{e(url)}">{label}</a>' for url, label in items)


def render_ml_preprints() -> str:
    """Citations to externally hosted papers, separate from the verified results."""
    papers = SITE.get("ml_preprints", [])
    if not papers:
        return ""
    body = "<h2>Machine learning preprints</h2>\n"
    for paper in papers:
        links = " · ".join(
            f'<a href="{e(url)}">{e(label)}</a>' for label, url in paper["links"].items()
        )
        body += (
            f'<div class="entry"><h3><a href="{e(paper["url"])}">{e(paper["title"])}</a></h3>\n'
            f'<p class="meta">{e(SITE["author"])} · {e(paper["citation"])}</p>\n'
            f'<p>{e(paper["short"])}</p>\n<p>{links}</p></div>\n'
        )
    return body


def render_publications() -> str:
    body = "<h1>Preprints</h1>\n<p>Bryan Sanchez · Coding theory, finite geometry and machine learning</p>\n"
    for featured, heading in ((True, "Featured preprints"), (False, "Other preprints")):
        papers = [r for r in PUBLICATIONS if r["publication"]["featured"] is featured]
        if not papers:
            continue
        if not featured:
            papers.sort(key=lambda r: r["date"], reverse=True)
        body += f"<h2>{heading}</h2>\n"
        for r in papers:
            body += (
                f'<div class="entry"><h3><a href="{result_url(r)}">{e(r["title"])}</a></h3>\n'
                f'<p class="meta">{e(r["date"])} · {e(r["status"])}</p>\n'
                f'<p>{e(r["short"])}</p>\n<p>{reading_links(r)}</p></div>\n'
            )
    body += f'<p><a href="{BASE}/certbounds/">CertBounds tables and verification records</a></p>'
    body += render_ml_preprints()
    return page("Preprints — Bryan Sanchez",
                "Preprints by Bryan Sanchez on coding theory, finite geometry and machine learning.",
                COLLECTION, body, og_type="website")


def render_result(r: dict) -> str:
    links = r["links"]
    link_items = [f'<li><a href="{e(links["repo"])}">Code and verification files (GitHub)</a></li>']
    if "paper" in links:
        link_items.append(f'<li><a href="{e(links["paper"])}">{e(links["paper_label"])}</a></li>')
    if "doi" in links:
        link_items.append(
            f'<li>{e(links["doi_label"])}: <a href="https://doi.org/{e(links["doi"])}">doi:{e(links["doi"])}</a></li>'
        )
    check = r["check"]
    pub = r.get("publication")
    lead = f'<p class="lede">{e(r["short"])}</p>\n'
    if pub:
        lead = (
            f'<p>{e(SITE["author"])} · {reading_links(r)}</p>\n'
            f'<h2>Abstract</h2>\n<p>{e(pub["abstract"])}</p>\n'
        )
        if update := pub.get("followup"):
            lead += (
                f'<aside><h2>Subsequent work</h2><p>{e(update["note"])}</p>'
                f'<p><a href="{e(update["url"])}">{e(update["label"])}</a></p></aside>\n'
            )
        link_items.append(f'<li><a href="{COLLECTION}">All coding theory and finite geometry preprints</a></li>')
        link_items.append(f'<li><a href="{BASE}/certbounds/">CertBounds</a></li>')
    body = (
        f"<h1>{e(r['title'])}</h1>\n"
        f'<p class="meta">{e(r["field"])} · {e(r["date"])} · {e(r["status"])}</p>\n'
        + lead
        + "<h2>Result</h2>\n" + ul(r["statements"])
        + '<section class="yes"><h2>How it was checked</h2>\n' + ul(r["verified"]) + "</section>\n"
        + '<section class="no"><h2>What is not machine-checked</h2>\n' + ul(r["not_verified"]) + "</section>\n"
        + "<h2>Check it yourself</h2>\n"
        + f'<p class="meta">Time: {e(check["time"])}. Needs: {e(check["needs"])}.</p>\n'
        + "<pre>" + e("\n".join(check["commands"])) + "</pre>\n"
        + f"<p>{e(check['note'])}</p>\n"
        + "<h2>Files</h2>\n<ul>\n" + "\n".join(link_items) + "\n</ul>\n"
        + "<h2>How AI was used</h2>\n"
        + f"<p>{e(r.get('ai_statement', SITE['ai_statement']))}</p>\n"
        + "<h2>Search terms</h2>\n"
        + f'<p class="terms">{e(" · ".join(r["search_terms"]))}</p>\n'
    )
    jsonld = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "headline": r["title"],
        "abstract": " ".join(r["statements"]),
        "description": r["short"],
        "datePublished": r["date"],
        "keywords": r["search_terms"],
        "url": result_url(r),
        "creativeWorkStatus": r["status"],
        "author": {
            "@type": "Person",
            "name": SITE["author"],
            "identifier": f"https://orcid.org/{SITE['orcid']}",
        },
        "codeRepository": links["repo"],
    }
    doi = citation_doi(r)
    pdf = citation_pdf_url(r)
    if doi:
        jsonld["sameAs"] = f"https://doi.org/{doi}"
    if pub:
        jsonld["abstract"] = pub["abstract"]
        jsonld["encoding"] = {"@type": "MediaObject", "encodingFormat": "application/pdf", "contentUrl": pdf}
        if links.get("alphaxiv"):
            jsonld["sameAs"] = [jsonld["sameAs"], links["alphaxiv"]]
    return page(
        f"{r['title']} — {SITE['author']}",
        r["short"],
        result_url(r),
        body,
        jsonld,
        citation_title=r["title"],
        publication_date=r["date"],
        pdf_url=pdf,
        doi=doi,
        og_type="article",
        discoverability_tags=r["slug"] in DISCOVERABILITY_SLUGS,
    )


def render_robots() -> str:
    sitemaps = [f"{BASE}/sitemap.xml"] + [x["sitemap"] for x in SITE.get("related", []) if x.get("sitemap")]
    return "User-agent: *\nAllow: /\n\n" + "".join(f"Sitemap: {u}\n" for u in sitemaps)


def render_related_html() -> str:
    related = SITE.get("related") or []
    if not related:
        return ""
    items = "".join(
        f'<div class="entry">\n<h3><a href="{e(x["url"])}">{e(x["title"])}</a></h3>\n<p>{e(x["short"])}</p>\n</div>\n'
        for x in related
    )
    return "<h2>Related</h2>\n" + items


def render_index() -> str:
    entries = ""
    for r in RESULTS:
        entries += (
            '<div class="entry">\n'
            f'<h3><a href="{result_url(r)}">{e(r["title"])}</a></h3>\n'
            f'<p class="meta">{e(r["field"])} · {e(r["date"])} · {e(r["status"])}</p>\n'
            f"<p>{e(r['short'])}</p>\n"
            "</div>\n"
        )
    body = (
        "<h1>Verified results</h1>\n"
        + "".join(f"<p>{e(p)}</p>\n" for p in SITE["about"])
        + f'<p><a href="{COLLECTION}">Browse selected preprints</a></p>\n'
        + "<h2>Results</h2>\n"
        + entries
        + render_ml_preprints()
        + render_related_html()
    )
    description = "Mathematical and computational results by Bryan Sanchez, each with how it was checked and how to check it yourself."
    person = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": SITE["author"],
        "url": f"{BASE}/",
        "identifier": f"https://orcid.org/{SITE['orcid']}",
        "sameAs": [
            f"https://orcid.org/{SITE['orcid']}",
            SITE["github"],
            "https://x.com/Branchez7",
        ],
    }
    return page(SITE["title"], description, f"{BASE}/", body, person, og_type="website")


def render_llms() -> str:
    lines = [
        f"# {SITE['title']}",
        "",
        "> " + " ".join(SITE["about"][:2]),
        "",
        "Each result page gives the precise statement, how it was checked, what was not machine-checked, "
        "and the commands to check it. A machine-readable copy of everything is at "
        f"{BASE}/results.json",
        "",
        f"[Selected preprints]({COLLECTION})",
        "",
        "## Results",
        "",
    ]
    for r in RESULTS:
        lines.append(f"- [{r['title']}]({result_url(r)}): {r['short']} ({r['status']})")
    if SITE.get("ml_preprints"):
        lines += ["", "## Machine learning preprints", ""]
        for paper in SITE["ml_preprints"]:
            lines.append(f"- [{paper['title']}]({paper['url']}) · {paper['citation']}")
    related = SITE.get("related") or []
    if related:
        lines += ["", "## Related", ""]
        lines += [f"- [{x['title']}]({x['url']}): {x['short']}" for x in related]
    lines += ["", "## Source", "", f"- [GitHub profile]({SITE['github']})", ""]
    return "\n".join(lines)


def render_sitemap() -> str:
    urls = [f"{BASE}/"] + [result_url(r) for r in RESULTS]
    latest = max(r["date"] for r in RESULTS)
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for i, u in enumerate(urls):
        lastmod = latest if i == 0 else RESULTS[i - 1]["date"]
        out.append(f"  <url><loc>{e(u)}</loc><lastmod>{lastmod}</lastmod></url>")
    for r in RESULTS:
        pdf = citation_pdf_url(r)
        if r["slug"] in DISCOVERABILITY_SLUGS and pdf:
            out.append(f"  <url><loc>{e(pdf)}</loc><lastmod>{r['date']}</lastmod></url>")
    out.append(f"  <url><loc>{e(COLLECTION)}</loc><lastmod>{max((r['date'] for r in PUBLICATIONS), default=latest)}</lastmod></url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def public_json() -> str:
    public = {
        "author": SITE["author"],
        "orcid": f"https://orcid.org/{SITE['orcid']}",
        "about": SITE["about"],
        "ml_preprints": SITE.get("ml_preprints", []),
        "results": [dict(r, url=result_url(r), ai_statement=r.get("ai_statement", SITE["ai_statement"])) for r in RESULTS],
    }
    return json.dumps(public, indent=2, ensure_ascii=False) + "\n"


def outputs() -> dict[str, str]:
    files = {
        "index.html": render_index(),
        "publications/index.html": render_publications(),
        "results.json": public_json(),
        "llms.txt": render_llms(),
        "sitemap.xml": render_sitemap(),
        "robots.txt": render_robots(),
        ".nojekyll": "",
    }
    for r in RESULTS:
        files[f"results/{r['slug']}/index.html"] = render_result(r)
    return files


def main() -> None:
    for rel, text in outputs().items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(f"wrote {len(outputs())} files for {len(RESULTS)} results")


if __name__ == "__main__":
    main()
