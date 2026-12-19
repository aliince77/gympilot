import io
import openpyxl
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from apps.members.models import Member
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Tenant

User = get_user_model()


@pytest.mark.django_db
def test_imp01_bulk_import_members_from_xlsx_and_csv():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    owner = User.objects.create_user(username="owner", password="pw")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)
    Member.objects.create(tenant=tenant, first_name="Mevcut", last_name="Üye", phone="5550001")

    client = APIClient()
    client.force_authenticate(user=owner)

    # 1. CSV upload with semicolon delimiter (1 new, 1 duplicate phone)
    csv_content = "Ad;Soyad;Telefon;E-posta\nAyşe;Kaya;5550002;ayse@test.com\nMevcut;Üye;5550001;\n".encode("utf-8")
    csv_file = SimpleUploadedFile("uyeler.csv", csv_content, content_type="text/csv")
    csv_res = client.post(
        "/api/v1/members/import/",
        {"file": csv_file},
        format="multipart",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert csv_res.status_code == 200
    assert csv_res.json()["created_count"] == 1
    assert csv_res.json()["skipped_duplicates"] == 1

    # 2. Excel (.xlsx) upload (1 new)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Ad", "Soyad", "Telefon", "E-posta"])
    ws.append(["Can", "Demir", "5550003", "can@test.com"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    xlsx_file = SimpleUploadedFile(
        "uyeler.xlsx",
        buf.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    xlsx_res = client.post(
        "/api/v1/members/import/",
        {"file": xlsx_file},
        format="multipart",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert xlsx_res.status_code == 200
    assert xlsx_res.json()["created_count"] == 1
    assert Member.objects.filter(tenant=tenant).count() == 3
