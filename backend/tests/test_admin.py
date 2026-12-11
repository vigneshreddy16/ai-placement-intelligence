def test_admin_review_and_merge_duplicates(client, admin_headers):
    # Create two opportunities via admin
    s1 = client.post(
        "/api/opportunities/submit",
        headers=admin_headers,
        json={
            "source_type": "web_text",
            "raw_text": "Company: OrbitTech\nRole: Cloud Intern\nDeadline: 2026-12-20 18:00\nApply: https://orbit.example.com/1",
        },
    )
    s2 = client.post(
        "/api/opportunities/submit",
        headers=admin_headers,
        json={
            "source_type": "linkedin",
            "raw_text": "Company: NovaFin\nRole: Data Intern\nDeadline: 2026-12-22 18:00\nApply: https://novafin.example.com/2",
        },
    )
    id1 = s1.json()["opportunity"]["id"]
    id2 = s2.json()["opportunity"]["id"]

    patch = client.patch(
        f"/api/admin/opportunities/{id1}",
        headers=admin_headers,
        json={"min_cgpa": 7.5, "is_verified": True, "resolve_deadline_conflict": True},
    )
    assert patch.status_code == 200
    assert patch.json()["is_verified"] is True
    assert patch.json()["min_cgpa"] == 7.5

    merge = client.post(
        "/api/admin/opportunities/merge",
        headers=admin_headers,
        json={"primary_opportunity_id": id1, "duplicate_opportunity_id": id2},
    )
    assert merge.status_code == 200
    assert merge.json()["source_count"] >= 2
