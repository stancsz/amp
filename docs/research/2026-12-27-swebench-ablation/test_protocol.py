import unittest
from protocol import ARMS, Budget, CALLS, CASES, DORY_SHA, TOTAL, validate_identity, validate_pair, validate_selection


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.ids = [f"case-{i}" for i in range(CASES)]

    def test_selection(self):
        validate_selection(self.ids, {"old"})
        for ids, excluded in [(self.ids, set()), (self.ids, {self.ids[0]}), (self.ids[:-1], {"old"}),
                              (self.ids[:-1] + [self.ids[0]], {"old"})]:
            with self.assertRaises(ValueError):
                validate_selection(ids, excluded)

    def test_controller_symmetry(self):
        validate_pair({"task": "x"}, {"task": "x"})
        with self.assertRaises(ValueError):
            validate_pair({"task": "x"}, {"task": "y"})

    def test_identity(self):
        e = dict(run="r", case="c", arm="amp", step=0, packet_sha="p", model_sha=DORY_SHA,
                 architecture="dory2", loops=4, startup_sha="hash", gpu_layers=53)
        validate_identity(e, "r", "c", "amp", 0, "p")
        for field in e:
            broken = dict(e)
            del broken[field]
            with self.assertRaises(ValueError):
                validate_identity(broken, "r", "c", "amp", 0, "p")
        for count in (37, 52, 54):
            with self.assertRaises(ValueError):
                validate_identity(dict(e, gpu_layers=count), "r", "c", "amp", 0, "p")

    def test_budget(self):
        b = Budget(self.ids)
        for case in self.ids:
            for arm in ARMS:
                for step in range(CALLS):
                    b.reserve(case, arm, step)
        self.assertEqual(sum(b.used.values()), TOTAL)
        with self.assertRaises(ValueError):
            b.reserve(self.ids[0], ARMS[0], CALLS)
        with self.assertRaises(ValueError):
            b.reserve(self.ids[0], ARMS[0], 0)

    def test_prior_reservation_limits_both_arms(self):
        b = Budget(self.ids, {(self.ids[0], "amp"): 1})
        for arm in ARMS:
            self.assertEqual(b.remaining(self.ids[0], arm), 23)
            for step in range(23):
                b.reserve(self.ids[0], arm, step)
            with self.assertRaises(ValueError):
                b.reserve(self.ids[0], arm, 23)
        self.assertEqual(b.remaining(self.ids[1], "amp"), 24)


if __name__ == "__main__":
    unittest.main()
