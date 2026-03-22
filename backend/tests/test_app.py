from fastapi.testclient import TestClient

from app.main import app


def test_core_endpoints() -> None:
    with TestClient(app) as client:
        for path in [
            "/health",
            "/api/overview",
            "/api/companies",
            "/api/activities",
            "/api/reports",
            "/api/settings",
        ]:
            response = client.get(path)
            assert response.status_code == 200, path


def test_company_detail_and_exports() -> None:
    with TestClient(app) as client:
        companies = client.get("/api/companies").json()
        assert companies
        slug = companies[0]["slug"]

        detail = client.get(f"/api/companies/{slug}")
        assert detail.status_code == 200
        assert detail.json()["slug"] == slug

        csv_export = client.get("/api/exports/variances.csv")
        assert csv_export.status_code == 200
        assert "attachment; filename=variance-report.csv" == csv_export.headers["content-disposition"]

        pdf_export = client.get("/api/exports/financial-package.pdf")
        assert pdf_export.status_code == 200
        assert pdf_export.headers["content-type"] == "application/pdf"


def test_email_preview_and_run_close() -> None:
    with TestClient(app) as client:
        preview = client.get("/api/reports/email-preview")
        assert preview.status_code == 200
        assert "Apex Capital Daily Close Summary" in preview.text

        run_close = client.post("/api/admin/run-close")
        assert run_close.status_code == 200
        assert run_close.json()["status"] == "queued"
