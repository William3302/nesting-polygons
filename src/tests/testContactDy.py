import random
import unittest

from src.contact import computeContactDy


class TestComputeContactDy(unittest.TestCase):
    def test_step_up_ceiling_left_tooth_no_phantom_ramp(self):
        # Professor's ASCII art:
        #        b-------c-----
        #        |
        #        |
        # ------a
        # Old keep='max' dropped a=(10,2), turning [0,10] into a diagonal ramp
        # from (0,2) to (10,6), which falsely raised the ceiling at x=5 to y=4.
        ceiling = [(0, 2), (10, 2), (10, 6), (20, 6)]
        floor_left = [(4, 10), (5, 8), (6, 10)]
        self.assertAlmostEqual(computeContactDy(ceiling, floor_left), -6.0)

    def test_step_up_ceiling_right_tooth_no_cut_corner(self):
        # Dropping b=(10,6) would turn [10,20] into a diagonal from (10,2) to (20,6),
        # understating the ceiling at x=15 as y=4 and causing physical overlap.
        ceiling = [(0, 2), (10, 2), (10, 6), (20, 6)]
        floor_right = [(14, 10), (15, 8), (16, 10)]
        self.assertAlmostEqual(computeContactDy(ceiling, floor_right), -2.0)

    def test_step_up_ceiling_at_wall(self):
        ceiling = [(0, 2), (10, 2), (10, 6), (20, 6)]
        floor_wall = [(9, 10), (10, 8), (11, 10)]
        self.assertAlmostEqual(computeContactDy(ceiling, floor_wall), -2.0)

    def test_step_down_ceiling_both_sides(self):
        ceiling = [(0, 6), (10, 6), (10, 2), (20, 2)]
        floor_left = [(4, 10), (5, 8), (6, 10)]
        floor_right = [(14, 10), (15, 8), (16, 10)]
        floor_wall = [(9, 10), (10, 8), (11, 10)]
        self.assertAlmostEqual(computeContactDy(ceiling, floor_left), -2.0)
        self.assertAlmostEqual(computeContactDy(ceiling, floor_right), -6.0)
        self.assertAlmostEqual(computeContactDy(ceiling, floor_wall), -2.0)

    def test_step_in_floor_both_directions(self):
        # Floor steps from y=10 down to y=6 at x=10; ceiling tooth at x=5 (y=4)
        # must drop 6 units (10 - 4), not 4 units (phantom ramp from keep='min').
        floor = [(0, 10), (10, 10), (10, 6), (20, 6)]
        ceil_left = [(4, 0), (5, 4), (6, 0)]
        ceil_right = [(14, 0), (15, 4), (16, 0)]
        ceil_wall = [(9, 0), (10, 4), (11, 0)]
        self.assertAlmostEqual(computeContactDy(ceil_left, floor), -6.0)
        self.assertAlmostEqual(computeContactDy(ceil_right, floor), -2.0)
        self.assertAlmostEqual(computeContactDy(ceil_wall, floor), -2.0)

    def test_coincident_steps_all_four_combinations(self):
        # Ceiling steps between y=2 and y=6 at x=10; floor steps between y=1 and y=5 at x=10.
        # True contact at x=10 is always max(ceiling) - min(floor) = 6 - 1 = 5.0 (dy = +5.0).
        ceilings = [
            [(0, 2), (10, 2), (10, 6), (20, 6)],  # up
            [(0, 6), (10, 6), (10, 2), (20, 2)],  # down
        ]
        floors = [
            [(0, 1), (10, 1), (10, 5), (20, 5)],  # up
            [(0, 5), (10, 5), (10, 1), (20, 1)],  # down
        ]
        for c in ceilings:
            for f in floors:
                self.assertAlmostEqual(computeContactDy(c, f), 5.0)

    def test_three_point_vertical_finger(self):
        # Thin spike at x=10 reaching y=6, surrounded by flat y=2 on both sides.
        ceiling = [(0, 2), (10, 2), (10, 6), (10, 2), (20, 2)]
        floor_wide = [(0, 8), (20, 8)]
        floor_left = [(4, 8), (6, 8)]
        floor_right = [(14, 8), (16, 8)]
        self.assertAlmostEqual(computeContactDy(ceiling, floor_wide), -2.0)
        self.assertAlmostEqual(computeContactDy(ceiling, floor_left), -6.0)
        self.assertAlmostEqual(computeContactDy(ceiling, floor_right), -6.0)

    def test_disjoint_and_single_point_overlap(self):
        c = [(0, 0), (10, 0)]
        f_disjoint = [(11, 5), (20, 5)]
        self.assertIsNone(computeContactDy(c, f_disjoint))

        f_touch = [(10, 5), (20, 5)]
        self.assertAlmostEqual(computeContactDy(c, f_touch), -5.0)

        # Single-x vertical wall meeting a horizontal segment
        c_wall = [(5, 0), (5, 4)]
        f_flat = [(0, 10), (10, 10)]
        self.assertAlmostEqual(computeContactDy(c_wall, f_flat), -6.0)

    def test_slanted_segments_exact_contact(self):
        # Ceiling rises from (0, 0) to (10, 10); floor drops from (0, 20) to (10, 10)
        ceiling = [(0, 0), (10, 10)]
        floor = [(0, 20), (10, 10)]
        self.assertAlmostEqual(computeContactDy(ceiling, floor), 0.0)

        # Partial x-overlap where floor starts inside ceiling's first segment
        ceiling2 = [(0, 0), (10, 10), (20, 0)]
        floor2 = [(5, 15), (15, 15)]
        # Peak of ceiling at x=10 has y=10; floor at x=10 has y=15 => gap=5 => dy=-5
        self.assertAlmostEqual(computeContactDy(ceiling2, floor2), -5.0)

    def test_random_step_polylines_against_segment_bruteforce(self):
        rng = random.Random(42)

        def random_joint(x_start, n_steps, y_lo, y_hi):
            x = x_start
            pts = [(x, rng.uniform(y_lo, y_hi))]
            for _ in range(n_steps):
                if rng.random() < 0.35:
                    # vertical step at same x
                    pts.append((x, rng.uniform(y_lo, y_hi)))
                else:
                    x += rng.randint(1, 5)
                    pts.append((x, rng.uniform(y_lo, y_hi)))
            return pts

        def brute_contact_dy(c_pts, f_pts):
            # Exact segment-vs-segment minimum gap over all pairs of segments
            c_segs = [(c_pts[i], c_pts[i + 1]) for i in range(len(c_pts) - 1)]
            f_segs = [(f_pts[i], f_pts[i + 1]) for i in range(len(f_pts) - 1)]
            best = None

            def eval_y(seg, x, want_max):
                (x0, y0), (x1, y1) = seg
                if x0 == x1:
                    return max(y0, y1) if want_max else min(y0, y1)
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

            for cs in c_segs:
                cx0, cx1 = cs[0][0], cs[1][0]
                for fs in f_segs:
                    fx0, fx1 = fs[0][0], fs[1][0]
                    lo = max(cx0, fx0)
                    hi = min(cx1, fx1)
                    if lo > hi:
                        continue
                    for x in (lo, hi):
                        gap = eval_y(fs, x, want_max=False) - eval_y(cs, x, want_max=True)
                        if best is None or gap < best:
                            best = gap
            return None if best is None else -best

        for _ in range(150):
            c = random_joint(rng.randint(-10, 10), rng.randint(3, 15), 0.0, 10.0)
            f = random_joint(rng.randint(-10, 10), rng.randint(3, 15), 10.0, 20.0)
            got = computeContactDy(c, f)
            exp = brute_contact_dy(c, f)
            if exp is None:
                self.assertIsNone(got)
            else:
                self.assertIsNotNone(got)
                self.assertAlmostEqual(got, exp, places=9)


if __name__ == '__main__':
    unittest.main()
