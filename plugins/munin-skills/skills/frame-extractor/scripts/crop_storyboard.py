#!/usr/bin/env python3
"""Crop a storyboard image to a specific region for closer inspection.

Usage:
    python crop_storyboard.py <input_path> <x1> <y1> <x2> <y2> <output_path>

Coordinates are normalized 0-1:
    (0, 0) = top-left corner
    (1, 1) = bottom-right corner

Example -- isolate frame 3 of 8 columns, row 1 of 5 rows:
    python crop_storyboard.py storyboard.jpg 0.25 0.0 0.375 0.2 /tmp/crop.jpg
"""

import sys

try:
    from PIL import Image
except ImportError:
    print("ERROR: Pillow not installed. Run: pip install pillow")
    sys.exit(1)


def main():
    if len(sys.argv) != 7:
        print("Usage: crop_storyboard.py <input> <x1> <y1> <x2> <y2> <output>")
        print("Coordinates are normalized 0-1 values.")
        sys.exit(1)

    input_path = sys.argv[1]
    try:
        x1, y1, x2, y2 = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
    except ValueError:
        print("ERROR: Coordinates must be numbers between 0 and 1")
        sys.exit(1)

    output_path = sys.argv[6]

    if not all(0 <= c <= 1 for c in [x1, y1, x2, y2]):
        print("ERROR: All coordinates must be between 0 and 1")
        sys.exit(1)

    if x1 >= x2 or y1 >= y2:
        print("ERROR: Need x1 < x2 and y1 < y2")
        sys.exit(1)

    try:
        img = Image.open(input_path)
    except FileNotFoundError:
        print(f"ERROR: Image not found at {input_path}")
        sys.exit(1)

    w, h = img.size
    box = (int(x1 * w), int(y1 * h), int(x2 * w), int(y2 * h))
    cropped = img.crop(box)
    cropped.save(output_path)

    print(f"OK: {w}x{h} -> {cropped.width}x{cropped.height}px saved to {output_path}")


if __name__ == "__main__":
    main()
