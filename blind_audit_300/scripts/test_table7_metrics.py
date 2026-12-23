"""Synthetic unit tests for the Table 7 statistics. No audit files required."""

import json
import unittest

if __package__:
    from .table7_metrics import CODES, JUDGES, agreement, consensus, kappa_pairs, wilson_ci_95
else:
    from table7_metrics import CODES, JUDGES, agreement, consensus, kappa_pairs, wilson_ci_95


def row(sid, reference="Y", entity="Y"):
    ratings = [reference, "Y", "Y", entity, "Y"]
    if reference == "N":
        ratings[1:] = ["NA"] * 4
    return {"sample_id": sid, **dict(zip(JUDGES, ratings))}


class KappaTests(unittest.TestCase):
    def test_hand_worked_table(self):
        # Counts YY=3, YN=1, NY=2, NN=4. Marginals A=(4,6), B=(5,5).
        s = kappa_pairs("YYYYNNNNNN", "YYYNYYNNNN")
        self.assertEqual((s["n"], s["matches"]), (10, 7))
        self.assertEqual((s["po"], s["pe"], s["kappa"]), (0.7, 0.5, 0.4))
        self.assertEqual(s["matrix"]["Y"]["N"], 1)
        self.assertEqual(s["matrix"]["N"]["Y"], 2)
        self.assertEqual(s["matrix"]["NA"]["P"], 0)

    def test_equal_weight_for_all_five_labels(self):
        a = ["Y", "NA", "P", "N", "U"]
        b = ["Y", "NA", "N", "P", "U"]
        result = kappa_pairs(a, b)
        self.assertEqual(result["po"], 0.6)
        self.assertEqual(result["pe"], 0.2)
        self.assertEqual(result["kappa"], 0.5)
        self.assertEqual(result["matrix"]["P"]["N"], 1)
        self.assertEqual(kappa_pairs(a, a)["kappa"], 1)

    def test_edge_cases(self):
        self.assertEqual(kappa_pairs("YN", "NY")["kappa"], -1)
        self.assertEqual(kappa_pairs("YY", "NN")["kappa"], 0)
        self.assertEqual(kappa_pairs("YY", "YN")["kappa"], 0)
        for code in CODES:
            single = kappa_pairs([code], [code])
            self.assertEqual((single["po"], single["pe"]), (1, 1))
            self.assertIsNone(single["kappa"])
        empty = kappa_pairs([], [])
        for key in ("po", "pe", "kappa"):
            self.assertIsNone(empty[key])

    def test_invalid_pairs(self):
        with self.assertRaises(ValueError):
            kappa_pairs(["Y"], [])
        with self.assertRaises(ValueError):
            kappa_pairs([""], ["N"])


class AgreementTests(unittest.TestCase):
    def test_nested_views_and_diagnostics(self):
        # Include forced NA, eligibility disagreements, uncertainty and placeholders.
        a = [row(0, "N"), row(1, "N"), row(2, "U")]
        b = [row(0, "N"), row(1), row(2, "U")]
        for i, (x, y) in enumerate([
            ("NA", "NA"), ("NA", "P"), ("U", "U"), ("U", "N"),
            ("P", "P"), ("P", "N"), ("Y", "Y"), ("Y", "N")
        ], start=3):
            a.append(row(i, entity=x))
            b.append(row(i, entity=y))
        stats = agreement(a, b)
        self.assertEqual((stats["n"], stats["exact"], stats["exact_rate"]), (11, 6, 6 / 11))
        dim = stats["dimensions"]["judge_entity"]
        keys = ["full", "both_reference_y", "both_applicable", "both_resolved", "both_asserted"]
        self.assertEqual([dim[k]["n"] for k in keys], [11, 8, 6, 4, 2])
        self.assertEqual([dim[k]["matches"] for k in keys], [6, 4, 3, 2, 1])
        self.assertEqual(dim["both_ref_n"], 1)
        self.assertEqual(dim["na_mismatch"], 2)
        self.assertEqual(dim["u_any"], 2)
        self.assertEqual(dim["u_both"], 1)
        self.assertEqual(dim["p_mismatch"], 2)
        ref = stats["dimensions"]["judge_reference"]
        self.assertEqual([ref[k]["n"] for k in keys], [11, 11, 11, 10, 10])
        self.assertEqual(ref["full"]["matches"], 10)
        self.assertEqual(ref["full"]["matrix"]["N"]["Y"], 1)
        self.assertEqual(stats["dimensions"]["judge_type"]["full"]["matches"], 10)
        json.dumps(stats, allow_nan=False)

    def test_unknown_or_invalid_input(self):
        with self.assertRaises(ValueError):
            agreement([row(0)], [])
        with self.assertRaises(ValueError):
            agreement([row(0)], [row(1)])
        for bad in (row(0, "P"), row(0, entity="u"), dict(row(0), judge_span="P"),
                    dict(row(0, "N"), judge_type="N")):
            with self.assertRaises(ValueError):
                agreement([row(0)], [bad])
            with self.assertRaises(ValueError):
                consensus([bad])

    def test_empty_subset(self):
        result = agreement([], [])
        self.assertIsNone(result["exact_rate"])
        for d in result["dimensions"].values():
            self.assertEqual(d["full"]["n"], 0)
            self.assertIsNone(d["full"]["kappa"])
        json.dumps(result, allow_nan=False)


class FinalStatisticsTests(unittest.TestCase):
    def test_frozen_denominators(self):
        codes = ["Y", "Y", "N", "P", "P", "U", "NA"]
        stats = consensus([row(i, entity=c) for i, c in enumerate(codes)])
        d = stats["dimensions"]["judge_entity"]
        self.assertEqual(stats["n"], 7)
        self.assertEqual(d["counts"], dict(Y=2, N=1, P=2, U=1, NA=1))
        self.assertEqual((d["assert_n"], d["resolved_n"]), (3, 5))
        self.assertEqual((d["precision"], d["abstention"]), (2 / 3, 2 / 5))
        self.assertEqual(d["precision_ci"], wilson_ci_95(2, 3))
        self.assertEqual(d["abstention_ci"], wilson_ci_95(2, 5))
        for field in JUDGES[:2]:
            self.assertIsNone(stats["dimensions"][field]["abstention"])
            self.assertIsNone(stats["dimensions"][field]["abstention_ci"])
        self.assertEqual(stats["dimensions"]["judge_type"]["abstention"], 0)

    def test_no_applicable_or_asserted_rows(self):
        for rows in ([], [row(0, entity="U"), row(1, entity="NA")]):
            d = consensus(rows)["dimensions"]["judge_entity"]
            for key in ("precision", "precision_ci", "abstention", "abstention_ci"):
                self.assertIsNone(d[key])
        p_only = consensus([row(0, entity="P")])["dimensions"]["judge_entity"]
        self.assertEqual(p_only["abstention"], 1)
        self.assertIsNone(p_only["precision"])
        self.assertIsNone(p_only["precision_ci"])

    def test_wilson_reference_values(self):
        low, high = wilson_ci_95(5, 10)
        self.assertAlmostEqual(low, 0.236593090512564)
        self.assertAlmostEqual(high, 0.763406909487436)
        self.assertEqual(wilson_ci_95(0, 10)[0], 0)
        self.assertEqual(wilson_ci_95(10, 10)[1], 1)
        self.assertIsNone(wilson_ci_95(0, 0))
        with self.assertRaises(ValueError):
            wilson_ci_95(2, 1)


if __name__ == "__main__":
    unittest.main()
