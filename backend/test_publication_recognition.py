import unittest
from unittest.mock import patch

from bibliography import recognize_publication


class PublicationRecognitionTest(unittest.TestCase):
    title = "Matching local features across cameras"

    def candidate(self, suffix):
        return {"DOI": "10.1234/" + suffix, "type": "journal-article", "title": [self.title],
                "author": [{"family": "Zhang"}], "container-title": ["Example Journal"]}

    @patch("bibliography.metadata_from_provider")
    @patch("bibliography.json_response")
    def test_reference_doi_excluded_and_author_checked(self, search, lookup):
        search.return_value = {"message": {"items": [self.candidate("main")]}}
        text = self.title + " Wei Zhang1 Abstract. References DOI: 10.1234/wrong"
        records, certain = recognize_publication({"title": self.title}, text, "local file", [])
        self.assertTrue(certain)
        self.assertEqual(records[0]["doi"], "10.1234/main")
        lookup.assert_not_called()
        self.assertFalse(recognize_publication({"title": self.title}, self.title, "local file", [])[1])

    @patch("bibliography.json_response")
    def test_two_versions_require_choice(self, search):
        search.return_value = {"message": {"items": [self.candidate("a"), self.candidate("b")]}}
        records, certain = recognize_publication({"title": self.title}, self.title + " Wei Zhang", "", [])
        self.assertFalse(certain)
        self.assertEqual(len(records), 2)

    @patch("bibliography.fetch")
    @patch("bibliography.json_response")
    def test_arxiv_title_fallback_requires_author_and_full_title(self, search, fetch):
        search.return_value = {"message": {"items": []}}
        fetch.return_value = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
            <id>https://arxiv.org/abs/2509.12345v1</id><title>EditBench: Human Evaluation</title>
            <author><name>Jane Doe</name></author></entry></feed>"""
        index = {"title": "E DIT B ENCH : H UMAN E VALUATION", "author_line": "Jane Doe1,2"}
        rows, confident = recognize_publication(index, "", "", [])
        self.assertTrue(confident)
        self.assertEqual(rows[0]["arxiv_id"], "2509.12345v1")
        self.assertEqual(recognize_publication({**index, "author_line": "Other Author"}, "", "", []), ([], False))
