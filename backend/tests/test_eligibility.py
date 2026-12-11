from datetime import datetime, timedelta, timezone

from app.models.opportunity import Opportunity
from app.models.profile import StudentProfile
from app.services.eligibility import evaluate_eligibility


def _make_profile(**kwargs):
    defaults = dict(
        user_id="u1",
        college="NIT",
        branch="Computer Science and Engineering",
        cgpa=8.2,
        graduation_year=2027,
        active_backlogs=0,
        backlog_history=0,
        skills=["Python", "React"],
    )
    defaults.update(kwargs)
    return StudentProfile(**defaults)


def test_eligibility_all_statuses():
    now = datetime.now(timezone.utc)
    profile = _make_profile()

    # 1. Eligible
    opp_ok = Opportunity(
        company_name="Alpha",
        job_role="SDE",
        eligible_branches=["CSE", "IT"],
        eligible_batches=[2027],
        min_cgpa=7.5,
        max_active_backlogs=0,
        application_deadline=now + timedelta(days=3),
    )
    status, _, _, _ = evaluate_eligibility(opp_ok, profile, now=now)
    assert status == "Eligible"

    # 2. Not Eligible (CGPA)
    opp_cgpa = Opportunity(
        company_name="Beta",
        job_role="SDE",
        eligible_branches=["CSE"],
        eligible_batches=[2027],
        min_cgpa=9.0,
        max_active_backlogs=0,
        application_deadline=now + timedelta(days=3),
    )
    status, _, summary, _ = evaluate_eligibility(opp_cgpa, profile, now=now)
    assert status == "Not Eligible"
    assert "Minimum CGPA" in summary

    # 3. Deadline Passed
    opp_past = Opportunity(
        company_name="Gamma",
        job_role="SDE",
        eligible_branches=["CSE"],
        eligible_batches=[2027],
        application_deadline=now - timedelta(hours=2),
    )
    status, _, _, _ = evaluate_eligibility(opp_past, profile, now=now)
    assert status == "Deadline Passed"

    # 4. Needs Verification (uncertain fields or missing deadline)
    opp_uncertain = Opportunity(
        company_name="Delta",
        job_role="SDE",
        eligible_branches=["CSE"],
        eligible_batches=[2027],
        application_deadline=None,
    )
    status, _, _, _ = evaluate_eligibility(opp_uncertain, profile, now=now)
    assert status == "Needs Verification"

    # 5. Insufficient Information (profile missing CGPA)
    profile_incomplete = _make_profile(cgpa=None)
    status, _, _, _ = evaluate_eligibility(opp_ok, profile_incomplete, now=now)
    assert status == "Insufficient Information"
