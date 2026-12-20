import argparse
import pathlib
import sys

from .converter_support import convert_files, img_params
from .loginfo import *


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deeplo",
        description="Local conversion suite for images, vectors, and documents (v1.2)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    io_group = parser.add_argument_group("Input / Output")
    io_group.add_argument("-i", "--input", type=pathlib.Path, help="Source file to convert")
    io_group.add_argument("-o", "--output", type=pathlib.Path, default=pathlib.Path("test.png"), help="Output file path")

    resize_group = parser.add_argument_group("Raster & Resize")
    resize_group.add_argument("--quality", type=int, default=100, help="Output quality (especially JPEG/JPG)")
    resize_group.add_argument("--width", type=int, help="Target width in pixels")
    resize_group.add_argument("--height", type=int, help="Target height in pixels")
    resize_group.add_argument("--sampling", type=str, default="LANCZOS", help="Resampling filter for resizing")

    svg_group = parser.add_argument_group("SVG / Vectorization")
    svg_group.add_argument("--colormode", type=str, default="color", help="Color mode for SVG conversion")
    svg_group.add_argument("--mode", type=str, default="spline", help="Tracing mode for SVG conversion")
    svg_group.add_argument("--filter_speckle", type=int, default=4, help="Speckle filter threshold")
    svg_group.add_argument("--color_precision", type=int, default=6, help="Color precision level")
    svg_group.add_argument("--layer_difference", type=int, default=16, help="Layer difference threshold")
    svg_group.add_argument("--corner_threshold", type=int, default=60, help="Corner angle threshold")
    svg_group.add_argument("--hierarchical", type=str, default="stacked", help="Hierarchy mode for SVG")

    raw_group = parser.add_argument_group("RAW / DNG")
    raw_group.add_argument(
        "--compress_raw",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Compress DNG/RAW output (--compress_raw / --no-compress_raw)",
    )

    return parser


def build_params(args: argparse.Namespace) -> img_params:
    return img_params(
        width=args.width,
        height=args.height,
        quality=args.quality,
        sampling=args.sampling,
        colormode=args.colormode,
        mode_for_svg=args.mode,
        filter_speckle=args.filter_speckle,
        color_precision=args.color_precision,
        layer_difference=args.layer_difference,
        corner_threshold=args.corner_threshold,
        hierarchical=args.hierarchical,
        compress_raw=args.compress_raw,
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.input is None:
        print("You need a file to proceed", file=sys.stderr)
        return 1

    conf = build_params(args)
    convert_files(args.input, args.output, conf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())