import csv
import io
from django.db import IntegrityError
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import Member
from .serializers import MemberSerializer


class MemberListCreateView(generics.ListCreateAPIView):
    """Lists members or registers a new member with duplicate phone/email check."""

    serializer_class = MemberSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]
        return [
            RoleChoices.OWNER,
            RoleChoices.MANAGER,
            RoleChoices.RECEPTION,
            RoleChoices.ACCOUNTANT,
            RoleChoices.MEMBER,
        ]

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = Member.objects.filter(tenant=self.request.tenant).order_by("-created_at")
        staff_roles = {
            RoleChoices.OWNER,
            RoleChoices.MANAGER,
            RoleChoices.RECEPTION,
            RoleChoices.ACCOUNTANT,
        }
        if any(m.role in staff_roles for m in memberships):
            return qs
        return qs.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        get_active_tenant_memberships(request)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = serializer.validated_data["phone"]
        email = serializer.validated_data.get("email", "")
        dup_query = Q(phone=phone)
        if email:
            dup_query |= Q(email=email)

        if Member.objects.filter(tenant=request.tenant).filter(dup_query).exists():
            return Response(
                {
                    "code": "DUPLICATE_MEMBER",
                    "message": "Bu telefon veya e-posta adresi ile kayıtlı bir üye zaten var.",
                    "details": {"phone": phone, "email": email},
                },
                status=status.HTTP_409_CONFLICT,
            )

        try:
            member = serializer.save(tenant=request.tenant)
        except IntegrityError:
            return Response(
                {
                    "code": "DUPLICATE_MEMBER",
                    "message": "Bu telefon veya e-posta adresi ile kayıtlı bir üye zaten var.",
                    "details": None,
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(self.get_serializer(member).data, status=status.HTTP_201_CREATED)


def _normalize_header(val: str) -> str:
    return val.strip().lower().replace("ı", "i").replace("ş", "s").replace("ğ", "g").replace("ü", "u").replace("ö", "o").replace("ç", "c")


def _extract_rows_from_upload(uploaded_file) -> list[dict]:
    filename = (uploaded_file.name or "").lower()
    if filename.endswith(".xlsx"):
        import openpyxl

        wb = openpyxl.load_workbook(uploaded_file, read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        try:
            raw_headers = next(rows_iter)
        except StopIteration:
            return []
        headers = [_normalize_header(str(h or "")) for h in raw_headers]
        parsed = []
        for row in rows_iter:
            if not any(cell is not None and str(cell).strip() for cell in row):
                continue
            parsed.append({headers[i]: (str(row[i]).strip() if i < len(row) and row[i] is not None else "") for i in range(len(headers))})
        return parsed

    # CSV fallback (handles both comma and Turkish Excel semicolon)
    raw_bytes = uploaded_file.read()
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    sample = text[:1024]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        return []
    parsed = []
    for row in reader:
        norm = {_normalize_header(k or ""): (v or "").strip() for k, v in row.items()}
        if any(norm.values()):
            parsed.append(norm)
    return parsed


class MemberImportView(APIView):
    """Bulk imports members from .xlsx or .csv file, skipping duplicates safely."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            raise ValidationError({"file": "Lütfen bir .xlsx veya .csv dosyası seçin."})

        rows = _extract_rows_from_upload(uploaded)
        created_count = 0
        skipped_duplicates = 0
        errors = []

        for idx, row in enumerate(rows, start=2):
            first_name = row.get("ad") or row.get("first_name") or row.get("isim") or ""
            last_name = row.get("soyad") or row.get("last_name") or row.get("soyisim") or ""
            phone = row.get("telefon") or row.get("phone") or row.get("tel") or ""
            email = row.get("e-posta") or row.get("eposta") or row.get("email") or ""

            if not first_name or not last_name or not phone:
                errors.append(f"Satır {idx}: Ad, Soyad ve Telefon zorunludur.")
                continue

            dup_q = Q(phone=phone)
            if email:
                dup_q |= Q(email=email)
            if Member.objects.filter(tenant=request.tenant).filter(dup_q).exists():
                skipped_duplicates += 1
                continue

            Member.objects.create(
                tenant=request.tenant,
                first_name=first_name[:100],
                last_name=last_name[:100],
                phone=phone[:32],
                email=email,
            )
            created_count += 1

        return Response(
            {
                "created_count": created_count,
                "skipped_duplicates": skipped_duplicates,
                "errors": errors[:10],
            },
            status=status.HTTP_200_OK,
        )
