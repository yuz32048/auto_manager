import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.core.config import get_settings


class LibreOfficeError(RuntimeError):
    pass


@dataclass(frozen=True)
class LibreOfficeStatus:
    available: bool
    path: str | None
    version: str | None
    message: str | None = None


def get_soffice_path() -> str | None:
    settings = get_settings()
    candidates = [
        settings.libreoffice_path,
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(candidate)
        if candidate and shutil.which(candidate):
            return str(candidate)
    return None


def detect_libreoffice() -> LibreOfficeStatus:
    soffice = get_soffice_path()
    if not soffice:
        return LibreOfficeStatus(
            available=False,
            path=None,
            version=None,
            message="当前环境未检测到 LibreOffice，无法执行该格式转换。",
        )
    try:
        completed = subprocess.run(
            [soffice, "--headless", "--version"],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        version = (completed.stdout or completed.stderr).strip()
    except Exception as exc:
        return LibreOfficeStatus(
            available=False,
            path=soffice,
            version=None,
            message=f"LibreOffice 检测失败：{exc}",
        )
    return LibreOfficeStatus(available=True, path=soffice, version=version)


def convert_with_libreoffice(input_path: Path, output_format: str, output_dir: Path, timeout: int = 90) -> Path:
    soffice = get_soffice_path()
    if not soffice:
        raise LibreOfficeError("当前环境未检测到 LibreOffice，无法执行该格式转换。")
    if not input_path.exists():
        raise LibreOfficeError("待转换文件不存在。")

    output_dir.mkdir(parents=True, exist_ok=True)
    profile_dir = output_dir / f"lo-profile-{uuid4().hex}"
    profile_dir.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                soffice,
                "--headless",
                "--nologo",
                "--nofirststartwizard",
                "--nolockcheck",
                f"-env:UserInstallation={profile_dir.resolve().as_uri()}",
                "--convert-to",
                output_format,
                "--outdir",
                str(output_dir),
                str(input_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or str(exc)).strip()
        raise LibreOfficeError(f"LibreOffice 转换失败：{detail}") from exc
    except Exception as exc:
        raise LibreOfficeError(f"LibreOffice 转换失败：{exc}") from exc
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)

    expected = output_dir / f"{input_path.stem}.{output_format}"
    if expected.exists():
        return expected

    candidates = sorted(
        output_dir.glob(f"{input_path.stem}.*"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if candidates:
        return candidates[0]
    raise LibreOfficeError("转换完成但未找到导出文件。")


def convert_file(input_path: Path, output_format: str, output_dir: Path, timeout: int = 90) -> Path:
    suffix = input_path.suffix.lower()
    office_suffixes = {
        ".doc",
        ".docx",
        ".odt",
        ".rtf",
        ".xls",
        ".xlsx",
        ".ods",
        ".csv",
        ".ppt",
        ".pptx",
        ".odp",
    }
    if suffix not in office_suffixes:
        raise LibreOfficeError("当前文件类型不支持导出为该格式。")
    return convert_with_libreoffice(input_path, output_format, output_dir, timeout=timeout)
