# Gurbani Study

A library of questions from Jap. Each question unfolds over a few pages; the resolution comes only on the last page.

Live site: https://albelsingh77.github.io/gurbani-study/

## Layout

- `index.html`: the library home, a full HTML document like the question pages, so it works on any static host (GitHub Pages, Netlify).
- `assets/lib.js`: the index of questions, page titles, pause prompts, terms and open threads. Every page reads it.
- `assets/site.js`: shared behaviour (route of pages, pause notes kept in the browser, the Hukam field drawing, the scribe's page, the red ॥ marks, verse-to-table highlighting).
- `assets/site.css`: the shared look.
- `q/<id>/1.html … n.html`: the pages of one question, as full HTML documents.
- `assets/lib-studies.js`: written by the builder. Adds the studies from the database to the same index.
- `tools/build_studies.py`: the builder. Reads the question-studies database and writes the pages.
- `studies/<slug>.json`: the page plan for one study. `studies/<slug>.<name>.html`: a Deeper study panel for it.

## Adding studies from the database

The "Akhar Independent Question Studies" database holds the full list of questions and one study for each question answered so far. The builder turns every answered study into pages. Question 1 (`hukam`) is hand-built and the builder leaves it alone.

```bash
python3 tools/build_studies.py "/path/to/akhar_question_studies_….sqlite"
```

- The database is opened read-only and is never copied into this folder. `.gitignore` keeps `*.sqlite` out of the public repository.
- Study text and Gurbani come from the database as they stand. Nothing is retyped. Evidence checksums are verified on every build.
- A study with a plan in `studies/` gets the page flow written there. A study with no plan is cut into pages at its headings and is named `gat-00N`, so new studies appear on the site straight away. Write a plan for it later to give it a proper inquiry flow.
- Numbering: a central question takes its number from the source list (GAT-002 is Question 2). Its follow-ups are 2.1, 2.2 and so on, and sit under it on the home page.
- Sentences that only describe the study workflow are trimmed through the plan's `replace` list. The build stops if a listed sentence is no longer in the study, so a revised study gets a second look.
- Pages cite Gurbani as "SGGS Ang x" and never name or link to a website for the text. The builder drops the studies' own source links at load, and warns if any finished page names a website or carries a link.
- Two further plan options: `payload_replace` corrects a string in the study's structured notes (the build stops if it is not found), and `"expand_p": true` writes abbreviations such as "P31" out as "pauri 31".
- Internal sections (text verification, comparison with archived studies, review notes) are not published. The build warns about any study text that no page uses.
- Deeper study panels are checked at build time: every Gurmukhi word must occur in the database text and every full line must match a line there. Lines checked by hand elsewhere go in the plan's `checked_lines`.
- The study drawings are redrawn in the site's colours so they follow light and dark mode.
- The lines shown under a question on the home page each carry a label saying where they belong ("Jap, pauri 3, SGGS Ang 1"), so two lines from different pauris are not read as one passage. The builder works the label out from the study's passages and adds "the next line" when the two really are consecutive. Question 1's labels are written by hand in `assets/lib.js` (`where`).
- The database's own text of Jap is incomplete, so counts across the whole of Jap and teeka readings in the Deeper study panels are checked by hand against the text of each Ang and against Prof. Sahib Singh's teeka. The plan's `checked_lines` records where and when each line was checked.
- Studies differ in shape and the builder follows: a markdown table in the study becomes a table; a sabad line ending in `॥ ਰਹਾਉ ॥` or in several numbers is a verse line; grammar and glossary sections may be lists or `{heading: text}` maps; an md part with `"style": "words"` turns paragraphs of the form `ਸ਼ਬਦ — meaning … Metaphor: … State: …` into word cards. Evidence labels are matched exactly first, so "Pauri 1" does not pick up "Pauri 10".

To see what a study contains before planning its pages:

```bash
python3 tools/build_studies.py "/path/to/database.sqlite" --outline
```

## Adding a question by hand

1. Create `q/<id>/` with one HTML file per page, copied from an existing page. Set `data-q="<id>"` and `data-p="<page number>"` on `<body>`.
2. Add the question to `questions` in `assets/lib.js`, with one entry per page (`s` short label, `t` title, `g` Gurmukhi key, `prompt` for the pause; leave `prompt` empty on the last page).
3. Add any new terms and open threads to `lib.js`.
4. Commit and push to `main`. GitHub Pages rebuilds the live site within a minute or two.

## Conventions

- Gurbani is copied exactly from the source material. Each verse gets its pauri and Ang, cited as "SGGS Ang x". The pages do not name or link to any website for the text.
- The user's own discussion is the main text. Claude's additions go in `<div class="deep">` panels marked "Deeper study", to be checked against a teeka.
- A study is shown as a provisional reading with its revision number until it is agreed as resolved in the database.
- Summary tables that give the answer away belong on the last page, not the first.
- Pages run in order: the tension first, the resolution last. Each page except the last ends with a pause prompt.
- No personal salutations, so the pages can be shared.

## Preview locally

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open http://127.0.0.1:8765/index.html.
