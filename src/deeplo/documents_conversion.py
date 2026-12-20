import os
os.environ["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"

from pdf2docx import *
import pathlib
from pathlib import *
        

def convert_document(p_input: Path, p_output: Path) -> None:
    ext_in = p_input.suffix.lower()
    ext_out = p_output.suffix.lower()

    if ext_in == ".pdf" and ext_out == ".docx":
        cv = Converter(str(p_input))
        cv.convert(str(p_output))
        cv.close()
    else:
        raise ValueError(f"Nieobsługiwana konwersja: {ext_in} -> {ext_out}")