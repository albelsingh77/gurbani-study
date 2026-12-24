# Gurbani Study

A library of questions from Jap. Each question unfolds over a few pages; the resolution comes only on the last page. A second section, Compositions, reads whole compositions a section at a time.

Live site: https://albelsingh77.github.io/gurbani-study/

## Layout

- `index.html`: the library home, a full HTML document like the question pages, so it works on any static host (GitHub Pages, Netlify).
- `assets/lib.js`: the index of questions, page titles, pause prompts, terms and open threads. Every page reads it.
- `assets/site.js`: shared behaviour (route of pages, pause notes kept in the browser, the Hukam field drawing, the scribe's page, the red ॥ marks, verse-to-table highlighting).
- `assets/site.css`: the shared look.
- `q/<id>/1.html … n.html`: the pages of one question, as full HTML documents.
- `assets/lib-studies.js`: written by the builder. Adds the studies from the database to the same index.
- `tools/build_studies.py`: the builder. Reads the question-studies database and writes the pages. It also writes `studies/maps/queue.json`, which says where each question of the list lives on the site.
- `c/<id>/1.html … n.html`: the pages of one composition study. `assets/lib-compositions.js`: their index, one composition to a line. `assets/lib-clinks.js`: the few links from composition studies to question pages, which is all a question page reads. All are written by `tools/build_compositions.py` (see "Adding composition studies").
- `studies/<slug>.json`: the page plan for one study. `studies/<slug>.<name>.html`: a Deeper study panel for it.
- `tools/visuals.py`: the moving figures a plan can ask for (see "Pictures and movement" below). `tools/pictograms.py`: the small line drawings used by the example cards. `tools/housestyle.py`: the rules for shown text (no long dashes, no working file names).

## Adding studies from the database

The "Akhar Independent Question Studies" database holds the full list of questions and one study for each question answered so far. The builder turns every answered study into pages. Question 1 (`hukam`) is hand-built: the builder leaves its text alone and only fills its figure slots (see "Pictures and movement").

```bash
python3 tools/build_studies.py "/path/to/akhar_question_studies_….sqlite"
```

- The database is opened read-only and is never copied into this folder. `.gitignore` keeps `*.sqlite` out of the public repository.
- Study text and Gurbani come from the database as they stand. Nothing is retyped. Evidence checksums are verified on every build.
- A study with a plan in `studies/` gets the page flow written there. A study with no plan is laid out by the builder and named `gat-00N` (follow-ups `gat-00N-fK`), so new studies appear on the site straight away: the question with the study's opening and first passage, the rest of the reading a step at a time, a page of words and readings kept open, a page of objections and guards, and the present understanding last. Each page before the last gets a pause prompt. Sections of the study that repeat its own lists (living definitions, remaining questions, objections) are shown once, from the lists. Write a plan later to give a study its own flow, pictures and prompts; keep the same slug so links do not change.
- Unplanned studies are shown without the sentences that name working files, lists or earlier notes (file names, list numbers, note numbers). The whole sentence is left out and nothing else is reworded; a file's page number beside an Ang is dropped, and a scanned printing is called "the printed text". `--trim-report FILE` writes what was left out; keep that file outside this folder. The build warns if a finished page still shows such a name.
- A file `studies/gat-00N.json` with `"auto": true` keeps the automatic layout and adds corrections: `"sentences": [[a few words of a sentence, the sentence to show instead]]` swaps one sentence (an empty second value removes it), used where a study compares two copies of the text by their working names. `replace`, `payload_replace`, `lines`, `source`, `terms` and `short` work as in a full plan. The build stops if a listed sentence is no longer in the study.
- No page shows a long dash. `tools/housestyle.py` replaces each one as the page is written, by what it was doing: a colon after a label, a comma for an aside, a plain hyphen in a range, nothing at the start of a line. The words are not changed and the database is not touched.
- In newer studies each verse record holds one line and names its composition in a phrase. Captions keep only the name ("Bilaval Mahala 1, Ghar 10, Jat Thiti") and give a pauri only when it is certain; passages quoted one after another from the same place share one caption.
- The database may arrive gzipped. Unpack a copy outside this folder and build from the copy.
- Numbering: a central question takes its number from the source list (GAT-002 is Question 2). Its follow-ups are 2.1, 2.2 and so on, and sit under it on the home page.
- Sentences that only describe the study workflow are trimmed through the plan's `replace` list. The build stops if a listed sentence is no longer in the study, so a revised study gets a second look.
- Pages cite Gurbani as "SGGS Ang x" and never name or link to a website for the text. The builder drops the studies' own source links at load, and warns if any finished page names a website or carries a link.
- Two further plan options: `payload_replace` corrects a string in the study's structured notes (the build stops if it is not found), and `"expand_p": true` writes abbreviations such as "P31" out as "pauri 31".
- Internal sections (text verification, comparison with archived studies, review notes) are not published. The build warns about any study text that no page uses.
- Deeper study panels are checked at build time: every Gurmukhi word must occur in the database text and every full line must match a line there. Lines checked by hand elsewhere go in the plan's `checked_lines`.
- The study drawings are redrawn in the site's colours so they follow light and dark mode.
- The lines shown under a question on the home page each carry a label saying where they belong ("Jap, pauri 3, SGGS Ang 1"), so two lines from different pauris are not read as one passage. The builder works the label out from the study's passages and adds "the next line" when the two really are consecutive. Question 1's labels are written by hand in `assets/lib.js` (`where`).
- The database's own text of Jap is incomplete, so counts across the whole of Jap in the Deeper study panels are checked by hand against the text of each Ang. The plan's `checked_lines` records where and when each line was checked.
- Studies differ in shape and the builder follows: a markdown table in the study becomes a table; a sabad line ending in `॥ ਰਹਾਉ ॥` or in several numbers is a verse line; grammar and glossary sections may be lists or `{heading: text}` maps; an md part with `"style": "words"` turns paragraphs of the form `ਸ਼ਬਦ — meaning … Metaphor: … State: …` into word cards. Evidence labels are matched exactly first, so "Pauri 1" does not pick up "Pauri 10".

To see what a study contains before planning its pages:

```bash
python3 tools/build_studies.py "/path/to/database.sqlite" --outline
```

## Adding composition studies

The "Akhar Composition Veechaar" snapshot holds the studies of whole compositions. For each composition the study the snapshot shows first is built, when it is a study in words alone: one saved in the reader ("Reader"), a short study ("Akhar study") or a note ("Veechaar"). A composition whose first study is an illustrated one ("GMSP") is left out and counted in the summary: those studies cite other translations and a teeka, and their pictures are not in the snapshot.

```bash
python3 tools/build_compositions.py "/path/to/Akhar_Composition_Veechaar_….sqlite" --text "/path/to/reference.sqlite"
```

- The snapshot is opened read-only and is never copied into this folder. The checksums of each study and of each composition's lines are verified on every build. `--text` names a database with a `source_rows` table (the whole text, stored without markers), used to check quoted lines from compositions the snapshot does not hold. `--only ID …` builds the named compositions and leaves the others out of the index.
- A study becomes one page per section, in its own order and words. There is no plan file and no added resolution page: the last page is the study's own last section, with the reader's notes gathered under it.
- A line of Gurbani standing on its own is a verse block. Every such line is looked up in the text; the build says so if one is not found. Lines of the composition being read are cited once on a page; a line from elsewhere carries its own Ang. A line the composition holds more than once (a refrain) is placed where it continues the lines quoted with it.
- The study's first line says which composition it is ("ਗਉੜੀ ਕੀ ਵਾਰ ਮਹਲਾ ੫ · Ang 318 · Saloks ੧ and ੨ with Pauri ੨"). It goes to the head of every page. A study that does not name its bani there is given the composition's heading as far as its Mahala. The word "Provisional …" in that line is carried by the status line instead.
- Pause prompts are the study's own: a section that closes on a question (a closing paragraph of up to 280 characters ending in "?") hands that paragraph to the pause box. Nothing is written for a section that does not; its page gets a plain notes box.
- "Q122" is a question's place in the queue. It becomes a link to that question's pages under the number this site gives it (Follow-up 23.4), and that question's first and last pages link back. "(reader r16716)" becomes a link to that composition's pages in the same way. Run `build_studies.py` first so the map is current.
- Sentences that name the working reader or its catalogue are left out whole and counted in the summary; `--trim-report FILE` lists them (keep that file outside this folder). A closing "Study status" section is not a page: what is left of it stands on the last page.
- Glossary sections become word cards, from either form the studies use ("ਚੇਤਾ and ਚੇਤਿ · …" or a word in bold followed by its note).
- A short study gives the whole composition first and then a title and a paragraph for each part ("Rahao and voice", "Verse 1", "Living glossary", "While scribing"). Each part is a page. The study's copy of the text is compared with the snapshot's, line for line, and not shown twice: the fold holds the composition. Where a title names its lines ("Rahao", "Second Rahao", "Verse 2", "3 · ...", "Stanza ੪", "Salok 1", "Second salok", "Pauri 14"), those lines are set at the head of the page from the snapshot's text, found by the composition's own Rahao and verse marks. A title that names no lines plainly ("Closing pivot", "Living words and scribing") gets none. A part that is one paragraph keeps it on the page even when it ends on a question.
- A line naming how a study was drafted, or its working source, is left out with the other working sentences. A study's own title above its sections ("Writing as the shaping of attention") goes to the head of every page after the bani's name.
- On the home page the compositions are gathered under the part of SGGS they stand in, in the snapshot's own names for the parts. A part with many compositions writes its rows when it is opened. The box above the list finds a composition by an Ang it stands on, by words of its opening line, or by a word of a page title.
- Two things are added, and each says so on the page (three for a short study: the lines at the head of a page are the third). Above each page the whole composition can be opened, with that page's lines marked. A study of many parts (Jap) gets a contents list on the page before its first part, grouped by the Ang each part begins on; such a study carries the fold on page 1 and the contents page only.
- The same house rules apply: "SGGS Ang x", no website or tool named, no long dashes.

## A packed copy

Some hosts limit how many files one copy of the site may hold (the Claude artifact copy stops at 512). For those, pack the built site:

```bash
python3 tools/pack_artifact.py "/path/outside/this/folder/pack"
```

The packed copy has one file per question family and one for every few compositions: `q/<top question>.html` holds every page of that question and of its follow-ups; `c/<id>.html` holds every page of that composition study and of the ones that follow it in SGGS, until the file is about 600 KB (the host keeps at most 512 files in a copy, so a file for each composition does not fit). The copy's own `lib-compositions.js` and `lib-clinks.js` end with a list saying which file holds which composition. The address after `#` names the page shown (`#gat-009-f1-p2`). The text of the pages is the same; only the links between pages differ. `assets/site.js` writes packed links when the body carries `data-pack="1"`, which the packer sets. Reading marks and notes use the same keys in both forms. Build the site first, then pack, then replace the copy's files with the packed folder.

## Pictures and movement

Every built study page gets two things with no work in the plan: the highlighted words in a verse are swept in when the verse comes on screen, and a study drawing is built up piece by piece. A plan can also ask for five kinds of figure. Each is a part in a page's `parts` list. With an `"h2"` the figure opens a new section; without one it joins the section before it.

- `walk`: a verse read one step at a time, with a caption for each step. `{"walk": {"verse": "<evidence label>", "lines": [a, b], "by": "word" | "line", "title": "…", "steps": [{"k": "chip label", "t": "caption", "hl": ["word", …], "ln": n | [a, b], "at": [[line, wordNumber], …]}]}}`. `"mode": "readings"` makes the steps a choice of readings and does not play by itself. `"join": "<second label>"` reads a verse that is stored in two parts (one that crosses an Ang) as one, numbering its lines straight through. The lines come from the database. A word in `hl` that is not in the shown lines stops the build.
- `align`: lines from different places set under each other in columns. `{"align": {"title": "…", "slots": [{"k": "…", "t": "…"}], "rows": [{"verse": "<label>", "line": n, "cut": [word counts where each column ends]}]}}`.
- `map`: where something falls across Jap (the opening salok, pauris 1 to 38, the closing salok) or across an ashtpadi. `{"map": {"of": "jap", "title": "…", "sets": [{"k": "…"}], "marks": [{"at": 25 | "16-19" | "s1" | "s2", "set": 0, "g": "Gurmukhi phrase", "t": "note"}]}}`. Up to three sets, told apart by fill, ring and dot as well as by colour, and every mark is also listed in words.
- `tally`: a count shown as one mark for each line. `{"tally": {"title": "…", "rows": [{"label": "…", "n": 5, "t": "where"}], "sum": "…"}}`. A row may have `"n": 0`. `"note": "…"` replaces the small line under the figure that says what was counted.
- `examples`: everyday comparisons, each with a small drawing from `tools/pictograms.py`. `{"examples": {"title": "…", "items": [{"pic": "<name>", "h": "…", "t": "…", "stops": "where the comparison stops fitting"}]}}`. The panel is headed "Examples" and says it is an addition to the study. Every card must say where it stops fitting.

Hand-built pages take the same figures. Put an empty slot, `<!-- fig:name --><!-- /fig:name -->`, where a figure should go in `q/hukam/N.html`, and describe the figure under `"figures": {"name": {"walk": {…}}}` in `studies/hukam.json`. Every build fills the slots again from the plan and touches nothing else on the page. The build stops if a slot has no figure, and warns if a figure has no slot. On a `walk` or `align`, `"note"` replaces the line saying who wrote the steps; use it for a figure inside a Deeper study panel.

All text in these figures passes the same Gurmukhi check as the Deeper study panels. The figures are complete without movement: with JavaScript off, or with "reduce motion" set on the device, everything is shown at once and nothing plays. Step captions, maps, counts and examples are additions to the study and say so on the page.

## Adding a question by hand

1. Create `q/<id>/` with one HTML file per page, copied from an existing page. Set `data-q="<id>"` and `data-p="<page number>"` on `<body>`.
2. Add the question to `questions` in `assets/lib.js`, with one entry per page (`s` short label, `t` title, `g` Gurmukhi key, `prompt` for the pause; leave `prompt` empty on the last page).
3. Add any new terms and open threads to `lib.js`.
4. Commit and push to `main`. GitHub Pages rebuilds the live site within a minute or two.

## Conventions

- Gurbani is copied exactly from the source material. Each verse gets its pauri and Ang, cited as "SGGS Ang x". The pages do not name or link to any website for the text.
- The user's own discussion is the main text. Claude's additions go in `<div class="deep">` panels marked "Deeper study", to be checked against a teeka.
- No page of the site, the home page included, names Claude or AI. Panels, captions and examples are marked as additions to the study ("An addition to the study, not part of it"). The home page follows the same rule: under "How the pages work" it says the dashed panels are additions to the study, and names no one.
- A study is shown as a provisional reading with its revision number until it is agreed as resolved in the database.
- Summary tables that give the answer away belong on the last page, not the first.
- Pages run in order: the tension first, the resolution last. Each page except the last ends with a pause prompt.
- Composition studies keep their own order and their own closing questions; nothing is written into them. What the site adds (the fold holding the whole composition, a contents list, the lines set at the head of a short study's page) is said on the page to be an addition.
- No study that rests on a translation or teeka from elsewhere is built: the illustrated studies in the snapshot are left out for that reason.
- No personal salutations, so the pages can be shared.
- No long dashes anywhere on the site, in the studies' text or in anything written for it.
- No page takes a translation or commentary from any website. The Deeper study panels hold only what can be seen in the Gurbani text itself: where a word comes, how often, in what form, and what stands beside it. They report no teeka's reading (the readings from Prof. Sahib Singh's teeka that Questions 1 to 8 once carried were taken out on 23 Dec 2026). The general note "check against a teeka" stays.

## Preview locally

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open http://127.0.0.1:8765/index.html.
