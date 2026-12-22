import unittest

from update import OWNER, eligible, languages, projects, replace


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.repo = dict(name="sample", owner={"login": OWNER}, visibility="public",
                         fork=False, private=False, language=None, description=None,
                         created_at="2026-01-01", stargazers_count=0, default_branch="main")

    def test_visibility(self):
        self.assertTrue(eligible(self.repo))
        for change in [dict(name=OWNER.lower()), dict(private=True), dict(fork=True),
                       dict(visibility="internal"), dict(owner={"login": "other"})]:
            self.assertFalse(eligible(self.repo | change))

    def test_new_project_and_escaping(self):
        text = projects({1: self.repo | dict(description="x|y\n<img> [link](url) @tag")})
        self.assertIn("More projects", text)
        self.assertIn("/sample)", text)
        self.assertNotIn("<img>", text)
        self.assertNotIn("[link]", text)
        self.assertNotIn("@tag", text)
        self.assertEqual(text.splitlines()[-1].count("|"), 5)

    def test_featured_rename_and_removal(self):
        text = projects({1167167753: self.repo | dict(name="renamed", stargazers_count=9)})
        self.assertIn("/renamed/releases", text)
        self.assertIn("★ 9", text)
        self.assertNotIn("Smutek Blog", text)
        blog = projects({1393355794: self.repo | dict(name="Smutek_Website")})
        self.assertIn("Smutek 博客 / Smutek Blog", blog)
        self.assertIn(f"/{OWNER}/Smutek_Website/blob/main/docs/DEPLOYMENT.md", blog)
        self.assertNotIn("StudyTrack", projects({}))

    def test_languages(self):
        self.assertEqual(languages({}), "")
        self.assertIn("Swift 75.0%", languages({"Swift": 3, "Java": 1}))

    def test_repeat_and_boundary(self):
        source = "before<!-- x:start -->old<!-- x:end -->after"
        result = replace(source, "x", "new")
        self.assertEqual(result, replace(result, "x", "new"))
        self.assertTrue(result.startswith("before") and result.endswith("after"))
        with self.assertRaises(ValueError):
            replace(source, "missing", "new")
