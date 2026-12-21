import unittest
from dataclasses import replace
from pathlib import Path

from soduco.alignment.affinity import linked_segments
from soduco.alignment.nw import Params
from soduco.alignment.records import SOURCE_CANDIDATE, SOURCE_NW, SOURCE_NW_CONTEXT, SOURCE_SPLINK, SOURCE_SPLINK_RESCUE, Link, Record
from soduco.alignment.review import REASON_CANDIDATE, REASON_COMPETITION, REASON_CONTEXT, REASON_HOMONYM, review, review_output
from soduco.alignment.sections import align_sections, segment_entries


def records(side: str, texts: list[str]) -> list[Record]:
    """Une seule rubrique ; le SUBJ est le nom avant la virgule."""
    return [
        Record(
            document=f"{side}.csv",
            uuid=f"{side}{order}",
            order=order,
            page="1",
            section="vins",
            section_title="VINS",
            subj=text.split(",")[0],
            text=text,
            markdown=text,
            tagged_text="",
            section_uuid=f"{side}:vins",
        )
        for order, text in enumerate(texts)
    ]


def run(left, right, links, **options):
    segments = options.pop("segments") if "segments" in options else segment_entries(align_sections(left, right))
    params = Params(threshold=options.pop("low", 0.6), residual_threshold=0.85, subj_weight=0.5)
    return review(links, segments, params, **options)


class ReviewTests(unittest.TestCase):
    def test_close_homonym_is_flagged(self):
        left = records("g", ["Martin, rue A, 1.", "Martin, rue A, 2."])
        right = records("d", ["Martin, rue A, 1."])
        result = run(left, right, [Link("g0", "d0", 1.0, SOURCE_NW)])
        self.assertEqual(result.reviews["g0", "d0"].reasons, (REASON_HOMONYM,))
        self.assertEqual(result.reviews["g0", "d0"].level, 1)

    def test_distinct_pair_is_not_flagged(self):
        left = records("g", ["Martin, rue A, 1.", "Bernard, quai Voltaire, 30."])
        right = records("d", ["Martin, rue A, 1."])
        self.assertEqual(run(left, right, [Link("g0", "d0", 1.0, SOURCE_NW)]).reviews, {})

    def test_uncertain_context(self):
        left = records("g", ["Pagès, rue de l'Echiquier, 33."])
        right = records("d", ["Pagès, boulevard Montmartre, 14."])
        result = run(left, right, [Link("g0", "d0", 0.8, SOURCE_NW_CONTEXT)])
        self.assertEqual(result.reviews["g0", "d0"].reasons, (REASON_CONTEXT,))
        self.assertEqual(result.reviews["g0", "d0"].level, 1)
        self.assertEqual(run(left, right, [Link("g0", "d0", 0.6, SOURCE_NW_CONTEXT)]).reviews["g0", "d0"].level, 2)
        self.assertEqual(run(left, right, [Link("g0", "d0", 0.95, SOURCE_NW_CONTEXT)]).reviews, {})

    def test_splink_link_with_close_rivals(self):
        left, right = records("g", ["Tardieu, rue du Plâtre, 17."]), records("d", ["Tardieu, rue du Plâtre, 17."])
        found = run(left, right, [Link("g0", "d0", 0.99, SOURCE_SPLINK, competition=0.45)]).reviews
        self.assertEqual((found["g0", "d0"].reasons, found["g0", "d0"].level), ((REASON_COMPETITION,), 1))
        self.assertEqual(run(left, right, [Link("g0", "d0", 0.99, SOURCE_SPLINK, competition=0.95)]).reviews, {})

    def test_proposal_needs_mutual_best_free_partners_in_the_grey_zone(self):
        left = records("g", ["Pagès, rue de l'Echiquier, 33.", "Bernard, quai Voltaire, 30."])
        right = records("d", ["Pagès, boulevard Montmartre, 14.", "Bernard, quai Voltaire, 30."])
        result = run(left, right, [Link("g1", "d1", 1.0, SOURCE_NW)])
        self.assertEqual([(link.left_uuid, link.right_uuid, link.source) for link in result.candidates], [("g0", "d0", SOURCE_CANDIDATE)])
        self.assertEqual(result.reviews["g0", "d0"].reasons, (REASON_CANDIDATE,))
        self.assertEqual(result.reviews["g0", "d0"].level, 2)
        # Sous le seuil bas, déclarée sans correspondance, ou déjà appariée : pas de candidate.
        self.assertEqual(run(left, right, [Link("g1", "d1", 1.0, SOURCE_NW)], low=0.84).candidates, [])
        self.assertEqual(run(left, right, [Link("g1", "d1", 1.0, SOURCE_NW)], declared={"g0"}).candidates, [])
        self.assertEqual(run(left, right, [Link("g1", "d1", 1.0, SOURCE_NW), Link("g0", "d0", None, "manuel")]).candidates, [])

    def test_splink_proposals_follow_the_sections_linked_by_entries(self):
        names = ["Bernard", "Chaillou", "Dumont"]
        left = [
            replace(r, section="adresses")
            for r in records("g", [f"{n}, rue A, 1." for n in names] + ["Pagès, rue Papillon, 33.", "Zoé, quai C, 9."])
        ]
        right = [
            replace(r, section="liste")
            for r in records("d", [f"{n}, rue A, 1." for n in names] + ["Pagès, rue Papillon, 4.", "Zoé, quai C, 9."])
        ]
        by_uuid = [{r.uuid: r for r in side} for side in (left, right)]
        links = [Link(f"g{i}", f"d{i}", 0.99, SOURCE_SPLINK, competition=0.99) for i in range(3)]
        sections = align_sections(left, right)
        self.assertEqual(sections.groups, [])  # titres trop différents
        found = {
            suffix: review_output(Path(f"A__B{suffix}"), links, *by_uuid, sections).candidates for suffix in (".splink.csv", ".nw.csv")
        }
        self.assertEqual([(c.left_uuid, c.right_uuid) for c in found[".splink.csv"]], [("g3", "d3"), ("g4", "d4")])
        self.assertEqual(found[".nw.csv"], [])
        # Deux liens ne suffisent pas ; un lien du rattrapage ne compte pas.
        rescued = links[:2] + [Link("g2", "d2", 0.99, SOURCE_SPLINK_RESCUE)]
        self.assertEqual(linked_segments(rescued, *by_uuid), [])

    def test_mutual_best_is_judged_across_segments(self):
        left = records("g", ["Pagès, rue de l'Echiquier, 33."])
        far, near = records("d", ["Pagès, boulevard Montmartre, 14.", "Pagès, rue de l'Echiquier, 5."])
        found = run(left, [far, near], [], segments=[(left, [far]), (left, [near])], low=0.5).candidates
        self.assertNotIn("d0", [c.right_uuid for c in found])

    def test_no_proposal_above_the_residual_threshold(self):
        left = records("g", ["Bernard, quai Voltaire, 30."])
        right = records("d", ["Bernard, quai Voltaire, 30."])
        self.assertEqual(run(left, right, []).candidates, [])


if __name__ == "__main__":
    unittest.main()
