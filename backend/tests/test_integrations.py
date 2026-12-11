from datetime import datetime, timedelta, timezone


def test_telegram_link_code_and_webhook_ingestion(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "tg@college.edu", "full_name": "Neha", "password": "Password123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    client.put(
        "/api/profile",
        headers=headers,
        json={
            "college": "NIT",
            "branch": "CSE",
            "cgpa": 8.0,
            "graduation_year": 2027,
            "active_backlogs": 0,
            "backlog_history": 0,
            "skills": ["Python"],
            "preferred_roles": ["SDE"],
            "preferred_locations": ["Remote"],
            "notify_web": True,
            "notify_telegram": True,
            "notify_email": False,
            "remind_48h": True,
            "remind_6h": True,
            "complete_onboarding": True,
        },
    )

    code_resp = client.post("/api/integrations/telegram/link-code", headers=headers)
    assert code_resp.status_code == 200
    code = code_resp.json()["link_code"]

    # Link via Telegram webhook
    link_webhook = client.post(
        "/api/integrations/telegram/webhook",
        json={
            "message": {
                "message_id": 1,
                "chat": {"id": 998877, "username": "neha_dev"},
                "from": {"username": "neha_dev"},
                "text": f"/start {code}",
            }
        },
    )
    assert link_webhook.status_code == 200
    assert link_webhook.json()["status"] == "linked"

    # Forward a placement message via Telegram webhook
    future_deadline = (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d %H:%M")
    fwd_webhook = client.post(
        "/api/integrations/telegram/webhook",
        json={
            "message": {
                "message_id": 2,
                "chat": {"id": 998877, "username": "neha_dev"},
                "forward_sender_name": "Campus Placement Alerts",
                "text": (
                    "Company: Vertex Labs\nRole: Software Engineer\n"
                    "Type: Full-Time\n"
                    "Eligible: CSE, IT 2027 Batch\nMinimum CGPA: 7.0\nNo backlogs\n"
                    f"Deadline: {future_deadline}\n"
                    "Apply: https://vertex.example.com/apply"
                ),
            }
        },
    )
    assert fwd_webhook.status_code == 200
    assert fwd_webhook.json()["status"] == "ingested"
    assert fwd_webhook.json()["eligibility"] == "Eligible"

    # Also test simulated Gmail ingestion
    gmail_sim = client.post(
        "/api/integrations/gmail/simulate-sync",
        headers=headers,
        json={
            "forwarded_from": "Placement Cell Gmail",
            "text": (
                "Company: NovaGrid Systems\nRole: Backend Engineer\n"
                "Type: Full-Time\nEligible: CSE 2027 Batch\nMinimum CGPA: 7.5\n"
                f"No active backlogs\nDeadline: {future_deadline}\n"
                "Apply: https://novagrid.example.com/apply"
            ),
        },
    )
    assert gmail_sim.status_code == 200
    assert gmail_sim.json()["opportunity"]["eligibility"]["status"] == "Eligible"
