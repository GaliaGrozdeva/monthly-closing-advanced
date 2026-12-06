from django.tasks import task

from .models import Dossier


@task
def build_missing_report(user_id, year, month):
    dossiers = (
        Dossier.objects.filter(company__members__pk=user_id, year=year, month=month)
        .select_related("company")
        .prefetch_related(
            "expected_documents__document_type", "expected_documents__uploads"
        )
        .order_by("company__name")
    )
    rows = []
    total = 0
    for dossier in dossiers:
        missing = dossier.missing_documents()
        if missing:
            rows.append(
                {
                    "company_id": dossier.company_id,
                    "company_name": dossier.company.name,
                    "eik": dossier.company.eik,
                    "missing": missing,
                }
            )
            total += len(missing)
    return {"year": year, "month": month, "total_missing": total, "companies": rows}
