import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.builder import SAMPLE_HTML, generate_app, parse_html, write_app

def main():
    page = parse_html(SAMPLE_HTML)
    print(f"Title: {page.title}")
    print("Headings:", page.headings)
    print(f"Links: {page.links}  Images: {page.images}  Paragraphs: {page.paragraphs}")
    for form in page.forms:
        fields = ", ".join(f"{f.name}:{f.python_type}{'!' if f.required else ''}"
                           for f in form.fields)
        print(f"Form {form.name} {form.method.upper()} {form.action} -> {fields}")
    files = generate_app(page)
    print("\nGenerated files:", sorted(files))
    print("\n--- app/models.py ---\n" + files["app/models.py"])
    print("--- app/main.py ---\n" + files["app/main.py"])
    with tempfile.TemporaryDirectory() as tmp:
        written = write_app(page, os.path.join(tmp, "generated_app"))
        print(f"Wrote {len(written)} files to a temp generated_app/ (demo only)")

if __name__ == "__main__":
    main()
