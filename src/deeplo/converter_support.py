import os
os.environ["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"

from dataclasses import dataclass
import pathlib
import tempfile
import numpy as np
import rawpy
from .loginfo import *
import imageio.v3 as iio
import vtracer
from PIL import Image
from pidng.core import RAW2DNG, DNGTags, Tag
from .documents_conversion import *
import tifffile
RESAMPLING_MAP = {
    "nearest": Image.Resampling.NEAREST,
    "box": Image.Resampling.BOX,
    "bilinear": Image.Resampling.BILINEAR,
    "hamming": Image.Resampling.HAMMING,
    "bicubic": Image.Resampling.BICUBIC,
    "lanczos": Image.Resampling.LANCZOS,
}

PIL_FORMATS = {".webp", ".ico", ".bmp", ".tiff", ".gif", ".png", ".jpg", ".jpeg"}
DOCUMENT_FORMATS = {".odt", ".docx", ".pdf"} # i plan add markdown files later ;) 

@dataclass
class img_params:
    width: int | None
    height: int | None
    quality: int
    sampling: str
    colormode: str
    mode_for_svg: str
    filter_speckle: int
    color_precision: int
    layer_difference: int
    corner_threshold: int
    hierarchical: str
    compress_raw: bool


def resolve_resampling(value, default: Image.Resampling = Image.Resampling.LANCZOS) -> Image.Resampling:
    if isinstance(value, Image.Resampling):
        return value
    if isinstance(value, int):
        return Image.Resampling(value)
    if isinstance(value, str):
        return RESAMPLING_MAP.get(value.strip().lower(), default)
    return default


def _compute_target_size(src_w: int, src_h: int, width: int | None, height: int | None) -> tuple[int, int]:
    if width is not None and height is not None:
        return (int(width), int(height))
    if width is not None:
        return (int(width), max(1, round(src_h * (int(width) / src_w))))
    if height is not None:
        return (max(1, round(src_w * (int(height) / src_h))), int(height))
    return (src_w, src_h)


def _srgb_to_linear_u16(arr: np.ndarray) -> np.ndarray:
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=2)
    elif arr.ndim == 3 and arr.shape[2] == 4:
        arr = arr[..., :3]

    if arr.dtype == np.uint16:
        norm = arr.astype(np.float32) / 65535.0
    else:
        norm = arr.astype(np.float32) / 255.0

    linear = np.where(
        norm <= 0.04045,
        norm / 12.92,
        ((norm + 0.055) / 1.055) ** 2.4,
    )
    linear_u16 = np.clip(np.round(linear * 65535.0), 0, 65535).astype(np.uint16)
    return np.ascontiguousarray(linear_u16)

def _rgb_to_bayer_rggb(img_u16: np.ndarray) -> np.ndarray:
    h, w, _ = img_u16.shape
    h_even = h - (h % 2)
    w_even = w - (w % 2)
    img = img_u16[:h_even, :w_even]

    bayer = np.zeros((h_even, w_even), dtype=np.uint16)
    bayer[0::2, 0::2] = img[0::2, 0::2, 0]  # R
    bayer[0::2, 1::2] = img[0::2, 1::2, 1]  # G
    bayer[1::2, 0::2] = img[1::2, 0::2, 1]  # G
    bayer[1::2, 1::2] = img[1::2, 1::2, 2]  # B
    return np.ascontiguousarray(bayer)


def _rat(vals, den=10000):
    """Flat (num, den, num, den, ...) list for RATIONAL/SRATIONAL tags."""
    out = []
    for v in vals:
        out += [int(round(v * den)), den]
    return tuple(out)

# XYZ (D50) -> linear sRGB (Bradford-adapted)
_COLOR_MATRIX = (
    3.1339, -1.6169, -0.4906,
   -0.9788,  1.9161,  0.0335,
    0.0720, -0.2290,  1.4052,
)

def _save_dng(arr_rgb: np.ndarray, target_dng: pathlib.Path,
              compress: bool = False, mode: str = "linear",
              baseline_exposure: float = 0.0) -> None:
    """
    mode="linear": LinearRaw DNG, full RGB, best color (recommended)
    mode="bayer" : RGGB CFA DNG (lossy mosaic, for software needing a CFA)
    """
    img_u16 = _srgb_to_linear_u16(arr_rgb)
    if mode == "bayer":
        data = _rgb_to_bayer_rggb(img_u16)
        photometric = 32803                      # CFA
    else:
        data = np.ascontiguousarray(img_u16)
        photometric = 34892                      # LinearRaw
    h, w = data.shape[:2]

    out_path = target_dng.with_suffix(".dng")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tags = [
        (254,   4, 1, 0, True),                  # NewSubfileType = main image
        (274,   3, 1, 1, True),                  # Orientation
        (50706, 1, 4, (1, 4, 0, 0), True),       # DNGVersion
        (50707, 1, 4, (1, 1, 0, 0), True),       # DNGBackwardVersion
        (50708, 2, 18, "Linear sRGB Bayer\x00" if mode == "bayer"
                  else "Linear sRGB RGB\x00\x00\x00", True),  # UniqueCameraModel
        (50714, 3, 1, 0, True),                  # BlackLevel
        (50717, 3, 1, 65535, True),              # WhiteLevel
        (50721, 10, 9, _rat(_COLOR_MATRIX), True),            # ColorMatrix1
        (50728, 5, 3, (1, 1, 1, 1, 1, 1), True),              # AsShotNeutral
        (50730, 10, 1, _rat([baseline_exposure], 100), True), # BaselineExposure
        (50778, 3, 1, 23, True),                 # CalibrationIlluminant1 = D50
    ]
    if mode == "bayer":
        tags += [
            (33421, 3, 2, (2, 2), True),         # CFARepeatPatternDim
            (33422, 1, 4, (0, 1, 1, 2), True),   # CFAPattern RGGB
            (50710, 1, 3, (0, 1, 2), True),      # CFAPlaneColor
            (50711, 3, 1, 1, True),              # CFALayout
        ]

    kwargs = dict(
        photometric=photometric,
        compression=None,        # uncompressed -> clean StripOffsets/ByteCounts
        rowsperstrip=h,          # single strip: tag 273 is one LONG
        bigtiff=False,           # DNG must be classic TIFF
        metadata=None,           # no JSON ImageDescription
        software=False,
        extratags=tags,
    )
    if mode == "linear":
        kwargs["planarconfig"] = "contig"

    tifffile.imwrite(str(out_path), data, **kwargs)
def _save_svg(pil_img: Image.Image, target: pathlib.Path, config: img_params) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_png = pathlib.Path(tmp_dir) / "trace.png"
        trace_src = pil_img if pil_img.mode in {"RGB", "RGBA"} else pil_img.convert("RGBA")
        trace_src.save(tmp_png, format="PNG")

        vtracer.convert_image_to_svg_py(
            str(tmp_png),
            str(target),
            colormode=config.colormode,
            hierarchical=config.hierarchical,
            mode=config.mode_for_svg,
            filter_speckle=config.filter_speckle,
            color_precision=config.color_precision,
            layer_difference=config.layer_difference,
            corner_threshold=config.corner_threshold,
        )


def _save_raster(pil_img: Image.Image, target: pathlib.Path, out_ext: str, quality: int | None) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    save_kwargs = {}

    if out_ext in {".jpg", ".jpeg"}:
        if pil_img.mode not in {"RGB", "L"}:
            pil_img = pil_img.convert("RGB")
        save_kwargs["format"] = "JPEG"
        if quality is not None:
            save_kwargs["quality"] = quality
    elif out_ext == ".webp" and quality is not None:
        save_kwargs["quality"] = quality
    elif out_ext == ".ico":
        save_kwargs["format"] = "ICO"

    pil_img.save(target, **save_kwargs)

# changed becuz of documents is getting support in beta
def convert_files(p_input: pathlib.Path, p_output: pathlib.Path, config: img_params) -> None:
    ext_input = p_input.suffix.lower()
    out_ext = p_output.suffix.lower() if p_output.suffix else ext_input
    target = p_output if p_output.suffix else p_output.with_suffix(out_ext)

    # 1. Najpierw obsługujemy dokumenty (w tym .pdf), zanim uruchomi się logika obrazów
    if ext_input in DOCUMENT_FORMATS or out_ext in DOCUMENT_FORMATS:
        log(f"Making {p_input} to {target}...")
        warn("This feature is currently in an experimental version. You proceed at your own risk, accepting the possibility of file corruption or other issues.")
        
        # Używamy 'target' (który ma już poprawne rozszerzenie), a nie surowego 'p_output'
        convert_document(p_input, target) 
        return  # Przerywamy funkcję, żeby nie próbować otwierać dokumentu przez Image.open()

    # 2. Dopiero tutaj sprawdzamy formaty graficzne
    if ext_input not in PIL_FORMATS and ext_input != ".raw":
        return

    log(f"Making {p_input} to {target}...")

    if ext_input == ".raw":
        with rawpy.imread(p_input) as raw:
            rgb = raw.postprocess(use_camera_wb=True, output_bps=8)
        work_img = Image.fromarray(rgb)
    else:
        with Image.open(p_input) as img:
            work_img = img.copy()

    target_size = _compute_target_size(work_img.width, work_img.height, config.width, config.height)
    if target_size != (work_img.width, work_img.height):
        resample = resolve_resampling(config.sampling, default=Image.Resampling.LANCZOS)
        work_img = work_img.resize(target_size, resample)

    if out_ext == ".svg":
        _save_svg(work_img, target, config)
        return

    if out_ext == ".raw":
        _save_dng(np.asarray(work_img), target.with_suffix(".dng"), compress=config.compress_raw)
        return

    if ext_input == ".raw" and out_ext not in PIL_FORMATS:
        write_kwargs = {"quality": config.quality} if out_ext in {".jpg", ".jpeg", ".webp"} else {}
        iio.imwrite(target, np.asarray(work_img), **write_kwargs)
        return

    _save_raster(work_img, target, out_ext, config.quality)
