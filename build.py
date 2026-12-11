#!/usr/bin/env python3
"""Build the reading library.

Reads site.json and every books/<slug>/book.json, and writes index.html and
books/<slug>/index.html. Needs Python 3 and pandoc. Run it from anywhere:

    python3 build.py
"""
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))

MOTIFS = {
    "segments": '<path d="M2 14h5M9.5 14h5M17 14h5M24.5 14h1.5"/>',
    "relay": '<path d="M14 3v22"/><g fill="currentColor" stroke="none"><circle cx="14" cy="3" r="2"/><circle cx="14" cy="8.5" r="2"/><circle cx="14" cy="14" r="2"/><circle cx="14" cy="19.5" r="2"/><circle cx="14" cy="25" r="2"/></g>',
    "loop": '<path d="M20.4 5.2A11 11 0 1 0 25 14"/><path d="M25 14l-3.2-2.6M25 14l2.4-3.3"/>',
    "weave": '<path d="M5 9h18M5 14h18M5 19h18M9 5v18M14 5v18M19 5v18"/>',
    "gate": '<path d="M6 25V13a8 8 0 0 1 16 0v12M3 25h22M14 5v20"/>',
    "circle": '<g fill="currentColor" stroke="none">' + "".join(
        f'<circle cx="{14 + 10 * __import__("math").cos(i * 0.5236):.1f}" cy="{14 + 10 * __import__("math").sin(i * 0.5236):.1f}" r="1.4"/>'
        for i in range(12)) + "</g>",
    "none": "",
}


def esc(s):
    return html.escape(str(s), quote=True)


def typo(s):
    """Escape, with typographic apostrophes."""
    return esc(str(s).replace("'", "’"))


def inline(s):
    """Escape, then turn *text* into italics."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", typo(s))


def pandoc(md, shift=0):
    cmd = ["pandoc", "-f", "markdown+smart", "-t", "html5", "--no-highlight"]
    if shift:
        cmd.append(f"--shift-heading-level-by={shift}")
    return subprocess.run(cmd, input=md, capture_output=True, text=True, check=True).stdout


def runtime(sec):
    return f"{sec // 60}:{sec % 60:02d}"


def minutes(sec):
    n = max(1, round(sec / 60))
    return f"{n} min"


def companion(md):
    """Split a companion abstract into (kicker, standfirst html, body html)."""
    head, _, body = md.partition("\n---\n")
    paras = [p.strip() for p in head.strip().split("\n\n") if p.strip()]
    h1 = paras[0].lstrip("# ").strip() if paras else ""
    kicker = h1.rsplit(": ", 1)[-1]
    # paras[1] is the citation and paras[2] the byline; the page already shows both.
    standfirst = pandoc("\n\n".join(paras[3:])) if len(paras) > 3 else ""
    body = re.sub(r"(?m)^---\s*$", "", body)
    body = re.sub(r"(?m)^##\s+Notes\s*$", "", body)
    out = pandoc(body, shift=1)
    notes = re.search(r'<section id="footnotes".*?</section>', out, flags=re.S)
    if notes:
        out = out.replace(notes.group(0), "")
        block = re.sub(r"<hr\s*/?>", "", notes.group(0), count=1)
        block = block.replace("<ol>", '<h3 id="notes">Notes</h3>\n<ol>', 1)
        bib = re.search(r'<h3[^>]*id="bibliography"', out)
        out = out[:bib.start()] + block + "\n" + out[bib.start():] if bib else out + block
    out = out.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return kicker, standfirst, out


def page(title, description, root, body, image=""):
    base = SITE["base_url"].rstrip("/") + "/"
    og_image = f'\n<meta property="og:image" content="{esc(base + image)}">' if image else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">{og_image}
<script>try{{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="stylesheet" href="{root}styles.css">
</head>
<body>
{body}
<footer class="site-foot">
  <p>{typo(SITE["byline"])}</p>
  <button type="button" class="theme-toggle" aria-label="Switch between light and dark">Light / dark</button>
</footer>
<script src="{root}script.js"></script>
</body>
</html>
"""


def spine(b):
    s = b["spine"]
    motif = MOTIFS.get(s.get("motif", "none"), "")
    svg = f'<svg class="motif" viewBox="0 0 28 28" aria-hidden="true">{motif}</svg>' if motif else ""
    style = f'--c:{s["color"]};--ink:{s["ink"]};--h:{s["height"]};--w:{s["width"]}'
    return f"""      <li>
        <a class="spine" href="books/{b["slug"]}/" style="{esc(style)}" data-title="{typo(b["title"])}" data-author="{typo(b["author"])}" data-thesis="{typo(b["thesis"])}" data-meta="{esc(b["course"])} · {minutes(b["runtime_seconds"])} video">
          {svg}
          <span class="spine-title">{typo(s.get("title", b["title"]))}</span>
          <span class="spine-author">{typo(b["spine_author"])}</span>
        </a>
      </li>"""


def home(books):
    courses = []
    for b in books:
        if b["course"] not in [c[0] for c in courses]:
            courses.append((b["course"], b["course_name"], b["term"]))
    shelves, lists = [], []
    for code, name, term in courses:
        group = [b for b in books if b["course"] == code]
        label = f"{esc(code)} · {typo(name)} · {esc(term)}"
        shelves.append(f"""  <section class="case" aria-label="{label}">
    <ol class="shelf">
{chr(10).join(spine(b) for b in group)}
    </ol>
    <p class="plate">{label}</p>
  </section>""")
        rows = "\n".join(f"""      <li>
        <a href="books/{b["slug"]}/">
          <span class="cat-title">{typo(b["title"])}</span>
          <span class="cat-author">{typo(b["author"])}</span>
          <span class="cat-thesis">{typo(b["thesis"])}</span>
          <span class="cat-meta">{minutes(b["runtime_seconds"])} video · written abstract</span>
        </a>
      </li>""" for b in group)
        lists.append(f"""    <h3>{label}</h3>
    <ol class="cat-list">
{rows}
    </ol>""")
    body = f"""<header class="masthead">
  <h1>{typo(SITE["title"])}</h1>
  <p class="byline">{typo(SITE["byline"])}</p>
  <p class="intro">{typo(SITE["intro"])}</p>
</header>
<main>
{chr(10).join(shelves)}
  <aside class="card" aria-live="polite" hidden>
    <p class="card-meta"></p>
    <p class="card-title"></p>
    <p class="card-author"></p>
    <p class="card-thesis"></p>
  </aside>
  <section class="catalogue">
    <h2>Catalogue</h2>
{chr(10).join(lists)}
  </section>
</main>"""
    return page(SITE["title"], SITE["intro"], "", body)


def book_page(b, prev, nxt):
    d = ROOT / "books" / b["slug"]
    kicker, standfirst, article = companion((d / "companion.md").read_text(encoding="utf-8"))
    transcript = pandoc((d / "transcript.md").read_text(encoding="utf-8"), shift=2)
    sub = f'\n    <p class="subtitle">{typo(b["subtitle"])}</p>' if b.get("subtitle") else ""

    def nav(x, rel, word):
        if not x:
            return "<span></span>"
        return f'<a rel="{rel}" class="{rel}" href="../{x["slug"]}/"><span>{word}</span>{typo(x["title"])}</a>'

    body = f"""<nav class="crumb"><a href="../../">← {typo(SITE["title"])}</a></nav>
<main class="book">
  <header class="book-head">
    <p class="eyebrow">{esc(b["course"])} · {typo(b["course_name"])} · {esc(b["term"])}</p>
    <h1>{typo(b["title"])}</h1>{sub}
    <p class="author">{typo(b["author"])}</p>
  </header>

  <figure class="video">
    <video controls preload="none" playsinline poster="{esc(b["poster"])}">
      <source src="{esc(b["video"])}" type="video/mp4">
      <a href="{esc(b["video"])}">Download the video</a>
    </video>
    <figcaption>Video abstract · {runtime(b["runtime_seconds"])} · music only; all of the text is on screen</figcaption>
  </figure>

  <article class="abstract">
    <p class="eyebrow">Companion abstract</p>
    <h2>{typo(kicker)}</h2>
    <div class="standfirst">{standfirst}</div>
{article}
  </article>

  <section class="cite">
    <h2>The book</h2>
    <p class="hang">{inline(b["citation"])}</p>
  </section>

  <details class="transcript">
    <summary>Text of the video</summary>
    <p class="note">The video has no narration. This is the text that appears on screen, in order.</p>
{transcript}
  </details>

  <nav class="pager" aria-label="More books">
    {nav(prev, "prev", "Previous")}
    {nav(nxt, "next", "Next")}
  </nav>
</main>"""
    title = f'{b["title"]} · {SITE["title"]}'
    return page(title, b["thesis"], "../../", body, image=f'books/{b["slug"]}/{b["poster"]}')


def main():
    books = []
    for f in sorted((ROOT / "books").glob("*/book.json")):
        b = json.loads(f.read_text(encoding="utf-8"))
        b["slug"] = f.parent.name
        books.append(b)
    books.sort(key=lambda b: b["order"])
    (ROOT / "index.html").write_text(home(books), encoding="utf-8")
    for i, b in enumerate(books):
        prev = books[i - 1] if i > 0 else None
        nxt = books[i + 1] if i < len(books) - 1 else None
        (ROOT / "books" / b["slug"] / "index.html").write_text(book_page(b, prev, nxt), encoding="utf-8")
        print("built", b["slug"])
    print(f"{len(books)} books")


if __name__ == "__main__":
    main()
