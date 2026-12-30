import tempfile
import unittest
from pathlib import Path

from cli import knowledge


class KnowledgeSearchRegression(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write_document(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8-sig"))

    def test_unicode_exact_and_path_assisted_fuzzy_order(self):
        self.write_document("knowledge/beta.md", "before\r\nStraße beta\r\nafter")
        self.write_document("knowledge/STRASSE.md", "beta")
        self.write_document("decisions/beta.md", "Straße")
        self.write_document("knowledge/missing.md", "Straße")
        self.write_document("knowledge/strasse beta.md", "no query words here")

        results = knowledge.search(self.root, "STRASSE beta", "all", 8, 1)
        self.assertEqual(results, [
            {"path": str(self.root / path), "relative_path": path, "line": line, "excerpt": excerpt}
            for path, line, excerpt in (
                ("knowledge/beta.md", 2, [
                    {"line": 1, "text": "before"}, {"line": 2, "text": "Straße beta"},
                    {"line": 3, "text": "after"},
                ]),
                ("decisions/beta.md", 1, [{"line": 1, "text": "Straße"}]),
                ("knowledge/STRASSE.md", 1, [{"line": 1, "text": "beta"}]),
            )
        ])
        self.assertEqual(knowledge.search(self.root, "STRASSE beta", "all", 1, 1), results[:1])
        self.assertEqual(knowledge.search(self.root, "STRASSE beta", "decisions", 8, 1), results[1:2])

    def test_fuzzy_windows_do_not_make_cross_line_phrases_exact(self):
        self.write_document("knowledge/a.md", "one\ntwo\nthree\nfour\nBETA\nfive\nsix\nseven\nAlpha")
        self.write_document("knowledge/b.md", "Alpha\nBETA")
        self.write_document("knowledge/c.md", "before\u2028Alpha BETA\u2029after")
        self.write_document("knowledge/d.md", "Alpha\nBETA\nBETA")

        for query in ("alpha\nbeta", "alpha beta"):
            with self.subTest(query=query):
                hits = knowledge.search(self.root, query, "all", 8, 0)
                self.assertEqual([(hit["relative_path"], hit["line"]) for hit in hits], [
                    ("knowledge/c.md", 2), ("knowledge/b.md", 1), ("knowledge/d.md", 1),
                ])
                self.assertEqual(hits[0]["excerpt"], [{"line": 2, "text": "Alpha BETA"}])

    def test_single_word_search_sees_edits_and_rejects_path_only_hits(self):
        self.write_document("knowledge/beta.md", "alpha")
        self.assertEqual(knowledge.search(self.root, "beta", "all", 8, 1), [])
        self.write_document("knowledge/beta.md", "alpha\nBETA")
        self.assertEqual(knowledge.search(self.root, "beta", "all", 8, 0)[0]["line"], 2)
        self.assertEqual(knowledge.search(self.root, "  beta  ", "all", 8, 0)[0]["line"], 2)


if __name__ == "__main__":
    unittest.main()
