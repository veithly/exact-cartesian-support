"""Exact grouping of finite, row-labeled Cartesian supports (stdlib only)."""

import argparse
from collections.abc import Mapping, Sequence
import json
from pathlib import Path
import sys


def _sequence(value, what):
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        raise ValueError(f"{what} must be a sequence")
    return tuple(value)


def _widths(widths):
    result = _sequence(widths, "widths")
    for width in result:
        if type(width) is not int or width < 0:
            raise ValueError("every width must be a nonnegative integer")
    return result


def _signature(widths, rows):
    if not isinstance(rows, Mapping) or not all(isinstance(label, str) for label in rows):
        raise ValueError("rows must map string labels to mask sequences")
    result = []
    for label in sorted(rows):
        masks = _sequence(rows[label], f"masks at {label!r}")
        if len(masks) != len(widths):
            raise ValueError(f"wrong number of masks at {label!r}")
        for axis, (mask, width) in enumerate(zip(masks, widths)):
            if type(mask) is not int or mask < 0 or mask.bit_length() > width:
                raise ValueError(f"mask at {label!r}, axis {axis} must be a nonnegative integer within width {width}")
        # A zero mask kills a nonempty-dimensional box. Zero dimensions
        # instead give one empty coordinate tuple, by the empty product rule.
        if all(masks):
            result.append((label, masks))
    return tuple(result)


def support_signature(widths, rows):
    """Canonical exact signature of one row-labeled support."""
    return _signature(_widths(widths), rows)


def group_supports(widths, supports):
    """Return groups sorted by representative (their smallest string ID)."""
    widths = _widths(widths)
    if not isinstance(supports, Mapping) or not all(isinstance(name, str) for name in supports):
        raise ValueError("supports must map string IDs to row mappings")
    buckets = {}
    for name in sorted(supports):
        key = _signature(widths, supports[name])
        buckets.setdefault(key, []).append(name)
    return [{"representative": members[0], "members": members} for members in buckets.values()]


def _unique_object(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = val
    return obj


def _invalid_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def groups_from_json(text):
    """Parse a strict input document and return exact groups."""
    obj = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    if not isinstance(obj, dict) or set(obj) != {"widths", "supports"}:
        raise ValueError("input must contain exactly 'widths' and 'supports'")
    return group_supports(obj["widths"], obj["supports"])


def main(argv=None, stdin=None, stdout=None, stderr=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="-", help="JSON file; '-' means stdin")
    args = parser.parse_args(argv)
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    try:
        source = stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        result = groups_from_json(source)
    except (ValueError, OSError) as exc:
        print(f"cartesian_support: {exc}", file=stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")), file=stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
