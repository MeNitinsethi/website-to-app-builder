# Website-to-App Builder — HTML In, FastAPI Scaffold Out

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MeNitinsethi/website-to-app-builder/blob/main/notebook.ipynb)

## The layman story
Many small businesses have a website page with a form — "sign up", "book a
seat", "send feedback" — but nothing behind it. Someone has to read the page,
work out what data each form collects, and hand-write the backend. This
project automates that first draft: point it at an HTML file and it extracts
the page structure and forms, then generates a FastAPI-style app with typed
data models, one endpoint per form, and a README for the generated app.

**Why it is used:** code generation turns a repetitive, error-prone hour into
a reviewable starting point. Field names, required flags, labels and input
types already exist in the HTML — the builder reuses them instead of asking a
human to retype them (and mistype one).

**Where else it is usable:** migrating brochure sites to real apps, prototyping
internal tools from mockups, teaching how frontends map to APIs, and bulk
scaffolding for client sites.

**How Nitin can explain he worked on it:** "I built an HTML-to-app generator:
a stdlib html.parser extractor for title, headings, links, images and forms
with labels/required/type per field; type inference from input types to
Python types; and a code generator emitting a FastAPI app — Pydantic-style
models, one route per form honouring its action and method, requirements and
a generated README. The output is verified by compiling it in tests."

## Architecture
```
HTML -> parse_html (html.parser) -> Page(title, headings, links, forms)
     -> generate_app -> {app/main.py, app/models.py, README.md, ...}
     -> write_app(output_dir)
```
- `src/builder.py` — parser, type inference, generator, sample HTML.
- `src/demo.py` — parses the sample signup page and prints the generated app.
- `tests/` — 9 tests, including compiling the generated code.
- `notebook.ipynb` — explained walkthrough. FastAPI is only a dependency of
  the *generated* app, never of this builder.

## Run it
```bash
pip install -r requirements.txt
python -m src.demo
python -m unittest discover -s tests -v
```

## Credit
Inspiration: Instagram @jaggs.hq "30 AI Projects" list (reference only).
All code here is original; no third-party code was copied.
