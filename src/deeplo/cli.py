import argparse
import pathlib
import sys
from .loginfo import * 
from .converter_support import convert_images, img_params

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Image Converting Suite")

    parser.add_argument("-i", "--input", type=str, help="What file to convert?")
    parser.add_argument("-o", "--output", type=str, default="test.png", help="Expected result")
    parser.add_argument("--quality", type=int, default=100, help="Quality of result (especially jpeg, jpg)")
    parser.add_argument("--width", type=int, help="Width of result")
    parser.add_argument("--height", type=int, help="Height of result")
    parser.add_argument("--sampling", type=str, default="LANCZOS", help="Sampling for resizing")
    parser.add_argument("--colormode", type=str, default="color", help="Color mode for SVG conversion")
    parser.add_argument("--mode", type=str, default="spline", help="Mode for SVG conversion")
    parser.add_argument("--filter_speckle", type=int, default=4, help="Filter speckle for SVG")
    parser.add_argument("--color_precision", type=int, default=6, help="Color precision for SVG")
    parser.add_argument("--layer_difference", type=int, default=16, help="Layer difference for SVG")
    parser.add_argument("--corner_threshold", type=int, default=60, help="Corner threshold for SVG")
    parser.add_argument("--hierarchical", type=str, default="stacked", help="Hierarchical mode for SVG")
    parser.add_argument(
        "--compress_raw",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Compress DNG/RAW output",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.input:
        print("You need a file to proceed", file=sys.stderr)
        return 1

    conf = img_params(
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

    convert_images(pathlib.Path(args.input), pathlib.Path(args.output), conf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())