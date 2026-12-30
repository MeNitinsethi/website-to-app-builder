import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.builder import SAMPLE_HTML, generate_app, parse_html, write_app

class TestBuilder(unittest.TestCase):
    def setUp(self): self.page = parse_html(SAMPLE_HTML)
    def test_extracts_structure(self):
        self.assertEqual(self.page.title, "Unwrapping AI — Workshop Signup")
        self.assertIn(("h1", "ML Workshop Signup"), self.page.headings)
        self.assertEqual(self.page.links, ["/courses"])
        self.assertEqual(self.page.images, ["banner.png"])
    def test_extracts_forms_and_fields(self):
        self.assertEqual(len(self.page.forms), 2)
        signup = self.page.forms[0]
        self.assertEqual([f.name for f in signup.fields],
                         ["full_name", "email", "seats", "newsletter"])
        self.assertTrue(signup.fields[0].required)
        self.assertEqual(signup.fields[0].label, "Full name")
    def test_field_type_mapping(self):
        types = {f.name: f.python_type for f in self.page.forms[0].fields}
        self.assertEqual(types["seats"], "float"); self.assertEqual(types["newsletter"], "bool")
    def test_generated_files_and_valid_python(self):
        files = generate_app(self.page)
        self.assertTrue({"app/main.py","app/models.py","README.md",
                         "requirements.txt"} <= set(files))
        compile(files["app/main.py"], "main.py", "exec")
        compile(files["app/models.py"], "models.py", "exec")
    def test_generated_models_and_routes(self):
        files = generate_app(self.page)
        self.assertIn("class SignupSubmission(BaseModel)", files["app/models.py"])
        self.assertIn("full_name: str", files["app/models.py"])
        self.assertIn("seats: Optional[float] = None", files["app/models.py"])
        self.assertIn('@app.post("/signup")', files["app/main.py"])
        self.assertIn('@app.post("/feedback")', files["app/main.py"])
    def test_generated_readme_describes_endpoints(self):
        readme = generate_app(self.page)["README.md"]
        self.assertIn("POST /signup", readme); self.assertIn("uvicorn", readme)
    def test_write_app_to_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = write_app(self.page, os.path.join(tmp, "out"))
            self.assertEqual(len(written), 6)
            self.assertTrue(os.path.exists(os.path.join(tmp, "out", "app", "main.py")))
    def test_page_without_forms_still_generates(self):
        files = generate_app(parse_html("<title>Hi</title><h1>Hello</h1>"))
        compile(files["app/main.py"], "main.py", "exec")
        self.assertIn("HealthResponse", files["app/models.py"])
    def test_submit_and_hidden_inputs_ignored(self):
        html = ('<form id="x"><input name="a"><input type="hidden" name="secret">'
                '<input type="submit" value="Go"></form>')
        page = parse_html(html)
        self.assertEqual([f.name for f in page.forms[0].fields], ["a"])

if __name__ == "__main__": unittest.main()
