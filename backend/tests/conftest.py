"""Los tests usan una base de datos temporal, nunca la de desarrollo."""
import os
import tempfile
from pathlib import Path

RUTA_TEMPORAL = Path(tempfile.mkdtemp())
os.environ["FIAME_BD"] = f"sqlite:///{RUTA_TEMPORAL / 'fiame-test.db'}"
os.environ["FIAME_MEDIA"] = str(RUTA_TEMPORAL / "media")
