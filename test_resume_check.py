import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import resume_check as rc

GOOD = """Priya Nair
priya.nair@example.com
+91 98765 43210

Summary
Backend engineer.

Experience
Senior engineer, Acme, 2021 to now

Education
B.E. Computer Science

Skills
python postgres docker

Projects
Settlement service
"""


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.resume = os.path.join(self.dir, "resume.txt")
        self.job = os.path.join(self.dir, "job.txt")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, path, text):
        with io.open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = rc.main(list(args))
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 2
        return code, out.getvalue(), err.getvalue()


class TestClean(Case):
    def test_clean_resume(self):
        self.write(self.resume, GOOD)
        code, out, err = self.run_cli("check", self.resume)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("sections found: summary, experience, education, skills, projects", out)
        self.assertTrue(out.rstrip().endswith("0 findings"))

    def test_line_count(self):
        self.write(self.resume, GOOD)
        _, out, _ = self.run_cli("check", self.resume)
        self.assertIn(": %d lines" % len(GOOD.splitlines()), out)


class TestFindings(Case):
    def test_missing_contact(self):
        self.write(self.resume, GOOD.replace("priya.nair@example.com\n", "").replace("+91 98765 43210\n", ""))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertIn("MISSING CONTACT: no email address", out)
        self.assertIn("MISSING CONTACT: no phone number", out)

    def test_missing_section(self):
        self.write(self.resume, GOOD.replace("Projects\nSettlement service\n", ""))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertIn("MISSING SECTION: no PROJECTS heading", out)

    def test_table_pipes(self):
        self.write(self.resume, GOOD.replace("Senior engineer, Acme, 2021 to now", "2021 | Acme | Senior"))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertIn("table pipes", out)

    def test_column_layout(self):
        self.write(self.resume, GOOD.replace("python postgres docker", "python   postgres   docker"))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertIn("column layout", out)

    def test_bullet_glyph(self):
        self.write(self.resume, GOOD.replace("Settlement service", "\u2022 Settlement service"))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertIn("decorative bullet", out)

    def test_hyphen_bullet_is_fine(self):
        self.write(self.resume, GOOD.replace("Settlement service", "- Settlement service"))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertNotIn("decorative bullet", out)

    def test_finding_count_line(self):
        self.write(self.resume, GOOD.replace("2021 to now", "2021 | now"))
        _, out, _ = self.run_cli("check", self.resume)
        self.assertTrue(out.rstrip().endswith("1 finding"))


class TestKeywords(Case):
    def test_keyword_coverage(self):
        self.write(self.resume, GOOD)
        self.write(
            self.job,
            "Backend engineer, payments.\nWrite python services.\nOur stack: python, postgres, docker.\n"
            "Terraform for infrastructure; terraform modules preferred.\n",
        )
        code, out, _ = self.run_cli("check", self.resume, "--job", self.job)
        self.assertEqual(code, 0)
        self.assertIn("keywords: 1 of 2 from the job posting appear (50%), missing: terraform", out)

    def test_no_job_no_keyword_line(self):
        self.write(self.resume, GOOD)
        _, out, _ = self.run_cli("check", self.resume)
        self.assertNotIn("keywords:", out)

    def test_keyword_counts_repeats_only(self):
        self.assertEqual(rc.keywords("python once only"), [])
        self.assertEqual(rc.keywords("python python docker docker docker"), ["docker", "python"])

    def test_trailing_period_stripped(self):
        self.assertIn("docker", rc.keywords("docker. docker."))


class TestErrors(Case):
    def test_missing_resume(self):
        code, _, err = self.run_cli("check", os.path.join(self.dir, "nope.txt"))
        self.assertEqual(code, 2)
        self.assertIn("no resume file", err)

    def test_empty_resume(self):
        self.write(self.resume, "   \n\n")
        code, _, err = self.run_cli("check", self.resume)
        self.assertEqual(code, 2)
        self.assertIn("is empty", err)

    def test_missing_job(self):
        self.write(self.resume, GOOD)
        code, _, err = self.run_cli("check", self.resume, "--job", os.path.join(self.dir, "nope.txt"))
        self.assertEqual(code, 2)
        self.assertIn("no job posting file", err)

    def test_no_command(self):
        code, _, err = self.run_cli()
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
