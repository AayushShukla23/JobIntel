from __future__ import annotations

from decimal import Decimal

import pytest

from app.extraction.employment import extract_employment_type
from app.extraction.experience import extract_experience
from app.extraction.extractor import extract_job
from app.extraction.locations import extract_locations
from app.extraction.salary import extract_salary
from app.extraction.seniority import extract_seniority
from app.extraction.types import Evidenced, ExperienceFinding, JobText, SalaryFinding
from app.extraction.work_mode import extract_work_mode


def _job(
    title: str = "Backend Engineer",
    location: str | None = "Remote",
    description: str | None = None,
) -> JobText:
    return JobText(title=title, location_raw=location, description_text=description)


@pytest.mark.parametrize(
    ("job", "expected"),
    [
        (_job(location="Remote, US"), Evidenced("remote", "Remote")),
        (
            _job(location="New York, NY", description="This role is hybrid, 3 days in office."),
            Evidenced("hybrid", "This role is hybrid"),
        ),
        (_job(location="New York, NY", description="We are a remote-first company."), None),
        (_job(location="Remote or Hybrid"), None),
        (_job(title="Hybrid Engineer", location="Remote"), None),
        (_job(location="Berlin, Germany"), None),
    ],
)
def test_work_mode(job: JobText, expected: Evidenced | None) -> None:
    assert extract_work_mode(job) == expected


@pytest.mark.parametrize(
    ("job", "expected"),
    [
        (_job(title="Senior Backend Engineer (Full-time)"), Evidenced("full_time", "Full-time")),
        (_job(title="Software Engineer Intern (Full-time)"), None),
        (
            _job(description="Employment type: Part-time."),
            Evidenced("part_time", "Employment type: Part-time"),
        ),
        (_job(description="Our full-time employees enjoy free lunch."), None),
        (_job(title="Contract Recruiter"), Evidenced("contract", "Contract")),
    ],
)
def test_employment_type(job: JobText, expected: Evidenced | None) -> None:
    assert extract_employment_type(job) == expected


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Senior Backend Engineer", Evidenced("senior", "Senior")),
        ("Senior Staff Engineer", Evidenced("staff_plus", "Staff")),
        ("Engineering Manager", Evidenced("manager_plus", "Engineering Manager")),
        ("People Manager", Evidenced("manager_plus", "People Manager")),
        ("Director of Engineering", Evidenced("manager_plus", "Director")),
        ("Head of Engineering", Evidenced("manager_plus", "Head of")),
        ("Vice President of Engineering", Evidenced("manager_plus", "Vice President")),
        ("VP of Engineering", Evidenced("manager_plus", "VP")),
        ("Chief Technology Officer", Evidenced("manager_plus", "Chief")),
        ("Product Manager", None),
        ("Senior Product Manager", Evidenced("senior", "Senior")),
        ("Staff Product Manager", Evidenced("staff_plus", "Staff")),
        ("Junior Developer", Evidenced("entry", "Junior")),
        ("Backend Engineer Intern", Evidenced("intern", "Intern")),
        ("Sr. Data Engineer", Evidenced("senior", "Sr.")),
        ("Software Engineer", None),
    ],
)
def test_seniority_from_title(title: str, expected: Evidenced | None) -> None:
    assert extract_seniority(_job(title=title)) == expected


def test_seniority_from_explicit_description_phrase() -> None:
    job = _job(description="This is a senior-level role.")
    assert extract_seniority(job) == Evidenced("senior", "senior-level role")


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        (
            "The range is $120k\u2013$150k per year.",
            SalaryFinding(
                minimum=Decimal("120000"),
                maximum=Decimal("150000"),
                currency="USD",
                period="year",
                evidence="$120k\u2013$150k per year",
            ),
        ),
        (
            "Pay: \u00a360,000 per year.",
            SalaryFinding(
                minimum=Decimal("60000"),
                maximum=Decimal("60000"),
                currency="GBP",
                period="year",
                evidence="\u00a360,000 per year",
            ),
        ),
        (
            "Pay is $45 an hour.",
            SalaryFinding(
                minimum=Decimal("45"),
                maximum=Decimal("45"),
                currency="USD",
                period="hour",
                evidence="$45 an hour",
            ),
        ),
        (
            "Pay: $50/hr.",
            SalaryFinding(
                minimum=Decimal("50"),
                maximum=Decimal("50"),
                currency="USD",
                period="hour",
                evidence="$50/hr",
            ),
        ),
        (
            "Salary: USD 120,000 annually.",
            SalaryFinding(
                minimum=Decimal("120000"),
                maximum=Decimal("120000"),
                currency="USD",
                period="year",
                evidence="USD 120,000 annually",
            ),
        ),
        (
            "Compensation: $120,000 - $150,000 per year",
            SalaryFinding(
                minimum=Decimal("120000"),
                maximum=Decimal("150000"),
                currency="USD",
                period="year",
                evidence="$120,000 - $150,000 per year",
            ),
        ),
        ("Competitive salary.", None),
        ("We serve 120,000 customers per year.", None),
        ("The range is $120k\u2013$150k.", None),
        ("Our grant is $5 million per year.", None),
        ("Pay: $2,000 per week.", None),
        ("Earn $100,000 per year in NYC, or $80,000 per year remote.", None),
    ],
)
def test_salary(description: str, expected: SalaryFinding | None) -> None:
    assert extract_salary(_job(description=description)) == expected


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        (
            "You have 3+ years of experience with Python.",
            ExperienceFinding(years=3, evidence="3+ years of experience"),
        ),
        (
            "Requires 3-5 years of professional experience.",
            ExperienceFinding(years=3, evidence="3-5 years of professional experience"),
        ),
        (
            "Minimum of 5 years experience.",
            ExperienceFinding(years=5, evidence="5 years experience"),
        ),
        (
            "Requires 5+ years of experience. Preferred: 8+ years of experience.",
            ExperienceFinding(years=5, evidence="5+ years of experience"),
        ),
        ("We have 10 years of experience building products.", None),
        ("Our team has 5+ years experience.", None),
        ("Requires 3+ years of experience; 7+ years of experience for senior roles.", None),
    ],
)
def test_experience(description: str, expected: ExperienceFinding | None) -> None:
    assert extract_experience(_job(description=description)) == expected


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("New York, NY; Remote", ("New York, NY",)),
        ("San Francisco, CA | London, UK", ("San Francisco, CA", "London, UK")),
        ("Remote", ()),
        ("Bengaluru, Karnataka, India", ()),
    ],
)
def test_locations(location: str, expected: tuple[str, ...]) -> None:
    assert extract_locations(_job(location=location)) == expected


def test_every_evidence_string_is_literal() -> None:
    job = _job(
        title="Senior Engineer (Full-time)",
        location="Remote, US",
        description=(
            "Pay: $120k\u2013$150k per year. Requires 3+ years of experience. This role is remote."
        ),
    )
    result = extract_job(job)
    fields = (job.title, job.location_raw or "", job.description_text or "")
    evidence: list[str] = []
    for categorical in (result.work_mode, result.employment_type, result.seniority):
        if categorical is not None:
            evidence.append(categorical.evidence)
    if result.salary is not None:
        evidence.append(result.salary.evidence)
    if result.experience is not None:
        evidence.append(result.experience.evidence)
    assert len(evidence) == 5
    for text in evidence:
        assert any(text in field for field in fields), text
