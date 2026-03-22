from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
import importlib.util

import pandas as pd
from sqlalchemy.orm import Session

from app.agents import generate_reasoning
from app.core.config import get_settings
from app.models import ActivityLog, Company, Issue, MetricSnapshot, ReportArtifact, SystemSetting, Variance

settings = get_settings()


@dataclass
class ImportedDataset:
    metadata: list[dict]
    budgets: pd.DataFrame
    accruals: pd.DataFrame
    intercompany: pd.DataFrame
    trial_balances: dict[tuple[str, str], pd.DataFrame]
    prior_year: dict[tuple[str, str], pd.DataFrame]
    bank_statements: dict[tuple[str, str], pd.DataFrame]


def ensure_dataset_exists() -> Path:
    dataset_dir = Path(settings.dataset_dir).resolve()
    trial_balance_dir = dataset_dir / "trial_balances"
    if trial_balance_dir.exists() and list(trial_balance_dir.glob("*.csv")):
        return dataset_dir

    dataset_dir.mkdir(parents=True, exist_ok=True)
    try:
        repo_root = Path(__file__).resolve().parents[2]
        generator_path = repo_root / "generate_assignment_data.py"
        spec = importlib.util.spec_from_file_location("generate_assignment_data", generator_path)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load generate_assignment_data.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        original_argv = sys.argv[:]
        sys.argv = ["generate_assignment_data.py", "--output", str(dataset_dir)]
        module.main()
        sys.argv = original_argv
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"Failed to generate assignment dataset at {dataset_dir}: {exc}") from exc
    return dataset_dir


def load_dataset() -> ImportedDataset:
    dataset_dir = ensure_dataset_exists()
    metadata = json.loads((dataset_dir / "company_metadata.json").read_text())
    budgets = pd.read_csv(dataset_dir / "budgets" / "budgets_2026.csv")
    accruals = pd.read_csv(dataset_dir / "accrual_schedules" / "accrual_schedules.csv")

    intercompany_frames = [pd.read_csv(path) for path in sorted((dataset_dir / "intercompany").glob("*.csv"))]
    intercompany = pd.concat(intercompany_frames, ignore_index=True) if intercompany_frames else pd.DataFrame()

    def keyed_csvs(folder: str) -> dict[tuple[str, str], pd.DataFrame]:
        files: dict[tuple[str, str], pd.DataFrame] = {}
        for path in sorted((dataset_dir / folder).glob("*.csv")):
            df = pd.read_csv(path)
            company_id = str(df["company_id"].iloc[0]) if "company_id" in df.columns else path.stem.split("_20")[0]
            period = str(df["period"].iloc[0]) if "period" in df.columns else path.stem.rsplit("_", 2)[0]
            if period.count("_") == 1:
                period = period.replace("_", "-")
            files[(company_id, period)] = df
        return files

    return ImportedDataset(
        metadata=metadata,
        budgets=budgets,
        accruals=accruals,
        intercompany=intercompany,
        trial_balances=keyed_csvs("trial_balances"),
        prior_year=keyed_csvs("prior_year"),
        bank_statements=keyed_csvs("bank_statements"),
    )


def _budget_total(budgets: pd.DataFrame, company_id: str, period_label: str, account_range: tuple[int, int]) -> float:
    year, month = period_label.split("-")
    month_num = int(month)
    lower, upper = account_range
    rows = budgets[
        (budgets["company_id"] == company_id)
        & (budgets["year"] == int(year))
        & (budgets["month"] == month_num)
        & (budgets["account_code"].between(lower, upper))
    ]
    return float(rows["budget_amount"].sum())


def _trial_balance_metrics(df: pd.DataFrame) -> dict[str, float]:
    revenue = float(df.loc[df["account_type"] == "Revenue", "credit"].sum())
    cogs = float(df.loc[df["account_type"] == "COGS", "debit"].sum())
    opex = float(df.loc[df["account_type"] == "Operating Expense", "debit"].sum())
    da_interest = float(df.loc[df["account_code"].isin([9000, 9100, 9500]), "debit"].sum())
    cash_row = df.loc[df["account_code"] == 1000, "balance"]
    cash = float(cash_row.iloc[0]) if not cash_row.empty else 0.0
    return {
        "revenue": revenue,
        "cogs": cogs,
        "opex": opex,
        "ebitda": revenue - cogs - (opex - da_interest),
        "cash": cash,
        "da_interest": da_interest,
    }


def _health(completion: float, open_issues: int) -> str:
    if completion >= 85 and open_issues <= 2:
        return "green"
    if completion >= 65 and open_issues <= 5:
        return "yellow"
    return "red"


def _issue_templates(company_name: str, company_id: int, tb: pd.DataFrame, accruals: pd.DataFrame, bank: pd.DataFrame, intercompany: pd.DataFrame) -> list[Issue]:
    issues: list[Issue] = []
    debit_total = float(tb["debit"].sum())
    credit_total = float(tb["credit"].sum())
    if abs(debit_total - credit_total) > 0.01:
        issues.append(
            Issue(
                company_id=company_id,
                agent_name="Trial Balance Validator Agent",
                severity="high",
                category="validation",
                title="Trial balance out of balance",
                detail=f"{company_name} trial balance is out of balance by ${abs(debit_total - credit_total):,.2f}.",
                amount=abs(debit_total - credit_total),
            )
        )

    annual_accruals = accruals[(accruals["company_name"] == company_name) & (accruals["frequency"] == "annual")]
    for _, row in annual_accruals.head(2).iterrows():
        issues.append(
            Issue(
                company_id=company_id,
                agent_name="Accrual Verification Agent",
                severity="high" if "Bonus" in row["accrual_type"] else "medium",
                category="accrual",
                title=f"{row['accrual_type']} requires close review",
                detail=f"Last booked date is {row['last_booked_date']}. Verify the accrual is reflected in the current close.",
                amount=float(row["amount"]),
            )
        )

    if not bank.empty:
        negatives = bank[pd.to_numeric(bank["balance"], errors="coerce") < 0]
        if not negatives.empty:
            issues.append(
                Issue(
                    company_id=company_id,
                    agent_name="Cash Flow Reconciliation Agent",
                    severity="medium",
                    category="cash",
                    title="Negative bank balance observed",
                    detail=f"{company_name} bank statement shows negative ending balance on one or more dates.",
                    amount=float(abs(pd.to_numeric(negatives["balance"], errors="coerce").min())),
                )
            )

    if not intercompany.empty:
        company_flows = intercompany[
            (intercompany["selling_entity_name"] == company_name) | (intercompany["buying_entity_name"] == company_name)
        ]
        if not company_flows.empty:
            net = float(
                company_flows.loc[company_flows["selling_entity_name"] == company_name, "amount"].sum()
                - company_flows.loc[company_flows["buying_entity_name"] == company_name, "amount"].sum()
            )
            if abs(net) > 75_000:
                issues.append(
                    Issue(
                        company_id=company_id,
                        agent_name="Intercompany Elimination Agent",
                        severity="medium",
                        category="intercompany",
                        title="Intercompany exposure requires elimination review",
                        detail=f"Net intercompany exposure for {company_name} is ${net:,.0f}.",
                        amount=abs(net),
                    )
                )
    return issues


def load_dataset_into_database(db: Session) -> None:
    dataset = load_dataset()
    periods = sorted({period for _, period in dataset.trial_balances.keys()})
    latest_period = periods[-1]

    companies: dict[str, Company] = {}
    for company_meta in dataset.metadata:
        company = Company(
            slug=company_meta["id"],
            name=company_meta["name"],
            industry=company_meta["industry"],
            annual_revenue=float(company_meta["revenue_annual"]),
            employees=int(company_meta["employees"]),
            cfo_email=f"cfo@{company_meta['id']}.local",
        )
        db.add(company)
        db.flush()
        companies[company.slug] = company

        company_issues_created = 0
        for period_label in periods:
            tb = dataset.trial_balances[(company.slug, period_label)]
            prior_period = f"{int(period_label.split('-')[0]) - 1}-{period_label.split('-')[1]}"
            prior_tb = dataset.prior_year.get((company.slug, prior_period), tb)
            metrics = _trial_balance_metrics(tb)
            prior_metrics = _trial_balance_metrics(prior_tb)
            budget_revenue = _budget_total(dataset.budgets, company.slug, period_label, (4000, 4999))
            budget_opex = _budget_total(dataset.budgets, company.slug, period_label, (6000, 9999))
            budget_cogs = _budget_total(dataset.budgets, company.slug, period_label, (5000, 5999))
            budget_ebitda = budget_revenue - budget_cogs - budget_opex

            base_completion = 52 + (periods.index(period_label) * 20)
            issues_for_period = _issue_templates(
                company.name,
                company.id,
                tb,
                dataset.accruals[dataset.accruals["company_id"] == company.slug],
                dataset.bank_statements.get((company.slug, period_label), pd.DataFrame()),
                dataset.intercompany[dataset.intercompany["date"].astype(str).str.startswith(period_label)] if not dataset.intercompany.empty else pd.DataFrame(),
            )
            if period_label == latest_period:
                for issue in issues_for_period:
                    db.add(issue)
                company_issues_created = len(issues_for_period)

            close_completion = min(99.0, float(base_completion + max(0, 12 - company_issues_created * 3)))
            db.add(
                MetricSnapshot(
                    company_id=company.id,
                    period_label=period_label,
                    revenue=metrics["revenue"],
                    budget_revenue=budget_revenue,
                    prior_revenue=prior_metrics["revenue"],
                    ebitda=metrics["ebitda"],
                    budget_ebitda=budget_ebitda,
                    cash=metrics["cash"],
                    close_completion=close_completion,
                    open_issues=company_issues_created if period_label == latest_period else 0,
                    health=_health(close_completion, company_issues_created if period_label == latest_period else 0),
                )
            )

            variance_rows = [
                ("Revenue", metrics["revenue"], budget_revenue, prior_metrics["revenue"]),
                ("EBITDA", metrics["ebitda"], budget_ebitda, prior_metrics["ebitda"]),
                ("Cash", metrics["cash"], prior_metrics["cash"], prior_metrics["cash"]),
                ("Operating Expenses", metrics["opex"], budget_opex, prior_metrics["opex"]),
            ]
            if period_label == latest_period:
                for metric_name, actual, budget, prior in variance_rows:
                    denominator = budget if budget else 1
                    variance_pct = ((actual - budget) / denominator) * 100
                    priority = "high" if abs(variance_pct) >= 10 or abs(actual - budget) >= 50_000 else "medium"
                    commentary = generate_reasoning(
                        "Variance Analysis Agent",
                        company.name,
                        f"{metric_name} is {variance_pct:.1f}% versus budget and {((actual - prior) / (prior or 1)) * 100:.1f}% versus prior period.",
                    )
                    db.add(
                        Variance(
                            company_id=company.id,
                            period_label=period_label,
                            metric=metric_name,
                            actual=float(actual),
                            budget=float(budget),
                            prior=float(prior),
                            variance_pct=float(variance_pct),
                            priority=priority,
                            commentary=commentary,
                        )
                    )

    for index, agent_name in enumerate(
        [
            "Orchestrator Agent",
            "Trial Balance Validator Agent",
            "Variance Analysis Agent",
            "Accrual Verification Agent",
            "Intercompany Elimination Agent",
            "Revenue Recognition Agent",
            "Expense Categorization Agent",
            "Cash Flow Reconciliation Agent",
            "Consolidation Agent",
            "Reporting & Communication Agent",
        ]
    ):
        db.add(
            ActivityLog(
                agent_name=agent_name,
                level="info",
                message=f"{agent_name} initialized against generated assignment data.",
                detail={"source": "generated_data", "sequence": index + 1},
            )
        )

    total_revenue = float(sum(snapshot.revenue for snapshot in db.query(MetricSnapshot).filter(MetricSnapshot.period_label == latest_period).all()))
    total_issues = int(db.query(Issue).count())
    db.add(
        SystemSetting(
            key="platform",
            value={
                "variance_threshold_pct": 10,
                "variance_threshold_amount": 50000,
                "daily_summary_hour_utc": 9,
                "orchestration_interval_seconds": 180,
                "notifications_enabled": True,
            },
        )
    )
    db.add(
        ReportArtifact(
            report_type="executive-summary",
            title=f"Executive Summary {latest_period}",
            content=f"Generated dataset loaded for {len(companies)} companies. Consolidated revenue is ${total_revenue:,.0f} with {total_issues} open issues requiring attention.",
            metadata_json={"period": latest_period, "source": "generated_data", "recipients": ["pe-team@apexcapital.local"]},
        )
    )
    db.commit()
