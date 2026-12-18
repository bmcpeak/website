#!/usr/bin/env python3
"""
Build the research log (unlisted: not in the site menu, but public to anyone with a link).

    python3 build_log.py

Reads:   log/<N>/entry.md        one folder per entry (N = entry number), plots sit next to it
Writes:  log/<N>/index.html      that entry's own page   -> https://mcpeak.ai/log/<N>/
         log/index.html          the running log (all entries, newest first, grouped list on top)
                                                          -> https://mcpeak.ai/log/

entry.md looks like:

    ---
    title: Saddle-to-saddle at large init (mixed mod arithmetic)
    date: 2026-12-16
    status: promising          # one of: promising, dead end, confusing, done, in progress
    thread: saddle-to-saddle   # optional; groups related entries in the list on the log page
    follows: 3                 # optional; entry number(s) this builds on, e.g. "3, 5"
    ai: mostly                 # optional; "mostly" (mostly AI-written) or "partly" (AI-assisted)
    ---

    ## Question
    ...

Supported in the body: ## / ### headings, paragraphs (blank line between), "- " and "1. " lists,
```code blocks```, `code`, **bold**, *italic*, [text](url), bare https:// links,
images on their own line as ![caption](plot.png) (the caption is shown under the plot),
"| a | b |" tables, nested lists (indent sub-items), <!-- hidden notes -->,
a collapsed section: a line "<details> Button text", the content, then a line "</details>",
math with $...$ and $$...$$ (rendered by KaTeX), and "#3" auto-links to entry 3.

Uses only the Python standard library.
"""
import html
import re
import sys
from datetime import datetime
from pathlib import Path

SITE = "https://mcpeak.ai"
ROOT = Path(__file__).resolve().parent
LOG = ROOT / "log"
STATUSES = ["in progress", "promising", "confusing", "dead end", "done"]
AI_LABELS = {"mostly": "mostly AI-written", "partly": "AI-assisted", "none": "human-written"}   # the optional "ai:" line
BIG_FILE = 1_500_000          # warn about plots bigger than this (bytes): they slow the page down
KATEX = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9"


# ---------------------------------------------------------------------------
# Reading entries
# ---------------------------------------------------------------------------
def parse_entry(folder):
    n = int(folder.name)
    text = (folder / "entry.md").read_text(encoding="utf-8")
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", text, re.S)
    if not m:
        return None, [f"#{n}: entry.md must start with a --- block (title, date, status) ending in ---"]
    meta = {}
    for line in m.group(1).splitlines():
        line = re.sub(r"\s+#\s.*$", "", line).strip()                  # drop "# comments"
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    e = {"n": n, "folder": folder, "body": m.group(2).strip(),
         "title": meta.get("title", ""), "date": meta.get("date", ""),
         "status": meta.get("status", "").lower(), "thread": meta.get("thread", ""),
         "follows": [int(x) for x in re.findall(r"\d+", meta.get("follows", ""))],
         "ai": meta.get("ai", "").lower()}
    errors = []
    if not e["title"]:
        errors.append(f"#{n}: missing title")
    try:
        e["date_obj"] = datetime.strptime(e["date"], "%Y-%m-%d")
    except ValueError:
        errors.append(f"#{n}: date must be YYYY-MM-DD (got {e['date']!r})")
    if e["ai"] and e["ai"] not in AI_LABELS:
        errors.append(f"#{n}: ai must be one of {', '.join(AI_LABELS)} or left out (got {e['ai']!r})")
    if e["status"] not in STATUSES:
        errors.append(f"#{n}: status must be one of {', '.join(STATUSES)} (got {e['status']!r})")
    return e, errors


def load():
    entries, errors = [], []
    if not LOG.is_dir():
        return entries, errors
    for folder in sorted(LOG.iterdir()):
        if folder.is_dir() and folder.name.isdigit():
            if not (folder / "entry.md").exists():
                errors.append(f"log/{folder.name}/: no entry.md")
                continue
            e, errs = parse_entry(folder)
            errors += errs
            if e and not errs:
                entries.append(e)
    nums = {e["n"] for e in entries}
    for e in entries:
        for f in e["follows"]:
            if f not in nums:
                errors.append(f"#{e['n']}: follows #{f}, which doesn't exist")
    return sorted(entries, key=lambda e: e["n"], reverse=True), errors


# ---------------------------------------------------------------------------
# Small Markdown -> HTML.  `link_base` is prepended to relative links/images, and `ref`
# turns an entry number into a URL; both differ between an entry page and the log page.
# ---------------------------------------------------------------------------
def is_relative(url):
    return not re.match(r"^([a-z]+:|/|#)", url, re.I)


def inline(text, link_base, ref):
    keep = []

    def stash(s):
        keep.append(s)
        return f"\x00{len(keep) - 1}\x00"
    t = re.sub(r"`([^`]+)`", lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"), text)
    t = re.sub(r"\$([^$\n]+)\$", lambda m: stash(html.escape(m.group(0))), t)       # inline math
    t = html.escape(t, quote=True)

    def link(m):
        label, url = m.group(1), html.unescape(m.group(2))
        if re.match(r"^(javascript|data):", url, re.I):
            return m.group(0)
        if is_relative(url):
            url = link_base + url
        return stash(f'<a href="{html.escape(url, quote=True)}">{label}</a>')
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)
    t = re.sub(r"(?<![\w/])(https?://[^\s<]+[^\s<.,;:!?)\]])",
               lambda m: stash(f'<a href="{m.group(1)}">{m.group(1)}</a>'), t)
    t = re.sub(r"(?<![\w&])#(\d+)\b", lambda m: stash(f'<a href="{ref(int(m.group(1)))}">#{m.group(1)}</a>'), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", t)
    while "\x00" in t:
        t = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], t)
    return t


LIST_ITEM = re.compile(r"^([-*]|\d+\.)\s+")
TABLE_SEP = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def table_cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def starts_block(lines, k):
    s = lines[k].strip()
    return (s.startswith("```") or s.startswith("<details>") or s.startswith("$$") or bool(re.match(r"^#{2,4}\s", s))
            or bool(re.match(r"^!\[[^\]]*\]\([^)\s]+\)$", s)) or bool(LIST_ITEM.match(s))
            or (s.startswith("|") and k + 1 < len(lines) and bool(TABLE_SEP.match(lines[k + 1].strip()))))


def blocks_html(lines, link_base, ref):
    """Turn a list of lines (already dedented to this block's level) into HTML."""
    out, i = [], 0
    il = lambda t: inline(t, link_base, ref)
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
        elif m := re.match(r"^<details>\s*(.*)$", s):                    # collapsible section
            summ = m.group(1) or "Details"
            inner = []
            i += 1
            while i < len(lines) and lines[i].strip() != "</details>":
                inner.append(lines[i])
                i += 1
            i += 1
            out.append(f"<details><summary>{il(summ)}</summary>\n{blocks_html(inner, link_base, ref)}\n</details>")
        elif s.startswith("```"):                                        # code block
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
        elif s.startswith("$$"):                                         # display math
            block = [s]
            while not (len(" ".join(block)) > 2 and " ".join(block).rstrip().endswith("$$")) and i + 1 < len(lines):
                i += 1
                block.append(lines[i].strip())
            i += 1
            out.append('<div class="math">' + html.escape("\n".join(block)) + "</div>")
        elif m := re.match(r"^(#{2,4})\s+(.*)$", s):                     # heading
            level = len(m.group(1)) + 1
            out.append(f"<h{level}>{il(m.group(2))}</h{level}>")
            i += 1
        elif m := re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", s):           # figure
            cap, src = m.group(1), m.group(2)
            if is_relative(src):
                src = link_base + src
            src = html.escape(src, quote=True)
            fig = f'<figure><a href="{src}"><img src="{src}" alt="{html.escape(cap, quote=True)}" loading="lazy"></a>'
            if cap:
                fig += f"<figcaption>{il(cap)}</figcaption>"
            out.append(fig + "</figure>")
            i += 1
        elif s.startswith("|") and i + 1 < len(lines) and TABLE_SEP.match(lines[i + 1].strip()):   # table
            head = table_cells(s)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(table_cells(lines[i]))
                i += 1
            t = '<div class="table"><table><thead><tr>' + "".join(f"<th>{il(c)}</th>" for c in head) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{il(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(t + "</tbody></table></div>")
        elif LIST_ITEM.match(s):                                         # list (items may nest)
            base = indent_of(lines[i])
            ordered = bool(re.match(r"^\d+\.", s))
            items = []
            while i < len(lines):
                line = lines[i]
                if line.strip() and indent_of(line) == base and LIST_ITEM.match(line.strip()):
                    first = LIST_ITEM.sub("", line.strip())
                    body = [first]
                    i += 1
                    while i < len(lines):                                # the item's own lines
                        nxt = lines[i]
                        if not nxt.strip():
                            k = i
                            while k < len(lines) and not lines[k].strip():
                                k += 1
                            if k < len(lines) and indent_of(lines[k]) > base:
                                body += [""] * (k - i)
                                i = k
                                continue
                            break
                        if indent_of(nxt) <= base:
                            break
                        body.append(nxt)
                        i += 1
                    rest = [l for l in body[1:] if l.strip()]
                    cut = min((indent_of(l) for l in rest), default=0)
                    items.append([body[0]] + [l[cut:] for l in body[1:]])
                elif not line.strip():
                    k = i
                    while k < len(lines) and not lines[k].strip():
                        k += 1
                    if k < len(lines) and indent_of(lines[k]) == base and LIST_ITEM.match(lines[k].strip()):
                        i = k
                        continue
                    break
                else:
                    break
            tag = "ol" if ordered else "ul"
            lis = []
            for item in items:
                inner = blocks_html(item, link_base, ref)
                if inner.startswith("<p>"):                              # tight list: no <p> on first line
                    end = inner.index("</p>")
                    inner = inner[3:end] + inner[end + 4:]
                lis.append(f"<li>{inner}</li>")
            out.append(f"<{tag}>" + "".join(lis) + f"</{tag}>")
        else:                                                            # paragraph
            para = []
            while i < len(lines) and lines[i].strip() and not (para and starts_block(lines, i)):
                para.append(lines[i].strip())
                i += 1
            out.append("<p>" + il(" ".join(para)) + "</p>")
    return "\n".join(out)


def body_html(md, link_base, ref):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)                       # private notes/TODOs: never shown
    return blocks_html(md.expandtabs(4).split("\n"), link_base, ref)


def first_image(e):
    m = re.search(r"^!\[[^\]]*\]\(([^)\s]+)\)\s*$", e["body"], re.M)
    if m and is_relative(m.group(1)):
        return f"{SITE}/log/{e['n']}/{m.group(1)}"
    return None


def summary(e):
    """Plain-text gist for link previews: the Question section, else the first paragraph."""
    body = re.sub(r"<!--.*?-->", "", e["body"], flags=re.S)
    m = re.search(r"^##\s+Question\s*\n+(.*?)(?=\n\s*\n|\n##|\Z)", body, re.S | re.M)
    text = m.group(1) if m else next((p for p in re.split(r"\n\s*\n", body) if not p.startswith("#")), "")
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*`]", "", " ".join(text.split()))
    return text[:280]


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
STYLE = """
    body { background-color: #eef7ef; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
           font-size: 18px; line-height: 1.6; max-width: 720px; margin: 0 auto; padding: 40px 20px; color: #333; }
    nav { margin-bottom: 30px; padding-bottom: 12px; border-bottom: 1px solid #c8ddc9; }
    nav a { margin-right: 20px; text-decoration: none; color: #2e5c31; font-weight: 600; }
    nav a:hover { text-decoration: underline; }
    a { color: #2e5c31; }
    h1 { font-size: 30px; line-height: 1.25; margin: 0 0 8px; }
    .intro { color: #5b6e5c; font-size: 16px; margin: 0 0 24px; }
    .back { font-size: 15px; margin: 0 0 18px; }
    .back a { text-decoration: none; }
    .meta { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; font-size: 14px; color: #6b7b6c; margin: 0 0 6px; }
    .num { font-weight: 600; color: #2e5c31; }
    .status { font-size: 12px; line-height: 1.4; padding: 1px 9px; border-radius: 999px; border: 1px solid; font-weight: 600; }
    .s-promising { color: #2e6b33; background: #e1f3e2; border-color: #a9d4ac; }
    .s-done { color: #1f4f7a; background: #e3eef8; border-color: #a9c6e2; }
    .s-confusing { color: #85570b; background: #fbf0dc; border-color: #e6c88f; }
    .s-dead-end { color: #6b6b6b; background: #eeeeee; border-color: #cccccc; }
    .s-in-progress { color: #5b3f86; background: #efe8f8; border-color: #c9b6e4; }
    .thread a { color: #6b7b6c; }
    .ai { font-size: 12px; line-height: 1.4; padding: 1px 9px; border-radius: 999px; border: 1px dashed #a9b8aa; color: #5b6e5c; }
    .follows { font-size: 15px; color: #5b6e5c; margin: 0 0 10px; }
    .entry h2.title { font-size: 24px; line-height: 1.3; margin: 0 0 6px; }
    .entry h2.title a { color: #333; text-decoration: none; }
    .entry h2.title a:hover { text-decoration: underline; }
    .entry h3 { font-size: 17px; text-transform: uppercase; letter-spacing: 0.05em; color: #2e5c31; margin: 22px 0 6px; }
    .entry h4, .entry h5 { font-size: 17px; margin: 16px 0 4px; }
    .entry p { margin: 0 0 12px; }
    .entry ul, .entry ol { margin: 0 0 12px; padding-left: 24px; }
    .entry li { margin: 2px 0; }
    code { font-size: 0.88em; background: #fff; padding: 1px 4px; border-radius: 4px; }
    pre { background: #fff; border: 1px solid #c8ddc9; border-radius: 8px; padding: 12px 14px; overflow-x: auto; font-size: 14px; line-height: 1.45; }
    pre code { background: none; padding: 0; }
    figure { margin: 16px 0 18px; }
    figure img { display: block; max-width: 100%; height: auto; margin: 0 auto; background: #fff; border-radius: 6px; border: 1px solid #c8ddc9; }
    figcaption { font-size: 15px; color: #5b6e5c; margin-top: 6px; text-align: center; }
    .math { overflow-x: auto; margin: 0 0 12px; }
    details { background: #fff; border: 1px solid #c8ddc9; border-radius: 8px; padding: 10px 16px; margin: 18px 0; }
    details > summary { cursor: pointer; font-weight: 600; color: #2e5c31; }
    details[open] > summary { margin-bottom: 8px; }
    .table { overflow-x: auto; margin: 8px 0 14px; }
    table { border-collapse: collapse; font-size: 15px; background: #fff; }
    th, td { border: 1px solid #c8ddc9; padding: 4px 10px; text-align: left; }
    th { background: #f4faf4; font-weight: 600; }
    .entry li > ul, .entry li > ol { margin: 2px 0 4px; }
    .entry li > p, .entry li > figure, .entry li > .table { margin-top: 6px; }
    .permalink { font-size: 14px; color: #6b7b6c; }
    .entry { scroll-margin-top: 16px; }
    .entries .entry { background: #fff; border: 1px solid #c8ddc9; border-radius: 10px; padding: 22px 26px 18px;
                      margin: 0 0 40px; box-shadow: 0 1px 3px rgba(46, 92, 49, 0.06); }
    .entries .entry figure img, .entries .entry pre, .entries .entry details { border-color: #dde9dd; }
    .entries .entry code { background: #f1f6f1; }
    .clip { position: relative; }
    .clip.clamped { max-height: 340px; overflow: hidden; }
    .clip.clamped::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 90px;
                           background: linear-gradient(rgba(255, 255, 255, 0), #fff); pointer-events: none; }
    .more { display: none; font: inherit; font-size: 15px; font-weight: 600; color: #2e5c31; background: #f4faf4;
            border: 1px solid #c8ddc9; border-radius: 999px; padding: 4px 16px; cursor: pointer; margin: 6px 0 12px; }
    .more:hover { background: #e8f5e9; }
    .clip.long + .more { display: inline-block; }
    .entry-foot { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .toc { background: #fff; border: 1px solid #c8ddc9; border-radius: 8px; padding: 14px 18px; margin: 0 0 36px; font-size: 16px; }
    .toc h2 { font-size: 13px; text-transform: uppercase; letter-spacing: 0.06em; color: #6b7b6c; margin: 10px 0 4px; }
    .toc h2:first-child { margin-top: 0; }
    .toc ul { list-style: none; padding: 0; margin: 0; }
    .toc li { display: flex; gap: 8px; align-items: baseline; margin: 3px 0; }
    .toc li .n { color: #6b7b6c; font-size: 14px; min-width: 28px; }
    .toc li .status { margin-left: auto; white-space: nowrap; }
    .pager { display: flex; justify-content: space-between; gap: 16px; font-size: 15px; margin-top: 28px; padding-top: 16px; border-top: 1px solid #c8ddc9; }
    .empty { color: #5b6e5c; }
"""

PAGE = """<!DOCTYPE html>
<!-- GENERATED by build_log.py from log/*/entry.md. Do not edit by hand. -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{url}">{og_image}
  <link rel="icon" href="{up}favicon2.png" type="image/png">
  <link rel="stylesheet" href="{katex}/katex.min.css">
  <script defer src="{katex}/katex.min.js"></script>
  <script defer src="{katex}/contrib/auto-render.min.js"
    onload="renderMathInElement(document.body, {{delimiters: [{{left: '$$', right: '$$', display: true}}, {{left: '$', right: '$', display: false}}], throwOnError: false}})"></script>
  <style>{style}</style>
</head>
<body>

<nav>
  <a href="{up}index.html">Home</a>
  <a href="{up}documents.html">Notes</a>
  <a href="{up}fragments.html">Fragments</a>
</nav>

{content}

</body>
</html>
"""


def slug(s):
    return re.sub(r"[^a-z]+", "-", s.lower()).strip("-")


def fmt_date(e):
    return e["date_obj"].strftime("%b %-d, %Y")


def meta_line(e, thread_href):
    parts = [f'<span class="num">#{e["n"]}</span>', f"<span>{fmt_date(e)}</span>",
             f'<span class="status s-{slug(e["status"])}">{html.escape(e["status"])}</span>']
    if e["ai"]:
        tip = {"mostly": "Most of the text of this entry was written by AI (Claude).",
               "partly": "The text of this entry was written with help from AI (Claude).",
               "none": "The text of this entry was written by me, without AI."}[e["ai"]]
        parts.append(f'<span class="ai" title="{tip}">{AI_LABELS[e["ai"]]}</span>')
    if e["thread"]:
        parts.append(f'<span class="thread">thread: <a href="{thread_href}">{html.escape(e["thread"])}</a></span>')
    return '<div class="meta">' + " ".join(parts) + "</div>"


def follows_line(e, by_n, ref):
    if not e["follows"]:
        return ""
    links = ", ".join(f'<a href="{ref(f)}">#{f} {html.escape(by_n[f]["title"])}</a>' for f in e["follows"])
    return f'<p class="follows">Follows up {links}</p>'


def entry_page(e, entries, by_n):
    ref = lambda k: f"../{k}/"
    newer = next((x for x in reversed(entries) if x["n"] > e["n"]), None)
    older = next((x for x in entries if x["n"] < e["n"]), None)
    pager = '<div class="pager"><span>'
    pager += f'<a href="../{older["n"]}/">&larr; #{older["n"]} {html.escape(older["title"])}</a>' if older else ""
    pager += "</span><span>"
    pager += f'<a href="../{newer["n"]}/">#{newer["n"]} {html.escape(newer["title"])} &rarr;</a>' if newer else ""
    pager += "</span></div>"
    thread_href = f"../#thread-{slug(e['thread'])}"
    content = (f'<p class="back"><a href="../">&larr; Research log (all entries)</a></p>\n'
               f'<article class="entry" style="border:none;padding-top:0">\n'
               f'{meta_line(e, thread_href)}\n<h1>{html.escape(e["title"])}</h1>\n'
               f'{follows_line(e, by_n, ref)}\n{body_html(e["body"], "", ref)}\n</article>\n{pager}')
    img = first_image(e)
    return PAGE.format(title=html.escape(f"#{e['n']}: {e['title']} — Research log"), desc=html.escape(summary(e)),
                       url=f"{SITE}/log/{e['n']}/", up="../../", katex=KATEX, style=STYLE, content=content,
                       og_image=f'\n  <meta property="og:image" content="{img}">' if img else "")


# "Show more" on the log index: each entry is cut to ~340px with a fade until clicked.
# Without JavaScript nothing is clamped, so every entry is shown in full.
CLAMP_JS = """<script>
(function () {
  var LIMIT = 340, clips = document.querySelectorAll(".entries .clip");
  function measure() {
    clips.forEach(function (c) {
      if (c.dataset.open) return;
      c.classList.remove("clamped");
      var long = c.scrollHeight > LIMIT + 120;   // don't clamp an entry that's only a little over
      c.classList.toggle("long", long);
      c.classList.toggle("clamped", long);
    });
  }
  clips.forEach(function (c) {
    var btn = c.nextElementSibling;
    btn.addEventListener("click", function () {
      var open = !c.dataset.open;
      if (open) c.dataset.open = "1"; else delete c.dataset.open;
      c.classList.toggle("clamped", !open);
      btn.textContent = open ? "Show less" : "Show more";
      btn.setAttribute("aria-expanded", open);
      if (!open) c.closest(".entry").scrollIntoView({block: "start"});
    });
  });
  measure();
  window.addEventListener("load", measure);   // again once images and math have rendered
  setTimeout(measure, 1500);
  // Following a link to #eN opens that entry in full.
  function openHash() {
    var t = location.hash && document.querySelector(location.hash + " .clip");
    if (t && !t.dataset.open && t.classList.contains("long")) t.nextElementSibling.click();
  }
  window.addEventListener("hashchange", openHash);
  window.addEventListener("load", openHash);
})();
</script>"""


def index_page(entries, by_n):
    ref = lambda k: f"#e{k}"
    if not entries:
        body = '<p class="empty">No entries yet.</p>'
    else:
        groups = {}
        for e in entries:
            groups.setdefault(e["thread"] or "", []).append(e)
        toc = '<div class="toc">'
        for thread in sorted(groups, key=lambda t: (t == "", -max(x["n"] for x in groups[t]))):
            name = thread or "Other"
            toc += f'<h2 id="thread-{slug(thread) or "other"}">{html.escape(name)}</h2><ul>'
            for e in groups[thread]:
                toc += (f'<li><span class="n">#{e["n"]}</span><a href="#e{e["n"]}">{html.escape(e["title"])}</a>'
                        f'<span class="status s-{slug(e["status"])}">{html.escape(e["status"])}</span></li>')
            toc += "</ul>"
        toc += "</div>"
        arts = []
        for e in entries:
            arts.append(f'<article class="entry" id="e{e["n"]}">\n{meta_line(e, "#thread-" + slug(e["thread"]))}\n'
                        f'<h2 class="title"><a href="{e["n"]}/">{html.escape(e["title"])}</a></h2>\n'
                        f'{follows_line(e, by_n, ref)}\n<div class="clip">\n{body_html(e["body"], str(e["n"]) + "/", ref)}\n</div>\n'
                        f'<button class="more" type="button" aria-expanded="false">Show more</button>\n'
                        f'<p class="entry-foot"><a class="permalink" href="{e["n"]}/">Permanent link to #{e["n"]}</a></p>\n</article>')
        body = toc + '\n<div class="entries">\n' + "\n".join(arts) + "\n</div>\n" + CLAMP_JS
    content = ('<h1>Research log</h1>\n<p class="intro">A running log of experiments from my Iliad fellowship '
               'on AI safety and alignment. Newest first; each entry has its own permanent link.</p>\n' + body)
    return PAGE.format(title="Research log — Brian McPeak", desc="A running log of experiments on AI safety and alignment.",
                       url=f"{SITE}/log/", up="../", katex=KATEX, style=STYLE, content=content, og_image="")


def main():
    entries, errors = load()
    if errors:
        print("Problems found (nothing was written):")
        for err in errors:
            print("  - " + err)
        sys.exit(1)
    by_n = {e["n"]: e for e in entries}
    LOG.mkdir(exist_ok=True)
    for e in entries:
        (e["folder"] / "index.html").write_text(entry_page(e, entries, by_n), encoding="utf-8")
        for f in e["folder"].iterdir():
            if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"} and f.stat().st_size > BIG_FILE:
                print(f"  note: log/{e['n']}/{f.name} is {f.stat().st_size / 1e6:.1f} MB; consider shrinking it")
        for src in re.findall(r"^!\[[^\]]*\]\(([^)\s]+)\)\s*$", e["body"], re.M):
            if is_relative(src) and not (e["folder"] / src).exists():
                print(f"  WARNING: #{e['n']} shows {src}, but log/{e['n']}/{src} doesn't exist")
    (LOG / "index.html").write_text(index_page(entries, by_n), encoding="utf-8")
    print(f"Built log/index.html with {len(entries)} entr{'y' if len(entries) == 1 else 'ies'}.")
    for e in entries:
        print(f"  #{e['n']:<4} {e['date']}  {e['status']:<12} {SITE}/log/{e['n']}/  {e['title']}")
    print(f"Next free number: {max(by_n, default=0) + 1}")


if __name__ == "__main__":
    main()
