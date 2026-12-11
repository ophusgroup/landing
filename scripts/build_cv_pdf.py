#!/usr/bin/env python3
"""Build a typeset PDF of the web CV with Typst.

Reads the same LaTeX source as build_cv.py (via build_cv.load), so the PDF and
cv.md always carry identical content. Re-run after editing the CV:

    python3 scripts/build_cv.py && python3 scripts/build_cv_pdf.py

Writes files/Colin_Ophus_CV.pdf (linked from the top of cv.md). The .typ source is
written next to it in a temp dir only; pass --keep-typ to keep it for debugging.
Needs `typst` on the PATH (brew install typst).
"""
import os, re, shutil, subprocess, sys, tempfile, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_cv as cv  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "files", "Colin_Ophus_CV.pdf")

# ---------------------------------------------------------------- inline markdown -> typst

TYPST_SPECIAL = set('\\#$*_`[]<>@~/=-+"\'')


def esc(text):
    out = []
    for ch in text:
        if ch in TYPST_SPECIAL:
            out.append("\\" + ch)
        elif ch == "\u00a0":
            out.append("~")
        else:
            out.append(ch)
    return "".join(out)


def find_close(s, i, open_ch, close_ch):
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "\\":
            continue
        if s[j] == open_ch:
            depth += 1
        elif s[j] == close_ch:
            depth -= 1
            if depth == 0:
                return j
    return -1


def md(s):
    """Convert the small markdown subset build_cv emits into Typst markup."""
    # keep dollar amounts such as "$12 000 000" on one line
    s = re.sub(r"\$\d{1,3}(?: \d{3})+", lambda m: m.group(0).replace(" ", "\u00a0"), s)
    out, buf, i = [], [], 0

    def flush():
        if buf:
            out.append(esc("".join(buf)))
            buf.clear()

    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            buf.append(s[i + 1]); i += 2; continue
        if s.startswith("**", i):
            j = s.find("**", i + 2)
            if j > 0:
                flush(); out.append("#strong[%s];" % md(s[i + 2:j])); i = j + 2; continue
        if c == "*":
            j = i + 1
            while True:
                j = s.find("*", j)
                if j < 0 or not s.startswith("**", j):
                    break
                j += 2
            if j > 0:
                flush(); out.append("#emph[%s];" % md(s[i + 1:j])); i = j + 1; continue
        if c == "[":
            j = find_close(s, i, "[", "]")
            if j > 0 and j + 1 < len(s) and s[j + 1] == "(":
                k = find_close(s, j + 1, "(", ")")
                if k > 0:
                    url = s[j + 2:k].replace("\\", "\\\\").replace('"', '\\"')
                    flush(); out.append('#link("%s")[%s];' % (url, md(s[i + 1:j]))); i = k + 1; continue
        m = re.match(r"\{(sub|sup)\}`([^`]*)`", s[i:])
        if m:
            flush(); out.append("#%s[%s];" % ({"sub": "sub", "sup": "super"}[m.group(1)], esc(m.group(2)))); i += m.end(); continue
        buf.append(c); i += 1
    flush()
    return "".join(out)


# ---------------------------------------------------------------- document

PREAMBLE = r'''
#let accent = rgb("#8c1515")      // Stanford cardinal
#let ink = rgb("#1d1d1f")
#let muted = rgb("#6b6f76")
#let rule-c = rgb("#d9d4cf")
#let linkc = rgb("#0b62d6")
#let sans = ("Avenir Next", "Helvetica Neue")
#let serif = ("Charter", "Libertinus Serif")

#set document(title: "Colin Ophus CV", author: "Colin Ophus",
  keywords: ("electron microscopy", "4D-STEM", "ptychography", "materials science"))
#set page(
  paper: "us-letter",
  margin: (left: 0.85in, right: 0.85in, top: 0.9in, bottom: 0.85in),
  header: context {
    if counter(page).get().first() > 1 {
      set text(font: sans, size: 7.5pt, fill: muted, tracking: 0.06em)
      grid(columns: (1fr, 1fr),
        align(left, upper[Colin Ophus]),
        align(right, [CV]))
      v(-0.45em)
      line(length: 100%, stroke: 0.4pt + rule-c)
    }
  },
  footer: context {
    set text(font: sans, size: 7.5pt, fill: muted)
    grid(columns: (1fr, 1fr),
      align(left)[UPDATED_DATE],
      align(right, counter(page).display("1 of 1", both: true)))
  },
)
#set text(font: serif, size: 9.6pt, fill: ink, lang: "en", hyphenate: false,
  number-type: "lining")
#set par(justify: true, leading: 0.33em, spacing: 0.75em)
#show link: set text(fill: linkc)
#set strong(delta: 300)
#set sub(typographic: false, baseline: 0.22em, size: 0.7em)
#set super(typographic: false, baseline: -0.42em, size: 0.7em)

// Sections are real headings, so the PDF gets bookmarks named after them.
#show heading.where(level: 1): it => {
  v(1.9em, weak: true)
  block(sticky: true, below: 0.75em, {
    set text(font: sans, size: 10.5pt, weight: "semibold", fill: accent, tracking: 0.12em)
    block(width: 100%, inset: (bottom: 3.5pt), stroke: (bottom: 0.7pt + accent), upper(it.body))
  })
}
#let section(title) = heading(level: 1, title)

#let strut = box(width: 0pt, hide(text(font: serif, size: 9.6pt)[Hg]))
#let datecol(d) = { set par(justify: false); strut; text(font: sans, size: 8.2pt, weight: "medium", fill: muted, d) }

// two-column dated list: (date, body) pairs
#let dated(..rows) = grid(
  columns: (0.92in, 1fr), column-gutter: 0.16in, row-gutter: 1.0em,
  ..rows.pos().map(r => (datecol(r.at(0)), r.at(1))).flatten())

#let yearhead(y) = block(sticky: true, above: 1.0em, below: 0.6em, {
  set text(font: sans, size: 9pt, weight: "bold", fill: accent, tracking: 0.04em)
  grid(columns: (auto, 1fr), column-gutter: 0.6em, align: horizon,
    y, line(length: 100%, stroke: 0.4pt + rule-c))
})

// numbered entries: (number, body)
#let talks(..rows) = grid(
  columns: (0.34in, 0.62in, 1fr), column-gutter: (0.12in, 0.06in), row-gutter: 0.55em,
  ..rows.pos().map(r => (
    align(right, { strut; text(font: sans, size: 7.8pt, fill: muted, r.at(0)) }),
    { set par(justify: false); strut; text(font: sans, size: 7.8pt, fill: muted, r.at(1)) },
    r.at(2),
  )).flatten())

#let numbered(..rows) = grid(
  columns: (0.34in, 1fr), column-gutter: 0.12in, row-gutter: 0.62em,
  ..rows.pos().map(r => (
    align(right, { strut; text(font: sans, size: 7.8pt, fill: muted, r.at(0)) }),
    r.at(1),
  )).flatten())
'''


def dated_rows(entries):
    rows = []
    for date, lines, bullets in entries:
        body = "#linebreak()".join(md(l) for l in lines)
        if bullets:
            body += "#v(0.2em)" + "".join(
                '#block(above: 0.5em, below: 0em, inset: (left: 0.9em))[#place(dx: -0.8em)[#text(fill: muted)[•]]%s]' % md(b)
                for b in bullets)
        rows.append("([%s], [%s])" % (esc(date).replace(" ", "~"), body))
    return "#dated(%s)\n" % ",\n  ".join(rows)


def numbered_rows(items, year_of, text_of, fn="numbered"):
    out = []
    for year, group in cv.by_year(items, year_of):
        rows = ["([%d], %s)" % (it[0], text_of(it, year)) for it in group]
        out.append("#yearhead[%s]\n#%s(%s)\n" % (esc(year), fn, ",\n  ".join(rows)))
    return "".join(out)


SHORT_MONTHS = {"January": "Jan", "February": "Feb", "August": "Aug", "September": "Sept",
                "October": "Oct", "November": "Nov", "December": "Dec"}


def talk_text(it, year):
    date, desc = cv.talk_row(re.sub(r"^%s\s*" % year, "", it[1]).lstrip(", "))
    date = re.sub(r"[A-Z][a-z]+", lambda m: SHORT_MONTHS.get(m.group(0), m.group(0)), date)
    return "[%s], [%s]" % (esc(date).replace(" ", "~"), md(desc))


def build(d):
    today = datetime.date.today()
    t = [PREAMBLE.replace("UPDATED_DATE", "Updated %s %d" % (today.strftime("%B"), today.year))]

    # Header
    t.append(r'''
#grid(columns: (1fr, auto), align: (left + bottom, right + bottom),
  text(font: sans, size: 25pt, weight: "medium", tracking: 0.02em, fill: ink)[Colin Ophus],
  // "Lab" (rows 53-418 of the 470 px logo image) matches the name's cap height (Avenir 0.708 em)
  // and sits on its baseline; small spots above and below may stick out.
  move(dy: 25pt * 0.708 * (470 - 418) / 365, image("colab_logo.png", height: 25pt * 0.708 * 470 / 365)))
#v(-0.12em)
#line(length: 100%, stroke: 1.4pt + accent)
#v(0.1em)
// Three lines on each side with the same line pitch (cap height + leading), aligned on the
// last baseline, so the left and right lines sit level.
#grid(columns: (1fr, auto), align: (left + bottom, right + bottom),
  [
    #set text(font: sans, size: 9.6pt, fill: muted)
    #set par(leading: 0.5 * 8.6pt + 0.708 * 8.6pt - 0.708 * 9.6pt)
    Associate Professor \
    Materials Science and Engineering \
    Stanford University
  ],
  [
    #set text(font: sans, size: 8.6pt, fill: muted)
    #set par(leading: 0.5em)
    #link("https://colab.stanford.edu/")[colab.stanford.edu] \
    #link("mailto:cophus@stanford.edu")[cophus\@stanford.edu] \
    #link("https://scholar.google.com/citations?user=h5MPYJAAAAAJ")[Google Scholar] #text(fill: rule-c)[ | ]
    #link("https://orcid.org/0000-0003-2348-8558")[ORCID] #text(fill: rule-c)[ | ]
    #link("https://github.com/cophus")[GitHub]
  ])
#v(-0.5em)
#v(0.2em)
''')
    t.append("#section[Research Interests]\n%s\n" % md(d["interests"]))
    t.append("#section[Professional Experience]\n" + dated_rows(d["experience"]))
    t.append("#section[Education]\n" + dated_rows(d["education"]))
    if d["support"]:
        t.append("#section[Current Research Support]\n%s\n" % md(d["support"]))
    for title, entries in d["dated_sections"]:
        t.append("#section[%s]\n" % esc(title) + dated_rows(entries))
    t.append("#section[Peer-Reviewed Publications]\n")
    t.append(numbered_rows(d["pubs"], cv.pub_year, lambda it, y: "[%s]" % md(it[1])))
    t.append("#section[Book Chapters]\n" + "".join(
        "#block(below: 0.6em)[%s]\n" % md(c) for c in d["chapters"]))
    t.append("#section[Invited Talks]\n" + numbered_rows(d["talks"], cv.talk_year, talk_text, "talks"))
    return "".join(t)


def main():
    d = cv.load(cv.DEFAULT_TEX)
    src = build(d)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = tempfile.mkdtemp()
    typ = os.path.join(tmp, "cv.typ")
    open(typ, "w", encoding="utf-8").write(src)
    shutil.copy(os.path.join(ROOT, "images", "cv", "colab_logo_simple_black.png"), os.path.join(tmp, "colab_logo.png"))
    if "--keep-typ" in sys.argv:
        print("typst source:", typ)
    subprocess.run(["typst", "compile", "--root", tmp, typ, OUT], check=True)
    # Ask viewers to show "Colin Ophus CV" in the title bar, not the file name or a heading.
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import BooleanObject, DictionaryObject, NameObject
    w = PdfWriter(clone_from=PdfReader(OUT))
    w._root_object[NameObject("/ViewerPreferences")] = DictionaryObject(
        {NameObject("/DisplayDocTitle"): BooleanObject(True), NameObject("/Direction"): NameObject("/L2R")})
    w.write(OUT)
    print("wrote %s (%d publications, %d talks)" % (OUT, len(d["pubs"]), len(d["talks"])))


if __name__ == "__main__":
    main()
