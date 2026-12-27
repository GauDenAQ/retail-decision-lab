"""Independent small-population enumeration and exact checks at the protocol boundary."""

from decimal import Decimal, localcontext
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
import unittest

from .exact import (
    GRID, N, NULL, SIZE, bin_cdf, collision, count_case, hyper_cdf, quick, report,
    upper_binomial, upper_population,
)


class FiniteTests(unittest.TestCase):
    def test_subsets_and_uniform_coverage(self):
        for total in range(1, 10):
            for size in range(1, total+1):
                subsets = list(combinations(range(total), size))
                endpoints = [upper_population(total, size, k) for k in range(size+1)]
                self.assertEqual(endpoints, sorted(endpoints))
                for affected in range(total+1):
                    successes = [sum(i < affected for i in group) for group in subsets]
                    for x in range(size+1):
                        num, den = hyper_cdf(total, size, affected, x)
                        empirical = sum(h <= x for h in successes)
                        self.assertEqual((num, den), (empirical, len(subsets)))
                        self.assertEqual(affected <= endpoints[x], 20*empirical > len(subsets))
                    misses = sum(endpoints[s] < affected for s in successes)
                    self.assertLessEqual(20*misses, len(subsets))

    def test_equality_and_published_example(self):
        # 19 affected of 20, one draw, no hit: the exact probability is exactly .05.
        self.assertEqual(hyper_cdf(20, 1, 19, 0), (1, 20))
        self.assertEqual(upper_population(20, 1, 0), 18)
        # Scholz (2007), section 6.1, 2,500 items, 50 draws, 11 affected observed.
        self.assertEqual(upper_population(2500, 50, 11), 841)

    def test_binomial_by_direct_sum(self):
        for n in range(1, 15):
            for p in (0, 1, 12, 19, 20):
                expected = 0
                for i in range(n+1):
                    expected += comb(n, i)*p**i*(20-p)**(n-i)
                    self.assertEqual(bin_cdf(n, i, p, 20), (expected, 20**n))
        self.assertEqual(upper_binomial(1, 0), (19*GRID//20-1, 19*GRID//20))

    def test_collisions_by_ordered_tuples(self):
        for n in range(1, 7):
            for k in range(1, n+1):
                seqs = product(range(n), repeat=k)
                repeated = sum(len(set(row)) < k for row in seqs)
                self.assertEqual(collision(n, k), (repeated, n**k))
        self.assertEqual(quick(1, 20), "undetermined")

    def test_protocol_edges_with_independent_inversion(self):
        # Direct combination sums bypass the successive term recurrence.
        denominator = comb(N, SIZE)
        for k, last in ((38, 99_025_734), (39, 101_268_007)):
            p_num = sum(comb(SIZE, j)*19**(SIZE-j) for j in range(k+1))
            self.assertEqual(bin_cdf(SIZE, k, 1, 20), (p_num, 20**SIZE))
            self.assertEqual(20*p_num <= 20**SIZE, k == 38)
            self.assertEqual(upper_population(N, SIZE, k), last)
            for affected in (NULL, last, last+1):
                numerator = sum(comb(affected, i)*comb(N-affected, SIZE-i) for i in range(k+1))
                self.assertEqual(hyper_cdf(N, SIZE, affected, k), (numerator, denominator))
                self.assertEqual(20*numerator <= denominator, affected > last)
            lo, hi = upper_binomial(SIZE, k)
            self.assertEqual(hi-lo, 1)
            with localcontext() as ctx:
                ctx.prec = 72
                for point in (lo, hi):
                    p = Decimal(point)/GRID
                    cdf = sum(comb(SIZE, i)*p**i*(1-p)**(SIZE-i) for i in range(k+1))
                    self.assertEqual(cdf > Decimal("0.05"), point == lo)

    def test_counts_at_support_edges(self):
        last = count_case(SIZE)
        self.assertEqual(last["finite_hypergeometric"]["upper95_K"], N)
        self.assertIsNone(last["finite_hypergeometric"]["left_at_K_plus_one"])
        self.assertEqual(last["protocol_binomial"]["upper95_bracket"], ["1", "1"])
        self.assertEqual(hyper_cdf(N, SIZE, NULL, 0), (comb(N-NULL, SIZE), comb(N, SIZE)))
        self.assertEqual(hyper_cdf(N, SIZE, NULL, SIZE-1)[0], comb(N, SIZE)-comb(NULL, SIZE))

    def test_uniform_positions_do_not_imply_simple_random_sampling(self):
        # One of 20 equally likely disjoint blocks of two. Randomize order.
        # All 40 codes have uniform marginals in both positions, and no repeats.
        pairs = [(i, i+1) for i in range(0, 40, 2)]
        draws = pairs + [(j, i) for i, j in pairs]
        for position in (0, 1):
            self.assertEqual(sorted(draw[position] for draw in draws), list(range(40)))
        self.assertTrue(all(i != j for i, j in draws))
        misses = sum(min(a, b) >= 2 for a, b in draws)
        self.assertEqual(misses, 38)
        a, b = hyper_cdf(40, 2, 2, 0)
        self.assertNotEqual(misses*b, len(draws)*a)
        # At the actual design scale the same construction can pass at 95%.
        total_blocks = N//SIZE
        affected_blocks = NULL//SIZE
        self.assertEqual(20*(total_blocks-affected_blocks), 19*total_blocks)

    def test_agreement_is_specific_to_this_design(self):
        # 10 draws out of 20, 5 affected, no hits.
        a, b = hyper_cdf(20, 10, 5, 0)
        c, d = bin_cdf(10, 0, 1, 4)
        self.assertTrue(20*a <= b)
        self.assertTrue(20*c > d)

    def test_invalid_counts_and_parameters(self):
        for k in (-1, True, 1001, 38.0, None, "38"):
            with self.assertRaises(ValueError):
                count_case(k)
        for args in ((10, 11, 1, 0), (10, 2, 11, 0), (10, 2, -1, 0), (10, 2, 1, 3)):
            with self.assertRaises(ValueError):
                hyper_cdf(*args)

    def test_archived_calculation_and_all_cutoffs(self):
        stored = Path(__file__).with_name("evidence.json").read_bytes()
        data = report()
        self.assertEqual(data, json.loads(stored))
        row = data["sweep"]
        self.assertEqual(row["counts"], 1001)
        self.assertEqual(row["disagreements"], 0)
        self.assertEqual(row["inconclusive_quick_checks"], 0)
        self.assertEqual(row["binomial_cutoff"], 38)
        self.assertEqual(row["hypergeometric_cutoff"], 38)
        self.assertLess(Decimal(row["max_abs_tail_difference"]), Decimal("6.33e-8"))
        self.assertLess(Decimal(data["collision_probability_if_iid"]),
                        Decimal(data["collision_union_bound"]))


if __name__ == "__main__":
    unittest.main()
