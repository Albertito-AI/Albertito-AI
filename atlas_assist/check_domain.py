import unittest
from domain import EXAMPLE, analyse


class CatalogueTests(unittest.TestCase):
    def test_variant_title(self):
        self.assertEqual(analyse(EXAMPLE)["first_20_pairs"][0]["reason"], "compare_sources")

    def test_doi_normalisation_and_conflict(self):
        a, b = EXAMPLE["records"]
        row = dict(b, doi="https://doi.org/10.0000/%44EMO", title="A different title")
        report = analyse({"records": [a, row]})
        self.assertEqual(report["first_20_pairs"][0]["reason"], "same_doi_check_titles")

    def test_different_identifiers_are_not_merged(self):
        a, b = EXAMPLE["records"]
        report = analyse({"records": [a, dict(b, doi="10.0000/new")]})
        self.assertEqual(report["first_20_pairs"][0]["reason"], "check_distinct_versions")

    def test_review_and_doi_issues(self):
        bad = dict(EXAMPLE["records"][0], doi="bad", review_status="source_inspected")
        self.assertEqual(len(analyse({"records": [bad]})["issues"][0]["flags"]), 2)

    def test_unspaced_titles_and_bounded_output(self):
        rows = [dict(EXAMPLE["records"][1], id=str(i), title="山中玉") for i in range(10)]
        report = analyse({"records": rows})
        self.assertEqual(report["candidate_count"], 45)
        self.assertEqual(len(report["first_20_pairs"]), 20)

    def test_unrelated_records(self):
        a, b = EXAMPLE["records"]
        self.assertEqual(analyse({"records": [a, dict(b, title="星際旅程")]})["candidate_count"], 0)
