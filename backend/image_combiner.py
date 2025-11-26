"""Utility functions for combining images without relying on paid APIs.

This module provides a small wrapper around Pillow so the application can
merge multiple images locally. It supports side-by-side blending, vertical
stacking and grid layouts with optional padding/background color. These
helpers are intentionally dependency-light so they can run in any
cost-free environment.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

from PIL import Image


Color = Tuple[int, int, int]


@dataclass
class ImageCombiner:
    """Pure-Python image combination helpers.

    The methods operate on local image paths and write the combined output
    to disk. They are designed to be simple building blocks for a free
    image blending workflow.
    """

    background_color: Color = (0, 0, 0)
    padding: int = 8

    def _load_images(self, paths: Sequence[Path | str]) -> List[Image.Image]:
        if not paths:
            raise ValueError("At least one image path is required")

        images: List[Image.Image] = []
        for raw_path in paths:
            path = Path(raw_path)
            if not path.exists():
                raise FileNotFoundError(path)
            images.append(Image.open(path).convert("RGBA"))
        return images

    def side_by_side(self, paths: Sequence[Path | str], output: Path | str) -> Path:
        """Combine images horizontally.

        Parameters
        ----------
        paths: list of image paths to merge from left to right.
        output: destination file path for the combined image.
        """
        images = self._load_images(paths)
        heights = [img.height for img in images]
        widths = [img.width for img in images]

        canvas_width = sum(widths) + self.padding * (len(images) - 1)
        canvas_height = max(heights)
        canvas = Image.new("RGBA", (canvas_width, canvas_height), self.background_color)

        x_offset = 0
        for img in images:
            canvas.paste(img, (x_offset, 0), img)
            x_offset += img.width + self.padding

        output_path = Path(output)
        canvas.convert("RGB").save(output_path)
        return output_path

    def stack(self, paths: Sequence[Path | str], output: Path | str) -> Path:
        """Combine images vertically."""
        images = self._load_images(paths)
        heights = [img.height for img in images]
        widths = [img.width for img in images]

        canvas_height = sum(heights) + self.padding * (len(images) - 1)
        canvas_width = max(widths)
        canvas = Image.new("RGBA", (canvas_width, canvas_height), self.background_color)

        y_offset = 0
        for img in images:
            canvas.paste(img, (0, y_offset), img)
            y_offset += img.height + self.padding

        output_path = Path(output)
        canvas.convert("RGB").save(output_path)
        return output_path

    def grid(
        self,
        paths: Sequence[Path | str],
        output: Path | str,
        columns: int = 2,
    ) -> Path:
        """Combine images in a grid layout.

        Parameters
        ----------
        paths: image paths to place in row-major order.
        output: destination file path.
        columns: number of columns in the grid (rows are derived).
        """
        if columns < 1:
            raise ValueError("columns must be positive")

        images = self._load_images(paths)
        rows = (len(images) + columns - 1) // columns

        max_width = max(img.width for img in images)
        max_height = max(img.height for img in images)

        canvas_width = columns * max_width + self.padding * (columns - 1)
        canvas_height = rows * max_height + self.padding * (rows - 1)
        canvas = Image.new("RGBA", (canvas_width, canvas_height), self.background_color)

        for index, img in enumerate(images):
            row, col = divmod(index, columns)
            x_offset = col * (max_width + self.padding)
            y_offset = row * (max_height + self.padding)
            canvas.paste(img, (x_offset, y_offset), img)

        output_path = Path(output)
        canvas.convert("RGB").save(output_path)
        return output_path


def combine_from_cli(args: Iterable[str]) -> Path:
    """Minimal CLI interface to blend images for free.

    Usage example:
        python -m backend.image_combiner --mode grid --output combined.jpg img1.png img2.png img3.png
    """
    import argparse

    parser = argparse.ArgumentParser(description="Combine images locally without paid APIs")
    parser.add_argument("images", nargs="+", help="Paths to images to combine")
    parser.add_argument("--mode", choices=["side", "stack", "grid"], default="side")
    parser.add_argument("--output", required=True, help="Path for the combined image")
    parser.add_argument("--columns", type=int, default=2, help="Number of columns for grid mode")
    parser.add_argument("--padding", type=int, default=8, help="Padding between images in pixels")
    parser.add_argument(
        "--background",
        type=str,
        default="0,0,0",
        help="Background color as R,G,B (e.g., 255,255,255)",
    )

    parsed = parser.parse_args(list(args))
    background_tuple: Color = tuple(int(part) for part in parsed.background.split(","))  # type: ignore[assignment]

    combiner = ImageCombiner(background_color=background_tuple, padding=parsed.padding)

    if parsed.mode == "side":
        return combiner.side_by_side(parsed.images, parsed.output)
    if parsed.mode == "stack":
        return combiner.stack(parsed.images, parsed.output)
    return combiner.grid(parsed.images, parsed.output, columns=parsed.columns)


if __name__ == "__main__":
    import sys

    combine_from_cli(sys.argv[1:])
