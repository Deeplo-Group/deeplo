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


def _save_dng(arr_rgb: np.ndarray, target_dng: pathlib.Path, compress: bool) -> None:
    img_u16 = _srgb_to_linear_u16(arr_rgb)

    tags = DNGTags()
    tags.set(Tag.ImageWidth, img_u16.shape[1])
    tags.set(Tag.ImageLength, img_u16.shape[0])
    tags.set(Tag.BitsPerSample, [16, 16, 16])
    tags.set(Tag.SamplesPerPixel, 3)
    tags.set(Tag.PhotometricInterpretation, 34892)  # LinearRaw
    tags.set(Tag.PlanarConfiguration, 1)
    tags.set(Tag.DNGVersion, [1, 4, 0, 0])
    tags.set(Tag.DNGBackwardVersion, [1, 2, 0, 0])
    tags.set(Tag.UniqueCameraModel, "Linear sRGB Virtual Camera")
    tags.set(Tag.BlackLevel, [0, 0, 0])
    tags.set(Tag.WhiteLevel, [65535, 65535, 65535])

    # 1. ColorMatrix1: macierz sRGB -> XYZ (D65) zgodna ze specyfikacją Adobe DNG
    tags.set(Tag.ColorMatrix1, [
        (4124, 10000), (3576, 10000), (1805, 10000),
        (2126, 10000), (7152, 10000), (722, 10000),
        (193, 10000), (1192, 10000), (9505, 10000),
    ])

    # 2. ForwardMatrix1: mapuje zbalansowane liniowe sRGB bezpośrednio do XYZ D50 (wymagane przez Adobe)
    tags.set(Tag.ForwardMatrix1, [
        (4361, 10000), (3851, 10000), (1431, 10000),
        (2225, 10000), (7169, 10000), (606, 10000),
        (139, 10000), (971, 10000), (7141, 10000),
    ])

    # 3. Macierz jednostkowa kalibracji
    tags.set(Tag.CameraCalibration1, [
        (1, 1), (0, 1), (0, 1),
        (0, 1), (1, 1), (0, 1),
        (0, 1), (0, 1), (1, 1),
    ])

    # 4. Iluminant D65 (21), neutralny balans bieli i brak przesunięcia ekspozycji
    tags.set(Tag.CalibrationIlluminant1, 21)
    tags.set(Tag.AsShotNeutral, [(1, 1), (1, 1), (1, 1)])
    tags.set(Tag.BaselineExposure, [(0, 1)])

    # 5. Liniowa krzywa tonów (zapobiega nakładaniu przez Adobe własnej S-krzywej kontrastu)
    tags.set(Tag.ToneCurve, [0, 0, 65535, 65535])

    target_dng.parent.mkdir(parents=True, exist_ok=True)
    r2d = RAW2DNG()
    r2d.options(tags, path="", compress=compress)
    r2d.convert(img_u16, filename=str(target_dng))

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
