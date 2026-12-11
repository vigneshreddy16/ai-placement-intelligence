from datetime import datetime, timedelta, timezone

from app.schemas.opportunity import ExtractedOpportunitySchema
from app.services.deduplication import canonicalize_url, find_duplicate_opportunity
from app.models.opportunity import Opportunity


def test_canonicalize_url_strips_tracking_params():
    u1 = canonicalize_url("https://jobs.example.com/apply/123/?utm_source=tg&ref=group1")
    u2 = canonicalize_url("https://jobs.example.com/apply/123")
    assert u1 == u2


def test_duplicate_detection_flags_conflicting_deadlines(db_session):
    dl1 = datetime.now(timezone.utc) + timedelta(days=3)
    dl2 = datetime.now(timezone.utc) + timedelta(days=5)

    opp = Opportunity(
        company_name="Nimbus AI Pvt Ltd",
        job_role="Software Development Engineer",
        eligible_batches=[2027],
        application_deadline=dl1,
        application_link="https://nimbus.ai/careers/sde",
        canonical_url=canonicalize_url("https://nimbus.ai/careers/sde"),
    )
    db_session.add(opp)
    db_session.commit()

    cand = ExtractedOpportunitySchema(
        company_name="Nimbus AI",
        job_role="SDE",
        eligible_batches=[2027],
        application_deadline=dl2,
        application_link="https://nimbus.ai/careers/sde?utm_medium=linkedin",
    )
    match = find_duplicate_opportunity(db_session, cand)
    assert match.matched_opportunity is not None
    assert match.matched_opportunity.id == opp.id
    assert match.deadline_conflict is True
