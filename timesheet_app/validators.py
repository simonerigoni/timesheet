"""Validators for the payslip upload: a real PDF within the configured size limit."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible

PDF_HEADER = b"%PDF-"


@deconstructible
class PdfContentValidator:
    """Reject a file whose content does not start with the PDF header, even if it is named .pdf."""

    def __call__(self, file):
        position = file.tell() if hasattr(file, "tell") else 0
        try:
            file.seek(0)
            header = file.read(len(PDF_HEADER))
        finally:
            if hasattr(file, "seek"):
                file.seek(position)
        if header != PDF_HEADER:
            raise ValidationError("The payslip must be a PDF file.")

    def __eq__(self, other):
        return type(other) is PdfContentValidator


@deconstructible
class MaxUploadSizeValidator:
    """Reject a file larger than TIMESHEET_MAX_UPLOAD_MB megabytes."""

    def __call__(self, file):
        max_mb = settings.TIMESHEET_MAX_UPLOAD_MB
        max_bytes = max_mb * 1024 * 1024
        if file.size > max_bytes:
            raise ValidationError(f"The payslip must be at most {max_mb} MB.")

    def __eq__(self, other):
        return type(other) is MaxUploadSizeValidator
