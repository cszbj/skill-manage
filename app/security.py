'''安全工具函数 - ZIP 解压、文件过滤等安全操作'''

import os
from pathlib import Path
from typing import Set
import zipfile

from fastapi import HTTPException


# ========== 安全常量 ==========
MAX_ZIP_SIZE_MB = 50
MAX_ZIP_SIZE_BYTES = MAX_ZIP_SIZE_MB * 1024 * 1024
SAFE_EXTRACT_PREFIX = "skill_import_"
SAFE_UPLOAD_PREFIX = "skill_upload_"

# 危险文件/目录名模式
DANGEROUS_NAMES: Set[str] = {
    "__pycache__",
    ".git",
    ".svn",
    ".hg",
    ".DS_Store",
    "Thumbs.db",
}
DANGEROUS_EXTENSIONS: Set[str] = {".pyc", ".pyo", ".class", ".so", ".dll", ".dylib"}


def _safe_extract_zip(zf: zipfile.ZipFile, dest_dir: Path) -> None:
    """
    安全解压 ZIP，防止 Zip Slip（路径穿越写出到目标目录之外）。
    同时过滤危险文件：.pyc、__pycache__、隐藏文件等。
    """
    dest = dest_dir.resolve()

    for info in zf.infolist():
        name = info.filename
        if not name:
            continue

        parts = name.replace("\\", "/").split("/")
        basename = parts[-1]

        if any(dangerous in parts for dangerous in DANGEROUS_NAMES):
            continue

        if any(basename.endswith(ext) for ext in DANGEROUS_EXTENSIONS):
            continue

        if basename.startswith(".") and basename not in {".gitignore"}:
            continue

        target = (dest / name).resolve()
        if target != dest and not str(target).startswith(str(dest) + os.sep):
            raise HTTPException(status_code=400, detail=f"Unsafe ZIP entry path: {name}")

    zf.extractall(dest)
