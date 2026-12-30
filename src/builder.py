"""Website-to-app builder: parse an HTML file, extract its structure and
forms, and generate a FastAPI-style application scaffold (original code).

The generator itself uses only the stdlib html.parser. The generated app is
plain text output -- tested by compiling it -- so FastAPI is a dependency of
the generated app, never of this builder or its tests.
"""
from __future__ import annotations
import os, re
from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass
class FormField:
    name: str; input_type: str = "text"; required: bool = False; label: str = ""

    @property
    def python_type(self) -> str:
        return {"number": "float", "email": "str", "tel": "str", "date": "str",
                "checkbox": "bool", "password": "str", "url": "str"}.get(
                    self.input_type, "str")


@dataclass
class Form:
    name: str; action: str = ""; method: str = "get"; fields: list = field(default_factory=list)


@dataclass
class Page:
    title: str = ""; headings: list = field(default_factory=list)
    links: list = field(default_factory=list); images: list = field(default_factory=list)
    forms: list = field(default_factory=list); paragraphs: int = 0


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.page = Page(); self._capture = None; self._form = None; self._label_for = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title": self._capture = ("title", [])
        elif tag in ("h1", "h2", "h3"): self._capture = (tag, [])
        elif tag == "a" and a.get("href"): self.page.links.append(a["href"])
        elif tag == "img": self.page.images.append(a.get("src", ""))
        elif tag == "p": self.page.paragraphs += 1
        elif tag == "label" and a.get("for"): self._capture = ("label:" + a["for"], [])
        elif tag == "form":
            self._form = Form(name=a.get("id") or a.get("name") or
                              f"form{len(self.page.forms)+1}",
                              action=a.get("action", ""),
                              method=(a.get("method") or "get").lower())
            self.page.forms.append(self._form)
        elif tag in ("input", "select", "textarea") and self._form is not None:
            if a.get("name") and a.get("type", "text") not in ("submit", "button", "hidden"):
                self._form.fields.append(FormField(
                    name=re.sub(r"[^A-Za-z0-9_]", "_", a["name"]),
                    input_type=a.get("type", "text") if tag == "input" else tag,
                    required="required" in a))

    def handle_endtag(self, tag):
        if tag == "form": self._form = None
        if self._capture and (tag == self._capture[0] or
                              (self._capture[0].startswith("label:") and tag == "label")):
            kind, parts = self._capture; text = " ".join("".join(parts).split())
            if kind == "title": self.page.title = text
            elif kind.startswith("label:"): self._label_for[kind[6:]] = text
            elif text: self.page.headings.append((kind, text))
            self._capture = None

    def handle_data(self, data):
        if self._capture: self._capture[1].append(data)


def parse_html(html: str) -> Page:
    parser = _PageParser(); parser.feed(html); parser.close()
    for form in parser.page.forms:
        for f in form.fields:
            f.label = parser._label_for.get(f.name, "")
    return parser.page


def _model_name(form: Form) -> str:
    base = re.sub(r"[^A-Za-z0-9 ]", " ", form.name).title().replace(" ", "")
    if base.lower().endswith("form"): base = base[:-4]
    return (base or "Submission") + "Submission"


def _route_path(form: Form) -> str:
    action = (form.action or "").strip()
    if action.startswith("/") and "://" not in action:
        return action
    slug = re.sub(r"[^a-z0-9]+", "-", form.name.lower()).strip("-")
    return f"/{slug or 'submit'}"


def generate_app(page: Page, app_name: str = "generated-app") -> dict:
    """Return {relative_path: file_content} for a FastAPI-style scaffold."""
    models, routes, model_names = [], [], []
    for form in page.forms:
        model = _model_name(form); model_names.append(model)
        lines = [f"class {model}(BaseModel):",
                 f'    """Fields captured from the {form.name!r} form."""']
        if not form.fields:
            lines.append("    pass")
        for f in form.fields:
            default = "" if f.required else " = None"
            hint = f.python_type if f.required else f"Optional[{f.python_type}]"
            comment = f"  # {f.label}" if f.label else ""
            lines.append(f"    {f.name}: {hint}{default}{comment}")
        models.append("\n".join(lines))
        route = _route_path(form)
        routes.append(
            f'@app.{form.method if form.method in ("get","post","put","delete") else "post"}("{route}")\n'
            f"def submit_{re.sub(r'[^A-Za-z0-9_]', '_', form.name.lower())}(payload: {model}):\n"
            f'    """Handle submissions from the {form.name!r} form. TODO: persist."""\n'
            f"    return {{'status': 'received', 'data': payload.model_dump()}}")
    heading_list = "\n".join(f"#   {tag}: {text}" for tag, text in page.headings) or "#   (none)"
    main_py = (
        "# Generated by website-to-app-builder from " + (page.title or "an HTML page") + "\n"
        "# Headings found on the page:\n" + heading_list + "\n"
        "from fastapi import FastAPI\n"
        "from app.models import " + (", ".join(model_names) if model_names else "HealthResponse") + "\n\n"
        "app = FastAPI(title=" + repr(page.title or app_name) + ")\n\n\n"
        '@app.get("/health")\n'
        "def health():\n"
        '    return {"status": "ok"}\n\n\n'
    ) + "\n\n\n".join(routes) + "\n"
    models_py = ('"""Data models generated from HTML forms."""\n'
                 "from typing import Optional\n\nfrom pydantic import BaseModel\n\n\n"
                 + ("\n\n\n".join(models) if models else
                    "class HealthResponse(BaseModel):\n    status: str\n") + "\n")
    readme = f"""# {page.title or app_name}

Generated by **website-to-app-builder** from a static HTML page.

- Headings: {len(page.headings)} · Links: {len(page.links)} · Images: {len(page.images)}
- Forms converted to API endpoints: {len(page.forms)}
{chr(10).join(f"  - `{f.method.upper()} {_route_path(f)}` from form `{f.name}` "
               f"({len(f.fields)} fields) -> `{_model_name(f)}`" for f in page.forms)}

## Run the generated app
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
# then open http://127.0.0.1:8000/docs
```

## Next steps
Replace each TODO handler with real persistence, add authentication, and
validate fields beyond the types inferred from the HTML inputs.
"""
    return {"app/__init__.py": "", "app/main.py": main_py, "app/models.py": models_py,
            "README.md": readme, "requirements.txt": "fastapi\nuvicorn\npydantic\n",
            ".gitignore": "__pycache__/\n*.pyc\n.env\n"}


def write_app(page: Page, output_dir: str, app_name: str = "generated-app") -> list:
    written = []
    for rel, content in generate_app(page, app_name).items():
        path = os.path.join(output_dir, rel)
        os.makedirs(os.path.dirname(path) or output_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        written.append(path)
    return written


SAMPLE_HTML = """<!DOCTYPE html>
<html><head><title>Unwrapping AI — Workshop Signup</title></head>
<body>
  <h1>ML Workshop Signup</h1>
  <h2>Reserve your seat</h2>
  <p>One evening, hands-on.</p>
  <a href="/courses">All courses</a>
  <img src="banner.png" alt="Workshop banner">
  <form id="signup-form" action="/signup" method="post">
    <label for="full_name">Full name</label>
    <input name="full_name" type="text" required>
    <label for="email">Email</label>
    <input name="email" type="email" required>
    <input name="seats" type="number">
    <input name="newsletter" type="checkbox">
    <input type="submit" value="Book">
  </form>
  <form id="feedback" action="/feedback" method="post">
    <textarea name="message" required></textarea>
  </form>
</body></html>
"""
