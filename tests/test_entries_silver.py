import unittest

from soduco.devtools.entries_silver import MIN_PER_STRATUM, agreement_stratum, allocate, proposal


class AgreementStratumTest(unittest.TestCase):
    def test_three_methods(self):
        self.assertEqual(agreement_stratum({"nw": "a", "splink": "a", "dedupe": "a"}), "accord")
        self.assertEqual(agreement_stratum({"nw": None, "splink": None, "dedupe": None}), "accord-aucun")
        self.assertEqual(agreement_stratum({"nw": "a", "splink": None, "dedupe": "a"}), "sans-splink")
        self.assertEqual(agreement_stratum({"nw": "a", "splink": "b", "dedupe": "a"}), "majorite")
        self.assertEqual(agreement_stratum({"nw": None, "splink": "b", "dedupe": None}), "splink-seul")
        self.assertEqual(agreement_stratum({"nw": "a", "splink": "b", "dedupe": "c"}), "desaccord")
        self.assertEqual(agreement_stratum({"nw": "a", "splink": "b", "dedupe": None}), "desaccord")

    def test_two_methods_and_rescue(self):
        self.assertEqual(agreement_stratum({"nw": "a", "splink": "a"}), "accord")
        self.assertEqual(agreement_stratum({"nw": "a", "splink": None}), "nw-seul")
        self.assertEqual(agreement_stratum({"nw": "a", "splink": "b"}), "desaccord")
        self.assertEqual(agreement_stratum({"nw": None, "splink": "b"}, rescued=True), "rattrapage")


class ProposalTest(unittest.TestCase):
    def test_majority_single_none_and_tie(self):
        self.assertEqual(proposal({"nw": "a", "splink": "b", "dedupe": "a"}), ("a", ["dedupe", "nw"]))
        self.assertEqual(proposal({"nw": None, "splink": "b", "dedupe": None}), ("b", ["splink"]))
        self.assertEqual(proposal({"nw": None, "splink": None}), (None, ["nw", "splink"]))
        self.assertEqual(proposal({"nw": "a", "splink": "b"}), (None, []))


class AllocateTest(unittest.TestCase):
    def test_floor_cap_and_more_where_methods_disagree(self):
        sizes = allocate({"accord": 10000, "desaccord": 1000, "nw-seul": 3}, 150)
        self.assertEqual(sizes["nw-seul"], 3)
        self.assertGreaterEqual(sizes["desaccord"], MIN_PER_STRATUM)
        self.assertGreater(sizes["desaccord"] / 1000, sizes["accord"] / 10000)

    def test_rescue_gets_a_larger_floor(self):
        self.assertEqual(allocate({"accord": 10000, "rattrapage": 400}, 150)["rattrapage"], 20)


if __name__ == "__main__":
    unittest.main()
