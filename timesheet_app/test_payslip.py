"""Payslip uploads must be PDFs and within the configured size limit."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from timesheet_app.forms import PaycheckForm

pytestmark = pytest.mark.django_db

PDF_CONTENT = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"


def _form(content=PDF_CONTENT, name="payslip.pdf"):
    payslip = SimpleUploadedFile(name, content, content_type="application/pdf")
    return PaycheckForm(
        data={"date": "2099-01-27", "gross_salary": "0", "net_salary": "0"},
        files={"payslip": payslip},
    )


def test_valid_pdf_is_accepted():
    form = _form()
    assert form.is_valid(), form.errors
    paycheck = form.save()
    assert paycheck.payslip.name.endswith(".pdf")


def test_payslip_is_optional():
    form = PaycheckForm(data={"date": "2099-01-27", "gross_salary": "0", "net_salary": "0"})
    assert form.is_valid(), form.errors
    assert not form.save().payslip


def test_wrong_extension_is_rejected():
    form = _form(name="payslip.txt")
    assert form.is_valid() is False
    assert "pdf" in str(form.errors["payslip"][0]).lower()


def test_fake_pdf_content_is_rejected():
    form = _form(content=b"this is not a pdf")
    assert form.is_valid() is False
    assert "pdf" in str(form.errors["payslip"][0]).lower()


@override_settings(TIMESHEET_MAX_UPLOAD_MB=1)
def test_file_over_the_size_limit_is_rejected():
    content = b"%PDF-1.4\n" + b"x" * (1024 * 1024)
    form = _form(content=content)
    assert form.is_valid() is False
    assert "1 MB" in form.errors["payslip"][0]
