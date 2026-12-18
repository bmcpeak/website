# mcpeak.ai — personal website

Static site (plain HTML/CSS, a little JS) served by GitHub Pages from the `main` branch.
Custom domain in `CNAME` (mcpeak.ai). **Pushing to `main` publishes the site**, so never push
without Brian's explicit OK. Brian is a web beginner: explain web choices in plain terms.

## Layout
- `index.html` — homepage. Project cards come from `projects.js` (edit that, not the layout).
- `documents.html` — the "Notes" tab (file name kept for old links): writing + recommended reading (PDFs live in `docs/`).
- `fragments.html`, `fragments.xml` — **generated** from `fragments.md` by `build_fragments.py`.
  Never edit the generated files by hand.
- `images/` — card images (16:9, ~1200×675).
- `log/` — the **research log** (Iliad fellowship experiments). **Unlisted on purpose**: it is
  NOT in the nav and nothing links to it; Brian sends links to individual entries. Pages carry
  `noindex`. Source is `log/<N>/entry.md` (+ plots in the same folder); `log/index.html` and
  `log/<N>/index.html` are **generated** by `build_log.py`. Never edit those by hand.
- Every page has the same nav (`Home`, `Notes`, `Fragments`); a new page must add itself to
  the nav on all pages (except the unlisted research log).
- `.nojekyll` turns off GitHub's Jekyll processing (LaTeX like `{{` in log entries would
  otherwise break the whole site build). Keep it.

## Local preview
From the repo root: `python3 -m http.server 8000`, then open http://localhost:8000/
(if it's already running, just refresh the browser).

## Adding a fragment
When Brian says **"add a fragment: <text>"**:
1. Open `fragments.md`. The next number is the highest existing `## N` plus 1 (the build
   script also prints "Next free number").
2. Add a new block at the **top** of the list (just below the comment), using today's date:
   ```
   ## <next number>
   date: <today, YYYY-MM-DD>
   tags: <tags, only if Brian gave any or they're obvious, e.g. ML, physics, alignment>

   <Brian's text, verbatim. Keep his wording; only convert links to [text](url) if needed.>
   ```
   If any `## N` block still contains "PLACEHOLDER", ask Brian whether to delete the
   placeholders (don't delete them unasked).
3. Run `python3 build_fragments.py`. Fix any problems it reports.
4. Make sure the preview server is running and show the result at
   http://localhost:8000/fragments.html#f<number> (e.g. a headless Chrome screenshot).
5. **Wait for Brian's OK.** Only then commit (`fragments.md`, `fragments.html`,
   `fragments.xml`) with a message like `Add fragment #<number>` and push to `main`.
6. Then ask exactly: **"Post this to X?"** Do nothing more unless Brian says yes.
7. If yes:
   - Run `python3 build_fragments.py --x-url <number>`. It prints the character count
     (X rules: links count 23, the permanent link is included) and the prefilled post URL.
   - If the count is over 280 (it says **TOO LONG**), first warn Brian with the count and
     offer a shortened version of the post text. Shortening applies only to the X post;
     never change the fragment on the site unless he asks. If he accepts a shortened
     version, build the URL from it the same way:
     `https://x.com/intent/tweet?text=<URL-encoded short text>&url=<URL-encoded permanent link>`.
   - Open it in his browser: `open "<the x.com intent URL>"`. This only opens a prefilled
     draft. Brian reviews it and clicks Post himself.
   - **Never post anything to X without asking**, and never try to post automatically.

The Fragments page itself has no X button, only a "copy link" icon per fragment.

Supported formatting in fragment text: `[link text](https://…)`, bare `https://` links,
`**bold**`, `*italic*`, `` `code` ``, blank line = new paragraph.

## Adding a research log entry
When Brian describes an experiment (often with plots) and wants it logged:
1. Next number: highest `log/<N>/` + 1 (`python3 build_log.py` prints "Next free number").
2. Create `log/<N>/entry.md` and copy the plots into `log/<N>/` (short lowercase file names, no
   spaces; shrink anything over ~1.5 MB, e.g. `sips -Z 1600 plot.png`). Format:
   ```
   ---
   title: <short descriptive title>
   date: <today, YYYY-MM-DD>
   status: <in progress | promising | confusing | dead end | done>
   thread: <line of investigation, reuse an existing one when it fits>
   follows: <entry numbers this builds on, optional>
   ai: <mostly | partly | none | omit>   (who wrote the words: mostly = I drafted most of the text;
                                   partly = Brian wrote it and I edited; none = Brian wrote it,
                                   shown as a "human-written" tag; use none for Brian's own write-ups)
   ---

   ## Question
   ## Setup        (bullets; include code path @ commit when Brian gives one)
   ## Result       (![caption](plot.png) per plot, each followed by a sentence on what it shows)
   ## Takeaway     (what Brian believes now; "dead end because X" is fine)
   ## Next
   ```
   Write it from what Brian says, in Brian's voice, making only Brian's claims. **Don't invent numbers, settings, or
   conclusions**; if something the format needs is missing (e.g. the takeaway), ask. Math: `$...$`,
   `$$...$$`. `#3` links to entry 3.
3. Run `python3 build_log.py`, fix anything it reports, and show the preview at
   http://localhost:8000/log/<N>/ (headless Chrome screenshot; use `--virtual-time-budget=4000`
   so the math renders).
4. **Wait for Brian's OK**, then commit `log/<N>/` and `log/index.html` (`Add log entry #<N>`)
   and push to `main`. Give Brian the permanent link `https://mcpeak.ai/log/<N>/`.
   Do not add the log to the nav or ask about posting to X.
