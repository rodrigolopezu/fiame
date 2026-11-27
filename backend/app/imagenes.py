"""Almacenamiento local y validación de fotografías de productos.

La base de datos conserva solamente la URL. Los archivos se guardan fuera de SQLite
para que las consultas y copias de la base sigan siendo ligeras.
"""
import base64
import binascii
import os
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException


MEDIA_ROOT = Path(os.environ.get(
    "FIAME_MEDIA",
    Path(__file__).resolve().parent.parent / "media",
)).resolve()
MAX_IMAGEN_BYTES = 2 * 1024 * 1024


def _extension_imagen(contenido: bytes) -> str | None:
    if contenido.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if contenido.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(contenido) >= 12 and contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return "webp"
    return None


def guardar_imagen_producto(tienda_id: int, contenido_base64: str) -> str:
    try:
        contenido = base64.b64decode(contenido_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "La imagen no se pudo leer. Selecciona otro archivo")

    if not contenido:
        raise HTTPException(400, "La imagen está vacía")
    if len(contenido) > MAX_IMAGEN_BYTES:
        raise HTTPException(413, "La imagen no puede superar los 2 MB")

    extension = _extension_imagen(contenido)
    if extension is None:
        raise HTTPException(400, "Formato no permitido. Usa una imagen JPG, PNG o WebP")

    directorio = MEDIA_ROOT / "productos" / str(tienda_id)
    directorio.mkdir(parents=True, exist_ok=True)
    nombre = f"{uuid4().hex}.{extension}"
    (directorio / nombre).write_bytes(contenido)
    return f"/media/productos/{tienda_id}/{nombre}"
