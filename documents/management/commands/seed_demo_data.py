from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from documents.models import DocumentRequest, DocumentType, StatusHistory

User = get_user_model()

ACCOUNTS = [
    # username, email, password, role, first, last
    ("admin_test", "admin_test@brph.test", "AdminTest#2026", "admin", "Barangay", "Admin"),
    ("resident_test", "resident_test@brph.test", "ResidentTest#2026", "resident", "Juan", "Dela Cruz"),
    ("resident_test2", "resident_test2@brph.test", "ResidentTest#2026", "resident", "Maria", "Santos"),
]

# (resident username, document type, status)
REQUESTS = [
    ("resident_test", "Barangay Clearance", "pending"),
    ("resident_test", "Certificate of Residency", "under_review"),
    ("resident_test", "Certificate of Indigency", "released"),
    ("resident_test2", "Barangay Clearance", "approved"),
    ("resident_test2", "Certificate of Residency", "ready"),
]


class Command(BaseCommand):
    help = "Create one test account per role and sample requests for the demo (safe to re-run)."

    def handle(self, *args, **options):
        users = {}
        for username, email, pw, role, first, last in ACCOUNTS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "role": role, "first_name": first, "last_name": last,
                          "address": "Barangay Sample, Cebu City", "contact_number": "09171234567"})
            if created:
                user.set_password(pw)
                user.save()
            users[username] = user
            self.stdout.write(f"{'Created' if created else 'Exists '}: {username} ({role})")

        admin = users["admin_test"]
        for uname, type_name, status in REQUESTS:
            try:
                doc_type = DocumentType.objects.get(name=type_name)
            except DocumentType.DoesNotExist:
                self.stdout.write(self.style.WARNING("Run seed_document_types first."))
                return
            req, created = DocumentRequest.objects.get_or_create(
                resident=users[uname], document_type=doc_type, status=status,
                defaults={"purpose": "Employment requirement", "copies": 1,
                          "preferred_pickup_date": timezone.localdate() + timedelta(days=5),
                          "processed_by": admin if status != "pending" else None})
            if created:
                StatusHistory.objects.create(request=req, old_status="", new_status="pending",
                                             changed_by=users[uname], remarks="Request submitted")
                if status != "pending":
                    StatusHistory.objects.create(request=req, old_status="pending", new_status=status,
                                                 changed_by=admin, remarks="Updated by admin")
            self.stdout.write(f"{'Created' if created else 'Exists '}: {req.reference_no} [{status}]")