# Gurbani Study

A library of questions from Jap. Each question unfolds over a few pages; the resolution comes only on the last page.

Live site: https://albelsingh77.github.io/gurbani-study/

## Layout

- `index.html`: the library home, a full HTML document like the question pages, so it works on any static host (GitHub Pages, Netlify).
- `assets/lib.js`: the index of questions, page titles, pause prompts, terms and open threads. Every page reads it.
- `assets/site.js`: shared behaviour (route of pages, pause notes kept in the browser, the Hukam field drawing, the scribe's page, the red ॥ marks, verse-to-table highlighting).
- `assets/site.css`: the shared look.
- `q/<id>/1.html … n.html`: the pages of one question, as full HTML documents.

## Adding a question

1. Create `q/<id>/` with one HTML file per page, copied from an existing page. Set `data-q="<id>"` and `data-p="<page number>"` on `<body>`.
2. Add the question to `questions` in `assets/lib.js`, with one entry per page (`s` short label, `t` title, `g` Gurmukhi key, `prompt` for the pause; leave `prompt` empty on the last page).
3. Add any new terms and open threads to `lib.js`.
4. Commit and push to `main`. GitHub Pages rebuilds the live site within a minute or two.

## Conventions

- Gurbani is copied exactly from the source material. Each verse gets its pauri and Ang, plus a link to the Ang on srigranth.org.
- The user's own discussion is the main text. Claude's additions go in `<div class="deep">` panels marked "Deeper study", to be checked against a teeka.
- Pages run in order: the tension first, the resolution last. Each page except the last ends with a pause prompt.
- No personal salutations, so the pages can be shared.

## Preview locally

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open http://127.0.0.1:8765/index.html.
