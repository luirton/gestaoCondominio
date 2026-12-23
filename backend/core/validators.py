from django.core.exceptions import ValidationError


PDF_MAGIC_BYTES = b"%PDF-"
DEFAULT_PDF_MAX_BYTES = 10 * 1024 * 1024
IMAGE_MAGIC_SIGNATURES = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")


def validate_pdf_bytes(
    data: bytes,
    filename: str = "",
    max_bytes: int = DEFAULT_PDF_MAX_BYTES,
) -> None:
    if not data:
        raise ValidationError("O arquivo PDF está vazio.")
    if len(data) > max_bytes:
        raise ValidationError("O arquivo PDF excede o tamanho máximo permitido.")
    if not filename or not filename.lower().endswith(".pdf"):
        raise ValidationError("O arquivo deve ter extensão .pdf.")
    if not data.startswith(PDF_MAGIC_BYTES):
        raise ValidationError("Arquivo inválido: conteúdo PDF não reconhecido.")


def _validate_size(uploaded_file, max_bytes: int, label: str) -> None:
    size = getattr(uploaded_file, "size", None)
    if size is not None and size > max_bytes:
        raise ValidationError(f"{label} excede o tamanho máximo permitido.")


def _read_header_preserving_cursor(uploaded_file, size: int) -> bytes:
    try:
        position = uploaded_file.tell()
    except (AttributeError, OSError):
        position = None
    try:
        if position is not None:
            uploaded_file.seek(0)
        return uploaded_file.read(size)
    finally:
        if position is not None:
            uploaded_file.seek(position)


def validate_pdf_uploaded_file(
    uploaded_file,
    max_bytes: int = DEFAULT_PDF_MAX_BYTES,
) -> None:
    if uploaded_file is None:
        return
    _validate_size(uploaded_file, max_bytes, "O arquivo PDF")
    filename = getattr(uploaded_file, "name", "") or ""
    if filename and not filename.lower().endswith(".pdf"):
        raise ValidationError("O arquivo deve ter extensão .pdf.")
    header = _read_header_preserving_cursor(uploaded_file, len(PDF_MAGIC_BYTES))
    if header != PDF_MAGIC_BYTES:
        raise ValidationError("Arquivo inválido: conteúdo PDF não reconhecido.")


def validate_comprovante_file(
    uploaded_file,
    max_bytes: int = DEFAULT_PDF_MAX_BYTES,
) -> None:
    if uploaded_file is None:
        return
    _validate_size(uploaded_file, max_bytes, "O comprovante")
    header = _read_header_preserving_cursor(uploaded_file, 12)
    is_pdf = header.startswith(PDF_MAGIC_BYTES)
    is_image = any(header.startswith(signature) for signature in IMAGE_MAGIC_SIGNATURES)
    is_webp = len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    if not (is_pdf or is_image or is_webp):
        raise ValidationError(
            "Comprovante inválido: envie apenas PDF, PNG, JPEG ou WEBP."
        )
