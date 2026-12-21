import io
from itertools import product
import json
import random
import unittest

from cartesian_support import group_supports, groups_from_json, main, support_signature


def explicit_support(widths, rows):
    """Slow reference: materialize all labeled tuples, not a mask signature."""
    return frozenset(
        (label, *value)
        for label, masks in rows.items()
        for value in product(*(range(width) for width in widths))
        if all(mask & (1 << p) for p, mask in zip(value, masks))
    )


def explicit_groups(widths, supports):
    classes = {}
    for name in sorted(supports):
        classes.setdefault(explicit_support(widths, supports[name]), []).append(name)
    return [{"representative": group[0], "members": group} for group in classes.values()]


class CartesianSupportTests(unittest.TestCase):
    def test_toy_and_order(self):
        entries = {
            "z-twin": {"zero": [0, 3], "north": [5, 1]},
            "Q-distinct": {"north": [5, 2]},
            "A": {"north": [5, 1]},
        }
        expected = [{"representative": "A", "members": ["A", "z-twin"]},
                    {"representative": "Q-distinct", "members": ["Q-distinct"]}]
        self.assertEqual(group_supports([3, 2], entries), expected)
        self.assertEqual(group_supports([3, 2], dict(reversed(tuple(entries.items())))), expected)

    def test_zero_dimensions_and_empty_axes(self):
        self.assertEqual(support_signature([], {"present": []}), (("present", ()),))
        self.assertNotEqual(support_signature([], {"present": []}), support_signature([], {}))
        self.assertEqual(group_supports([3, 0], {"a": {}, "b": {"present": [4, 0]}}),
                         [{"representative": "a", "members": ["a", "b"]}])
        self.assertEqual(group_supports([1], {}), [])

    def test_wide_masks_and_exact_labels(self):
        mask = 1 << 255
        self.assertEqual(support_signature([256], {"": [mask]}), (("", (mask,)),))
        self.assertNotEqual(support_signature([256], {"é": [mask]}), support_signature([256], {"e\u0301": [mask]}))

    def test_invalid_inputs(self):
        for widths, rows in [
            ([True], {"x": [0]}), ([1], {"x": [True]}), ([1], {"x": [2]}),
            ([1], {"x": [-1]}), ([2], {"x": []}), ([2], {1: [1]}),
            ([1, 1], {"x": [0, 2]}), ("2", {"x": [0]}), ([-1], {"x": [0]}),
        ]:
            with self.subTest(widths=widths, rows=rows), self.assertRaises(ValueError):
                support_signature(widths, rows)
        with self.assertRaises(ValueError):
            group_supports([2], {1: {"x": [1]}})
        with self.assertRaises(ValueError):
            groups_from_json('{"widths":[1],"supports":{"x":{"same":[1],"same":[0]}}}')
        with self.assertRaises(ValueError):
            groups_from_json('{"widths":[NaN],"supports":{}}')

    def test_cli_entry(self):
        s = io.StringIO('{"widths":[2],"supports":{"b":{"x":[1]},"a":{"x":[1]}}}')
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(main([], stdin=s, stdout=out, stderr=err), 0)
        self.assertEqual(json.loads(out.getvalue()), [{"representative": "a", "members": ["a", "b"]}])
        self.assertEqual(err.getvalue(), "")
        self.assertEqual(main([], stdin=io.StringIO('{"oops": []}'), stdout=out, stderr=err), 2)
        self.assertIn("exactly", err.getvalue())

    def test_naive_enumeration_differential(self):
        # 400 independent small generated pools; deterministic and quick.
        rng = random.Random(27319)
        labels = ("α", "b", "c", "d")
        for trial in range(400):
            widths = [rng.randrange(5) for _ in range(rng.randrange(5))]
            pool = {}
            for j in range(10):
                rows = {
                    label: [rng.randrange(1 << width) for width in widths]
                    for label in rng.sample(labels, rng.randrange(len(labels) + 1))
                }
                if j > 0 and j % 3 == 0:
                    rows = dict(reversed(tuple(pool[f"id-{j-1}"].items())))
                    if widths and j % 2:
                        # Adding a killed box never changes the enumerated set.
                        rows["killed"] = [0] * len(widths)
                pool[f"id-{j}"] = rows
            self.assertEqual(group_supports(widths, pool), explicit_groups(widths, pool), msg=f"pool {trial}")


if __name__ == "__main__":
    unittest.main()
