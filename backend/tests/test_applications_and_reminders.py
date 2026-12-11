from datetime import datetime, timedelta, timezone

from app.models.notification import Notification, Reminder
from app.services.reminder_service import process_due_reminders


def test_full_submission_tracking_and_reminder_deduplication(client, db_session):
    reg = client.post(
        "/api/auth/register",
        json={"email": "flow@college.edu", "full_name": "Karan", "password": "Password123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    client.put(
        "/api/profile",
        headers=headers,
        json={
            "college": "VIT",
            "branch": "CSE",
            "cgpa": 8.5,
            "graduation_year": 2027,
            "active_backlogs": 0,
            "backlog_history": 0,
            "skills": ["Python"],
            "preferred_roles": ["SDE"],
            "preferred_locations": ["Remote"],
            "notify_web": True,
            "notify_telegram": False,
            "notify_email": False,
            "remind_48h": True,
            "remind_6h": True,
            "complete_onboarding": True,
        },
    )

    deadline = (datetime.now(timezone.utc) + timedelta(hours=30)).strftime("%Y-%m-%d %H:%M")
    sub = client.post(
        "/api/opportunities/submit",
        headers=headers,
        json={
            "source_type": "whatsapp_forward",
            "raw_text": (
                f"Company: CloudScale\nRole: Backend Intern\nEligible: CSE 2027 Batch\n"
                f"Minimum CGPA: 7.5\nNo active backlogs\nDeadline: {deadline}\n"
                f"Apply: https://cloudscale.example.com/apply"
            ),
        },
    )
    assert sub.status_code == 201
    opp_id = sub.json()["opportunity"]["id"]
    assert sub.json()["opportunity"]["eligibility"]["status"] == "Eligible"

    # Track application
    app_resp = client.post(
        "/api/applications",
        headers=headers,
        json={"opportunity_id": opp_id, "status": "applied", "notes": "Submitted resume"},
    )
    assert app_resp.status_code == 201
    assert app_resp.json()["status"] == "applied"

    # Schedule custom reminder due immediately and verify no duplicate notifications on repeat sweep
    past_trigger = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    rem_resp = client.post(
        "/api/reminders/custom",
        headers=headers,
        json={"opportunity_id": opp_id, "trigger_at": past_trigger, "custom_note": "Check portal"},
    )
    assert rem_resp.status_code == 201

    first_count = process_due_reminders(db_session)
    second_count = process_due_reminders(db_session)
    assert first_count >= 1
    assert second_count == 0
    assert db_session.query(Reminder).filter(Reminder.status == "sent").count() >= 1
    assert db_session.query(Notification).count() >= 1
