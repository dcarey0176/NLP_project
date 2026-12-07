"""Rewrite the .pptx without directory entries (pptxgenjs writes them; cloud services dislike them)."""
import zipfile, shutil, sys
src = sys.argv[1]; tmp = src + ".tmp"
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        if not it.filename.endswith("/"):
            zo.writestr(it, zi.read(it.filename))
shutil.move(tmp, src)
