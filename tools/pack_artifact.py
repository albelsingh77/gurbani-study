#!/usr/bin/env python3
"""Pack the built site into few files, for a host that limits how many files a copy may hold.

    python3 tools/pack_artifact.py OUTDIR

The site itself is one file per page (q/<slug>/<n>.html, c/<id>/<n>.html). The packed copy is
one file per question family and one per composition: q/<top question>.html holds every page
of that question and of its follow-ups, c/<id>.html every page of that composition study, each
page in a <template>. The address after # says which page is shown (#<slug>-p<n>). Nothing in
the pages' text changes; only the links between pages do.
assets/site.js writes the packed form of its links when the body carries data-pack="1".
OUTDIR is written afresh and should sit outside this folder.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LOADER = """<script>
/* show the page named after # (slug-pN); another page of this file is shown by loading the file again */
(function(){
  var B=document.body, pick=function(){var h=decodeURIComponent(location.hash.slice(1));return /-p\\d+$/.test(h)?document.getElementById(h):null};
  var t=pick()||document.querySelector('template'), m=/^(.+)-p(\\d+)$/.exec(t.id);
  B.dataset.KIND=m[1]; B.dataset.p=m[2]; document.title=t.dataset.title;
  B.insertBefore(t.content.cloneNode(true), B.firstChild);
  try{history.scrollRestoration='manual'}catch(e){}
  scrollTo(0,0);
  addEventListener('hashchange',function(){var n=pick(); if(n&&n!==t) location.reload()});
})();
</script>
"""


def questions():
    """Every question on the site, in the site's own index: id, parent, number of pages, title."""
    text = (ROOT / "assets" / "lib-studies.js").read_text(encoding="utf-8")
    data = json.loads(text[text.index("S=") + 2: text.rindex(";S.questions.forEach")])
    out = [{"id": q["id"], "parent": q.get("parent"), "title": q["title"]} for q in data["questions"]]
    # a hand-built question (assets/lib.js) is read from its folder
    known = {q["id"] for q in out}
    for d in sorted((ROOT / "q").iterdir()):
        if d.is_dir() and d.name not in known:
            first = (d / "1.html").read_text(encoding="utf-8")
            title = html.unescape(re.search(r"<title>(.*?)</title>", first, re.S).group(1)).split(", page ")[0]
            out.append({"id": d.name, "parent": None, "title": title})
    for q in out:
        q["n"] = len(list((ROOT / "q" / q["id"]).glob("*.html")))
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dest = Path(sys.argv[1]).resolve()
    if ROOT == dest or ROOT in dest.parents:
        sys.exit("Choose a folder outside the site folder.")
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "q").mkdir(parents=True)
    (dest / "c").mkdir()
    shutil.copytree(ROOT / "assets", dest / "assets")

    qs = questions()
    fam = {q["id"]: (q["parent"] or q["id"]) for q in qs}
    pages = 0

    def link(here):
        def fix(m):
            slug, n = m.group(1), m.group(2)
            if slug not in fam:
                raise SystemExit("A page links to a study that is not on the site: " + slug)
            target = "#%s-p%s" % (slug, n)
            return 'href="%s"' % (target if fam[slug] == here else fam[slug] + ".html" + target)
        return fix

    for top in [q for q in qs if not q["parent"]]:
        members = [top] + [q for q in qs if q["parent"] == top["id"]]
        head, parts = None, []
        for q in members:
            for n in range(1, q["n"] + 1):
                doc = (ROOT / "q" / q["id"] / ("%d.html" % n)).read_text(encoding="utf-8")
                m = re.search(r"<body[^>]*>(.*?)<script src=\"\.\./\.\./assets/lib\.js\"", doc, re.S)
                if not m:
                    raise SystemExit("Unexpected page shape: q/%s/%d.html" % (q["id"], n))
                body = m.group(1)
                if "<template" in body or "<script" in body:
                    raise SystemExit("A page holds a script or template of its own: q/%s/%d.html" % (q["id"], n))
                body = body.replace('href="../../index.html"', 'href="../index.html"')
                body = re.sub(r'href="\.\./([a-z0-9-]+)/(\d+)\.html"', link(top["id"]), body)
                body = re.sub(r'href="(\d+)\.html"', lambda k: 'href="#%s-p%s"' % (q["id"], k.group(1)), body)
                if "../../" in body:
                    raise SystemExit("A page reaches outside its folder in a way the packer does not know: q/%s/%d.html" % (q["id"], n))
                title = re.search(r"<title>(.*?)</title>", doc, re.S).group(1)
                parts.append('<template id="%s-p%d" data-title="%s">%s</template>\n'
                             % (q["id"], n, title.replace('"', "&quot;"), body))
                if head is None:
                    head = re.search(r"<head>.*?</head>", doc, re.S).group(0)
                pages += 1
        head = re.sub(r"<title>.*?</title>", lambda _: "<title>%s</title>" % html.escape(top["title"], quote=False), head, flags=re.S)
        head = head.replace("../../assets/", "../assets/")
        out = ('<!doctype html>\n<html lang="en">\n%s\n<body data-root="../" data-pack="1">\n%s%s'
               '<script src="../assets/lib.js" charset="utf-8"></script>\n'
               '<script src="../assets/lib-studies.js" charset="utf-8"></script>\n'
               '<script src="../assets/site.js" charset="utf-8"></script>\n</body>\n</html>\n'
               % (head, "".join(parts), LOADER.replace("KIND", "q")))
        (dest / "q" / (top["id"] + ".html")).write_text(out, encoding="utf-8")

    # composition studies: one file each
    comps = sorted(d.name for d in (ROOT / "c").iterdir() if d.is_dir()) if (ROOT / "c").is_dir() else []
    cpages = 0

    def to_question(m):
        slug, n = m.group(1), m.group(2)
        if slug not in fam:
            raise SystemExit("A composition page links to a question that is not on the site: " + slug)
        return 'href="../q/%s.html#%s-p%s"' % (fam[slug], slug, n)

    for cid in comps:
        count = len(list((ROOT / "c" / cid).glob("*.html")))

        def to_comp(m):
            other, n = m.group(1), m.group(2)
            if other not in comps:
                raise SystemExit("A composition page links to a composition that is not on the site: " + other)
            return 'href="%s#%s-p%s"' % ("" if other == cid else other + ".html", other, n)

        head, parts = None, []
        for n in range(1, count + 1):
            doc = (ROOT / "c" / cid / ("%d.html" % n)).read_text(encoding="utf-8")
            m = re.search(r"<body[^>]*>(.*?)<script src=\"\.\./\.\./assets/lib\.js\"", doc, re.S)
            if not m:
                raise SystemExit("Unexpected page shape: c/%s/%d.html" % (cid, n))
            body = m.group(1)
            if "<template" in body or "<script" in body:
                raise SystemExit("A page holds a script or template of its own: c/%s/%d.html" % (cid, n))
            body = body.replace('href="../../index.html"', 'href="../index.html"')
            body = re.sub(r'href="\.\./\.\./q/([a-z0-9-]+)/(\d+)\.html"', to_question, body)
            body = re.sub(r'href="\.\./\.\./c/([a-z0-9-]+)/(\d+)\.html"', to_comp, body)
            body = re.sub(r'href="(\d+)\.html"', lambda k: 'href="#%s-p%s"' % (cid, k.group(1)), body)
            if "../../" in body:
                raise SystemExit("A page reaches outside its folder in a way the packer does not know: c/%s/%d.html" % (cid, n))
            title = re.search(r"<title>(.*?)</title>", doc, re.S).group(1)
            parts.append('<template id="%s-p%d" data-title="%s">%s</template>\n'
                         % (cid, n, title.replace('"', "&quot;"), body))
            if head is None:
                head = re.search(r"<head>.*?</head>", doc, re.S).group(0)
                name = title.split(", page ")[0]
            cpages += 1
        head = re.sub(r"<title>.*?</title>", lambda _: "<title>%s</title>" % name, head, flags=re.S)
        head = head.replace("../../assets/", "../assets/")
        out = ('<!doctype html>\n<html lang="en">\n%s\n<body data-root="../" data-pack="1">\n%s%s'
               '<script src="../assets/lib.js" charset="utf-8"></script>\n'
               '<script src="../assets/lib-compositions.js" charset="utf-8"></script>\n'
               '<script src="../assets/site.js" charset="utf-8"></script>\n</body>\n</html>\n'
               % (head, "".join(parts), LOADER.replace("KIND", "c")))
        (dest / "c" / (cid + ".html")).write_text(out, encoding="utf-8")

    home = (ROOT / "index.html").read_text(encoding="utf-8")
    if home.count("<body>") != 1:
        raise SystemExit("index.html: expected a plain <body> tag.")
    home = home.replace("<body>", '<body data-pack="1">')
    home = re.sub(r'href="q/([a-z0-9-]+)/(\d+)\.html"',
                  lambda m: 'href="q/%s.html#%s-p%s"' % (fam[m.group(1)], m.group(1), m.group(2)), home)
    (dest / "index.html").write_text(home, encoding="utf-8")

    files = [p for p in dest.rglob("*") if p.is_file()]
    print("%d pages of %d question studies and %d pages of %d composition studies packed into %d files "
          "(%d question files, %d composition files) in %s"
          % (pages, len(qs), cpages, len(comps), len(files), len(list((dest / "q").glob("*.html"))),
             len(list((dest / "c").glob("*.html"))), dest))
    print("Largest file: %d KB" % (max(p.stat().st_size for p in files) // 1024))


if __name__ == "__main__":
    main()
