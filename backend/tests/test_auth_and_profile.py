def test_register_login_and_profile_update(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "student1@college.edu",
            "full_name": "Riya Verma",
            "password": "StrongPassword123",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "student1@college.edu"
    assert data["user"]["onboarding_completed"] is False
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    prof_upd = client.put(
        "/api/profile",
        headers=headers,
        json={
            "college": "IIIT Hyderabad",
            "branch": "CSE",
            "cgpa": 8.6,
            "graduation_year": 2027,
            "active_backlogs": 0,
            "backlog_history": 0,
            "skills": ["Python", "FastAPI", "React"],
            "preferred_roles": ["SDE"],
            "preferred_locations": ["Hyderabad"],
            "notify_web": True,
            "notify_telegram": True,
            "notify_email": False,
            "remind_48h": True,
            "remind_6h": True,
            "complete_onboarding": True,
        },
    )
    assert prof_upd.status_code == 200
    assert prof_upd.json()["cgpa"] == 8.6

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["onboarding_completed"] is True
