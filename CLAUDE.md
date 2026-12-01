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
- Every page has the same nav (`Home`, `Notes`, `Fragments`); a new page must add itself to
  the nav on all pages.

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
