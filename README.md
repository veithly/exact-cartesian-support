# Exact Cartesian Supports

Group finite **row-labeled Cartesian supports** that describe exactly the same points. No third-party dependencies. Python 3.9 or newer.

```sh
python3 cartesian_support.py examples/toy.json
python3 -m unittest -v
```

The toy output is:

```json
[{"representative":"A","members":["A","z-twin"]},{"representative":"B","members":["B"]}]
```

## Input

`widths` gives the number of values on each axis, numbered from zero. `supports` maps each string ID to a mapping from string row labels to axis masks. Bit `j` in a mask allows axis value `j`. For example, a row `"north": [5, 1]` allows `(north,0,0)` and `(north,2,0)`.

A support contains at most one Cartesian box for each row label; general unions of boxes under the same label are deliberately out of scope. Duplicate JSON keys and negative or out-of-domain masks are rejected. Any zero mask makes that box empty; an absent row and an empty row are equivalent. With zero axes, each present row contributes the single empty coordinate tuple associated with that label. An axis with width zero has no values.

Output is deterministic: group members are sorted by their exact string IDs, each representative is the smallest member, and groups are sorted by representative. Unicode labels are compared exactly, without normalization. Omit the filename or pass `-` to read JSON from standard input.

## Exactness

The label is part of the point. For every nonempty labeled box, projecting onto each axis recovers exactly the mask for that axis. Two supports are equal if and only if their sorted nonempty rows and axis masks agree. The implementation compares immutable tuples for equality; it never equates values based on a digest. It avoids enumerating the Cartesian products. An independent enumerator is used only in tests.

In Python, import `support_signature(widths, rows)` or `group_supports(widths, supports)` from `cartesian_support`.

MIT licensed.
