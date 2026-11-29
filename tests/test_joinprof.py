import unittest

from joinprof import check_join, profile_column

LEFT = [
    {"id": "1", "city": "cairo"},
    {"id": "2", "city": "giza"},
    {"id": "3", "city": "luxor"},
    {"id": "", "city": "unknown"},   # null key
    {"id": "9", "city": "aswan"},    # unmatched
]
RIGHT = [
    {"id": "1", "sales": "10"},
    {"id": "1", "sales": "20"},      # fan-out 2 on id=1
    {"id": "2", "sales": "5"},
    {"id": "3", "sales": "7"},
    {"id": "4", "sales": "8"},       # unmatched right
]


class TestProfileColumn(unittest.TestCase):
    def test_types(self):
        self.assertEqual(profile_column("a", ["1", "2", "3"]).guessed_type, "int")
        self.assertEqual(profile_column("a", ["1", "2.5"]).guessed_type, "float")
        self.assertEqual(profile_column("a", ["1", "x"]).guessed_type, "str")

    def test_nulls_and_uniqueness(self):
        p = profile_column("a", ["1", "2", "", "2"])
        self.assertEqual(p.nulls, 1)
        self.assertEqual(p.distinct, 2)
        self.assertAlmostEqual(p.uniqueness, 2 / 3)

    def test_empty_column(self):
        p = profile_column("a", [])
        self.assertEqual(p.rows, 0)
        self.assertEqual(p.null_rate, 0.0)


class TestCheckJoin(unittest.TestCase):
    def setUp(self):
        self.report = check_join(LEFT, RIGHT, ["id"])

    def test_match_counts(self):
        r = self.report
        self.assertEqual(r.left_key_nulls, 1)
        self.assertEqual(r.matched_left_rows, 3)      # ids 1,2,3
        self.assertEqual(r.matched_right_rows, 4)     # rows for ids 1(x2),2,3
        self.assertAlmostEqual(r.left_match_rate, 0.75)
        self.assertAlmostEqual(r.right_match_rate, 0.8)

    def test_fanout_and_estimate(self):
        r = self.report
        self.assertEqual(r.max_fanout, 2)
        self.assertAlmostEqual(r.avg_fanout, (2 + 1 + 1) / 3, places=4)
        # Inner join rows: id1->2, id2->1, id3->1 = 4.
        self.assertEqual(r.estimated_join_rows, 4)

    def test_unmatched_sample_and_warnings(self):
        r = self.report
        self.assertEqual(r.sample_unmatched_left, ["9"])
        self.assertTrue(any("null keys" in w for w in r.warnings))
        self.assertFalse(r.type_mismatch)

    def test_type_mismatch_detected(self):
        right = [{"id": "1a", "sales": "10"}]
        r = check_join(LEFT, right, ["id"])
        self.assertTrue(r.type_mismatch)
        self.assertTrue(any("type mismatch" in w for w in r.warnings))

    def test_numeric_int_float_is_compatible(self):
        right = [{"id": "1.0", "sales": "10"}]
        r = check_join(LEFT, right, ["id"])
        self.assertFalse(r.type_mismatch)  # int vs float both numeric

    def test_low_match_rate_warning(self):
        left = [{"id": "7"}, {"id": "8"}]
        r = check_join(left, RIGHT, ["id"])
        self.assertTrue(any("inner join would drop" in w for w in r.warnings))

    def test_missing_key_column_rejected(self):
        with self.assertRaises(ValueError):
            check_join(LEFT, RIGHT, ["nonexistent"])

    def test_composite_key(self):
        left = [{"a": "1", "b": "x"}, {"a": "1", "b": "y"}]
        right = [{"a": "1", "b": "x", "v": "1"}]
        r = check_join(left, right, ["a", "b"])
        self.assertEqual(r.matched_left_rows, 1)
        self.assertEqual(r.estimated_join_rows, 1)


if __name__ == "__main__":
    unittest.main()
