"""
File upload handler utility.

Provides:
  - validate_resume()         — accepts PDF / DOCX, max 5 MB
  - validate_profile_picture()— accepts JPG / PNG / WEBP, max 2 MB
  - save_file()               — writes to disk with a UUID-based filename
  - delete_file()             — removes old file from disk safely
  - build_file_url()          — converts disk path → public URL path

Upload directories (relative to the project root):
  uploads/resumes/         → /api/static/resumes/<filename>
  uploads/profile_pictures/→ /api/static/profile_pictures/<filename>

In production replace save_file / delete_file with an S3 / GCS adapter;
the service layer calls only the public API here so the swap is seamless.
"""

import os
import uuid
from pathlib import Path
from typing import Optional

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

RESUME_ALLOWED_EXTENSIONS = {"pdf", "docx"}
RESUME_ALLOWED_MIMETYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
RESUME_MAX_BYTES = 5 * 1024 * 1024          # 5 MB

PICTURE_ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
PICTURE_ALLOWED_MIMETYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}
PICTURE_MAX_BYTES = 2 * 1024 * 1024         # 2 MB

RESUME_SUBDIR = "resumes"
PICTURE_SUBDIR = "profile_pictures"
LOGO_SUBDIR    = "company_logos"

LOGO_ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "svg"}
LOGO_ALLOWED_MIMETYPES  = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/svg+xml",
}
LOGO_MAX_BYTES = 2 * 1024 * 1024   # 2 MB


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------

class FileValidationError(Exception):
    """Raised when an uploaded file fails validation."""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_upload_root() -> Path:
    """Return the absolute path to the uploads root directory."""
    base = current_app.config.get(
        "UPLOAD_FOLDER",
        os.path.join(current_app.root_path, "..", "uploads"),
    )
    return Path(base).resolve()


def _extension(filename: str) -> str:
    """Return the lowercase extension without the leading dot."""
    return Path(filename).suffix.lstrip(".").lower()


def _unique_filename(original_filename: str, prefix: str = "") -> str:
    """
    Generate a collision-resistant filename:
        <prefix>_<uuid4>.<ext>

    The original filename is sanitised with secure_filename first to
    ensure there are no path-traversal characters, but only the extension
    is kept — the stem is replaced by a UUID.
    """
    safe_name = secure_filename(original_filename)
    ext = _extension(safe_name)
    uid = uuid.uuid4().hex
    name = f"{prefix}_{uid}.{ext}" if prefix else f"{uid}.{ext}"
    return name


def _file_size(file: FileStorage) -> int:
    """Return the size in bytes of *file* without consuming the stream."""
    file.stream.seek(0, 2)          # seek to end
    size = file.stream.tell()
    file.stream.seek(0)             # reset
    return size


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_resume(file: FileStorage) -> None:
    """
    Validate that *file* is an acceptable resume upload.

    Checks:
      1. File is present and has a filename.
      2. Extension is in {pdf, docx}.
      3. MIME type matches the extension.
      4. File size ≤ 5 MB.

    Raises FileValidationError with a human-readable message on failure.
    """
    if not file or not file.filename:
        raise FileValidationError("No file provided.")

    ext = _extension(file.filename)
    if ext not in RESUME_ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Invalid file type '{ext}'. Only PDF and DOCX resumes are accepted."
        )

    mime = (file.mimetype or "").lower()
    if mime not in RESUME_ALLOWED_MIMETYPES:
        raise FileValidationError(
            f"Invalid MIME type '{mime}'. "
            "Expected application/pdf or application/vnd.openxmlformats-officedocument.wordprocessingml.document."
        )

    size = _file_size(file)
    if size == 0:
        raise FileValidationError("Uploaded file is empty.")
    if size > RESUME_MAX_BYTES:
        raise FileValidationError(
            f"Resume exceeds the 5 MB size limit ({size / 1024 / 1024:.1f} MB uploaded)."
        )


def validate_profile_picture(file: FileStorage) -> None:
    """
    Validate that *file* is an acceptable profile picture upload.

    Checks:
      1. File is present and has a filename.
      2. Extension is in {jpg, jpeg, png, webp}.
      3. MIME type matches.
      4. File size ≤ 2 MB.

    Raises FileValidationError on failure.
    """
    if not file or not file.filename:
        raise FileValidationError("No file provided.")

    ext = _extension(file.filename)
    if ext not in PICTURE_ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Invalid file type '{ext}'. Only JPG, PNG, and WEBP images are accepted."
        )

    mime = (file.mimetype or "").lower()
    if mime not in PICTURE_ALLOWED_MIMETYPES:
        raise FileValidationError(
            f"Invalid MIME type '{mime}'. Expected image/jpeg, image/png, or image/webp."
        )

    size = _file_size(file)
    if size == 0:
        raise FileValidationError("Uploaded file is empty.")
    if size > PICTURE_MAX_BYTES:
        raise FileValidationError(
            f"Profile picture exceeds the 2 MB size limit ({size / 1024 / 1024:.1f} MB uploaded)."
        )


# ---------------------------------------------------------------------------
# Save / Delete
# ---------------------------------------------------------------------------

def save_file(file: FileStorage, subdir: str, prefix: str = "") -> str:
    """
    Save *file* under ``<UPLOAD_ROOT>/<subdir>/`` with a unique filename.

    Returns the relative URL path:  ``/static/uploads/<subdir>/<filename>``

    Creates the directory if it does not exist.
    """
    upload_dir = _get_upload_root() / subdir
    upload_dir.mkdir(parents=True, exist_ok=True)

    filename = _unique_filename(file.filename, prefix=prefix)
    dest = upload_dir / filename
    file.stream.seek(0)
    file.save(str(dest))

    return f"/static/uploads/{subdir}/{filename}"


def delete_file(url_path: Optional[str]) -> None:
    """
    Delete the file at *url_path* from disk if it exists.

    *url_path* is expected to be in the form returned by save_file:
        /static/uploads/<subdir>/<filename>

    Silently ignores missing files or None input.
    """
    if not url_path:
        return

    # Strip the /static/uploads/ prefix to get the relative path
    marker = "/static/uploads/"
    if marker not in url_path:
        return

    relative = url_path.split(marker, 1)[1]
    abs_path = _get_upload_root() / relative

    try:
        abs_path.unlink(missing_ok=True)
    except OSError:
        # Log in production; don't crash the request
        current_app.logger.warning(f"Could not delete file: {abs_path}")


# ---------------------------------------------------------------------------
# Convenience wrappers (used by the student service)
# ---------------------------------------------------------------------------

def save_resume(file: FileStorage, student_id: int) -> str:
    """Validate then save a resume. Returns the public URL path."""
    validate_resume(file)
    return save_file(file, RESUME_SUBDIR, prefix=f"student_{student_id}")


def save_profile_picture(file: FileStorage, user_id: int) -> str:
    """Validate then save a profile picture. Returns the public URL path."""
    validate_profile_picture(file)
    return save_file(file, PICTURE_SUBDIR, prefix=f"user_{user_id}")


def validate_logo(file: FileStorage) -> None:
    """
    Validate that *file* is an acceptable company logo upload.

    Checks:
      1. File is present and has a filename.
      2. Extension is in {jpg, jpeg, png, webp, svg}.
      3. MIME type matches.
      4. File size ≤ 2 MB.

    Raises FileValidationError on failure.
    """
    if not file or not file.filename:
        raise FileValidationError("No file provided.")

    ext = _extension(file.filename)
    if ext not in LOGO_ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Invalid file type '{ext}'. Only JPG, PNG, WEBP, and SVG logos are accepted."
        )

    mime = (file.mimetype or "").lower()
    if mime not in LOGO_ALLOWED_MIMETYPES:
        raise FileValidationError(
            f"Invalid MIME type '{mime}'. Expected image/jpeg, image/png, image/webp, or image/svg+xml."
        )

    size = _file_size(file)
    if size == 0:
        raise FileValidationError("Uploaded file is empty.")
    if size > LOGO_MAX_BYTES:
        raise FileValidationError(
            f"Logo exceeds the 2 MB size limit ({size / 1024 / 1024:.1f} MB uploaded)."
        )


def save_company_logo(file: FileStorage, company_id: int) -> str:
    """Validate then save a company logo. Returns the public URL path."""
    validate_logo(file)
    return save_file(file, LOGO_SUBDIR, prefix=f"company_{company_id}")
