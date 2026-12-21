import unittest

from soduco.devtools.chain_audit import CONFIRMED, CONTRADICTED, DIRECT_ONLY, THROUGH_ONLY, chain_cases


class ChainCasesTest(unittest.TestCase):
    def test_each_case(self):
        first = {"a1": "b1", "a2": "b2", "a3": "b3", "a4": "b4"}
        second = {"b1": "c1", "b2": "c2", "b3": "c3"}
        direct = {"a1": "c1", "a2": "c9", "a5": "c5", "a4": "c4"}
        self.assertEqual(
            chain_cases(first, second, direct),
            {"a1": CONFIRMED, "a2": CONTRADICTED, "a3": THROUGH_ONLY, "a4": DIRECT_ONLY, "a5": DIRECT_ONLY},
        )

    def test_entry_without_any_link_to_the_last_edition_is_left_out(self):
        self.assertEqual(chain_cases({"a1": "b1"}, {}, {}), {})


if __name__ == "__main__":
    unittest.main()
