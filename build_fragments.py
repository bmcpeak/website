#!/usr/bin/env python3
"""
Build the Fragments page and RSS feed from fragments.md.

    python3 build_fragments.py            # rebuild page + feed
    python3 build_fragments.py --x-url 12 # print the prefilled X post URL for fragment #12

Reads:   fragments.md     (the only file you edit)
Writes:  fragments.html   (the page; fragments are written straight into the HTML)
         fragments.xml    (RSS feed)

Uses only the Python standard library.
"""
import html
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

SITE = "https://mcpeak.ai"
PAGE = "fragments.html"
FEED = "fragments.xml"
ROOT = Path(__file__).resolve().parent
X_LIMIT = 280
X_URL_LENGTH = 23            # X counts every link as 23 characters (t.co shortening)


# ---------------------------------------------------------------------------
# Parsing fragments.md
# ---------------------------------------------------------------------------
def parse(source):
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)          # drop comments
    blocks = re.split(r"^## +", source, flags=re.M)[1:]              # one block per fragment
    frags, errors = [], []
    for block in blocks:
        lines = block.split("\n")
        head = lines[0].strip()
        if not head.isdigit():
            errors.append(f'"## {head}": the heading must be just a number, like "## 12"')
            continue
        frag = {"n": int(head), "date": None, "tags": []}
        i = 1
        while i < len(lines):                                        # metadata lines
            line = lines[i].strip()
            m = re.match(r"^(date|tags):\s*(.*)$", line, re.I)
            if m:
                key, val = m.group(1).lower(), m.group(2).strip()
                if key == "date":
                    frag["date"] = val
                else:
                    frag["tags"] = [t.strip() for t in val.split(",") if t.strip()]
            elif line:
                break
            i += 1
        frag["text"] = "\n".join(lines[i:]).strip()
        try:
            frag["date_obj"] = datetime.strptime(frag["date"] or "", "%Y-%m-%d")
        except ValueError:
            errors.append(f"#{frag['n']}: date must be YYYY-MM-DD (got {frag['date']!r})")
            continue
        if not frag["text"]:
            errors.append(f"#{frag['n']}: has no text")
            continue
        frags.append(frag)
    seen = set()
    for f in frags:
        if f["n"] in seen:
            errors.append(f"#{f['n']}: number used twice")
        seen.add(f["n"])
    return sorted(frags, key=lambda f: f["n"], reverse=True), errors


# ---------------------------------------------------------------------------
# Tiny Markdown subset -> HTML, and -> plain text (for X)
# ---------------------------------------------------------------------------
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
SAFE_URL = re.compile(r"^(https?://|mailto:|/|#|[\w.-]+\.(html|pdf|xml)\b)", re.I)


def inline_html(text):
    out = html.escape(text, quote=True)
    codes = []                                                         # protect `code` spans
    out = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes) - 1}\x00", out)

    def link(m):
        label, url = m.group(1), m.group(2)
        if not SAFE_URL.match(html.unescape(url)):
            return m.group(0)
        return f'<a href="{url}">{label}</a>'
    out = LINK.sub(link, out)
    out = re.sub(r'(?<![="/>\w])(https?://[^\s<]+[^\s<.,;:!?)\]])', r'<a href="\1">\1</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", out)
    return out


def to_html(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return "\n".join("<p>" + "<br>\n".join(inline_html(l) for l in p.split("\n")) + "</p>" for p in paras)


def to_plain(text):
    codes = []                                                         # protect `code` spans
    t = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes) - 1}\x00", text)
    t = LINK.sub(r"\1", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"\1", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], t)
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", t) if p.strip()]
    return "\n\n".join(paras)


def x_length(plain):
    """Approximate X character count: bare URLs count 23, plus a space and the link back."""
    body = re.sub(r"https?://\S+", "x" * X_URL_LENGTH, plain)
    return len(body) + 1 + X_URL_LENGTH


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
LINK_ICON = ('<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" '
             'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.07 0l3-3'
             'a5 5 0 0 0-7.07-7.07l-1.5 1.5"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5"/></svg>')

PAGE_TEMPLATE = """<!DOCTYPE html>
<!-- GENERATED by build_fragments.py from fragments.md. Do not edit by hand. -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fragments — McPeak.ai</title>
  <meta name="description" content="Short ideas from Brian McPeak on physics, ML, and alignment.">
  <link rel="alternate" type="application/rss+xml" title="Fragments — McPeak.ai" href="{feed}">
  <link rel="icon" href="favicon2.png" type="image/png">
  <style>
    body {{
      background-color: #eef7ef;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 18px;
      line-height: 1.6;
      max-width: 650px;
      margin: 0 auto;
      padding: 40px 20px;
      color: #333;
    }}
    nav {{ margin-bottom: 30px; padding-bottom: 12px; border-bottom: 1px solid #c8ddc9; }}
    nav a {{ margin-right: 20px; text-decoration: none; color: #2e5c31; font-weight: 600; }}
    nav a:hover {{ text-decoration: underline; }}
    nav a.current {{ color: #333; border-bottom: 2px solid #2e5c31; padding-bottom: 2px; }}
    .subscribe {{ color: #5b6e5c; font-size: 15px; margin: 24px 0 0; padding-top: 16px;
                  border-top: 1px solid #c8ddc9; }}
    .subscribe a {{ color: #2e5c31; }}
    .fragment {{
      padding: 18px 0;
      border-bottom: 1px solid #c8ddc9;
      scroll-margin-top: 16px;
    }}
    .fragment:last-of-type {{ border-bottom: none; }}
    .fragment:target {{ background: #fff; border-radius: 8px; padding: 18px 16px; margin: 0 -16px;
                        box-shadow: 0 0 0 1px #c8ddc9; }}
    .meta {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px;
             font-size: 14px; color: #6b7b6c; margin-bottom: 4px; }}
    .num {{ font-weight: 600; color: #2e5c31; }}
    .tag {{ font-size: 12px; line-height: 1.4; padding: 1px 8px; border-radius: 999px;
            background: #fff; border: 1px solid #c8ddc9; color: #2e5c31; }}
    .text p {{ margin: 0 0 10px; }}
    .text a {{ color: #2e5c31; }}
    .text code {{ font-size: 0.9em; background: #fff; padding: 1px 4px; border-radius: 4px; }}
    .actions {{ display: flex; gap: 16px; align-items: center; font-size: 14px; }}
    .actions a {{ color: #6b7b6c; text-decoration: none; display: inline-flex; align-items: center; gap: 4px; }}
    .actions a:hover {{ color: #2e5c31; text-decoration: underline; }}
    .copied {{ color: #2e5c31; font-size: 13px; }}
  </style>
</head>
<body>

<nav>
  <a href="index.html">Home</a>
  <a href="documents.html">Notes</a>
  <a href="fragments.html" class="current">Fragments</a>
</nav>

{articles}

<p class="subscribe">Subscribe via <a href="{feed}">RSS</a>.</p>

<script>
  // "Copy link" icons: copy the fragment's permanent link. Without JavaScript they still work
  // as normal links (the address bar then shows the permanent link).
  document.querySelectorAll("a.copy").forEach(function (a) {{
    a.addEventListener("click", function (e) {{
      if (!navigator.clipboard) return;
      e.preventDefault();
      navigator.clipboard.writeText(a.href).then(function () {{
        var note = a.parentNode.querySelector(".copied");
        note.textContent = "Link copied";
        setTimeout(function () {{ note.textContent = ""; }}, 1800);
      }}, function () {{ location.hash = a.hash; }});
    }});
  }});
</script>

</body>
</html>
"""

ARTICLE_TEMPLATE = """<article class="fragment" id="f{n}">
  <div class="meta">
    <a class="num" href="#f{n}" style="text-decoration:none">#{n}</a>
    <time datetime="{iso}">{nice_date}</time>
    {tags}
  </div>
  <div class="text">
{body}
  </div>
  <div class="actions">
    <a class="copy" href="{permalink}" title="Copy link to this fragment">{icon} link</a>
    <span class="copied" aria-live="polite"></span>
  </div>
</article>"""


def permalink(n):
    return f"{SITE}/{PAGE}#f{n}"


def x_intent_url(f):
    """Prefilled X post (text + permanent link). Not shown on the page; used via --x-url."""
    return ("https://x.com/intent/tweet?text=" + quote(to_plain(f["text"]), safe="")
            + "&url=" + quote(permalink(f["n"]), safe=""))


def nice_date(d):
    return f"{d:%b} {d.day}, {d.year}"


def build_page(frags):
    articles = []
    for f in frags:
        articles.append(ARTICLE_TEMPLATE.format(
            n=f["n"], iso=f["date"], nice_date=nice_date(f["date_obj"]),
            tags=" ".join(f'<span class="tag">{html.escape(t)}</span>' for t in f["tags"]),
            body=to_html(f["text"]), permalink=permalink(f["n"]), icon=LINK_ICON))
    body = "\n\n".join(articles) if articles else "<p>No fragments yet.</p>"
    return PAGE_TEMPLATE.format(articles=body, feed=FEED)


# ---------------------------------------------------------------------------
# RSS feed
# ---------------------------------------------------------------------------
def rfc822(d):
    return d.replace(hour=12, tzinfo=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")


def build_feed(frags):
    items = []
    for f in frags:
        plain = to_plain(f["text"]).replace("\n\n", " ")
        title = f"#{f['n']}: " + (plain[:70].rstrip() + "…" if len(plain) > 70 else plain)
        items.append(f"""  <item>
    <title>{html.escape(title)}</title>
    <link>{permalink(f['n'])}</link>
    <guid isPermaLink="true">{permalink(f['n'])}</guid>
    <pubDate>{rfc822(f['date_obj'])}</pubDate>
{''.join(f'    <category>{html.escape(t)}</category>{chr(10)}' for t in f['tags'])}    <description>{html.escape(to_html(f['text']))}</description>
  </item>""")
    last = rfc822(max(f["date_obj"] for f in frags)) if frags else rfc822(datetime(2026, 1, 1))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- GENERATED by build_fragments.py from fragments.md. Do not edit by hand. -->
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>Fragments — Brian McPeak</title>
  <link>{SITE}/{PAGE}</link>
  <atom:link href="{SITE}/{FEED}" rel="self" type="application/rss+xml"/>
  <description>Short ideas on physics, ML, and alignment.</description>
  <language>en</language>
  <lastBuildDate>{last}</lastBuildDate>
{chr(10).join(items)}
</channel>
</rss>
"""


# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--x-url":                # print the X intent URL only
        frags, _ = parse((ROOT / "fragments.md").read_text(encoding="utf-8"))
        match = [f for f in frags if f["n"] == int(sys.argv[2])]
        if not match:
            sys.exit(f"No fragment #{sys.argv[2]}")
        n = x_length(to_plain(match[0]["text"]))
        print(f"{n}/{X_LIMIT} chars on X" + ("  TOO LONG" if n > X_LIMIT else ""), file=sys.stderr)
        print(x_intent_url(match[0]))
        return
    frags, errors = parse((ROOT / "fragments.md").read_text(encoding="utf-8"))
    if errors:
        print("Problems in fragments.md — nothing was written:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    (ROOT / PAGE).write_text(build_page(frags), encoding="utf-8")
    (ROOT / FEED).write_text(build_feed(frags), encoding="utf-8")
    print(f"Built {PAGE} and {FEED} with {len(frags)} fragment(s).")
    for f in frags:
        n = x_length(to_plain(f["text"]))
        flag = f"  <-- TOO LONG for one X post ({n} > {X_LIMIT})" if n > X_LIMIT else ""
        print(f"  #{f['n']:<4} {f['date']}  {n:>3}/{X_LIMIT} chars on X{flag}")
    numbers = sorted(f["n"] for f in frags)
    if numbers and numbers != list(range(numbers[0], numbers[-1] + 1)):
        print("  note: fragment numbers have gaps:", numbers)
    print(f"Next free number: {numbers[-1] + 1 if numbers else 1}")


if __name__ == "__main__":
    main()
