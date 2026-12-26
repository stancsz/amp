import unittest

from replay import canonical, route


class CanonicalTests(unittest.TestCase):
    def test_unique_sibling(self):
        self.assertEqual(canonical("pkg/monoms.py", {"pkg/monomials.py"}), "pkg/monomials.py")

    def test_ambiguous_sibling(self):
        self.assertIsNone(canonical("pkg/readr.py", {"pkg/reader.py", "pkg/readerx.py"}))

    def test_no_cross_directory_or_extension(self):
        self.assertIsNone(canonical("pkg/readr.py", {"other/reader.py", "pkg/reader.txt"}))

    def test_existing_and_unsafe(self):
        for path in ("pkg/reader.py", "../pkg/readr.py", "/pkg/readr.py",
                     "pkg/.git/readr.py", "pkg\\readr.py", "pkg//readr.py", ""):
            self.assertIsNone(canonical(path, {"pkg/reader.py"}))

    def test_never_route_mutations_or_other_errors(self):
        for op in ("replace", "create", "test", "search", "list"):
            self.assertIsNone(route({"op": op, "path": "pkg/readr.py"},
                                    {"error": "FileNotFoundError"}, {"pkg/reader.py"}))
        self.assertIsNone(route({"op": "read", "path": "pkg/readr.py"},
                                {"error": "PermissionError"}, {"pkg/reader.py"}))

    def test_similarity_cannot_establish_intent(self):
        # A unique spelling match can still be a semantically unrelated file.
        self.assertEqual(canonical("pkg/readme.py", {"pkg/reader.py"}), "pkg/reader.py")


if __name__ == "__main__":
    unittest.main()
