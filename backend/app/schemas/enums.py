"""Closed vocabularies. Used by database CHECK constraints, API schemas and LLM tool schemas.

Values are stored as their .value strings. Adding a member requires a migration that extends the
CHECK constraint, otherwise the database rejects it.
"""

from enum import StrEnum


class Source(StrEnum):
    GREENHOUSE = "greenhouse"
    LEVER = "lever"
    ASHBY = "ashby"


class EmployerType(StrEnum):
    STARTUP = "startup"
    SCALEUP = "scaleup"
    ENTERPRISE = "enterprise"
    RESEARCH_ORG = "research_org"
    NONPROFIT = "nonprofit"
    AGENCY = "agency"
    UNKNOWN = "unknown"


class IndustrySource(StrEnum):
    MANUAL = "manual"
    LLM = "llm"
    UNKNOWN = "unknown"


class WorkMode(StrEnum):
    ONSITE = "onsite"
    HYBRID = "hybrid"
    REMOTE = "remote"
    UNKNOWN = "unknown"


class EmploymentType(StrEnum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"
    UNKNOWN = "unknown"


class Seniority(StrEnum):
    INTERN = "intern"
    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"
    STAFF_PLUS = "staff_plus"
    MANAGER_PLUS = "manager_plus"
    UNKNOWN = "unknown"


class SalaryPeriod(StrEnum):
    YEAR = "year"
    MONTH = "month"
    HOUR = "hour"


class JobStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
