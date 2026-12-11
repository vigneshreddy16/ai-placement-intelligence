from app.schemas.opportunity import ExtractedOpportunitySchema
from app.services.extraction import extract_demo_fallback


def test_demo_fallback_extraction_never_invents_missing_fields():
    raw = """
    Company: Acme Cloud Systems
    Role: Backend Engineer Intern
    Eligible branches: CSE, IT
    Batch: 2027
    Minimum CGPA: 7.5
    No active backlogs
    Stipend: 50,000/month
    Deadline: 2026-12-28 23:59
    Apply: https://acme.example.com/jobs/backend-intern?utm_source=whatsapp
    """
    extracted = extract_demo_fallback(raw)
    assert extracted.is_demo is True
    assert extracted.extraction_mode == "demo_fallback"
    assert extracted.company_name == "Acme Cloud Systems"
    assert extracted.job_role == "Backend Engineer Intern"
    assert extracted.opportunity_type == "internship"
    assert "CSE" in extracted.eligible_branches
    assert 2027 in extracted.eligible_batches
    assert extracted.min_cgpa == 7.5
    assert extracted.max_active_backlogs == 0
    assert extracted.application_deadline is not None
    assert extracted.application_link.startswith("https://acme.example.com")


def test_demo_fallback_marks_missing_fields_null_and_uncertain():
    raw = "Hiring engineers! Great culture and fast growth."
    extracted = extract_demo_fallback(raw)
    assert extracted.company_name is None
    assert extracted.min_cgpa is None
    assert extracted.application_deadline is None
    assert "company_name" in extracted.uncertain_fields
    assert "application_deadline" in extracted.uncertain_fields


def test_extracted_schema_coerces_null_lists_and_unknown_types():
    parsed = ExtractedOpportunitySchema.model_validate(
        {
            "company_name": "Stripe",
            "job_role": "SWE",
            "opportunity_type": "contract",
            "eligible_branches": None,
            "eligible_batches": None,
            "required_skills": None,
            "uncertain_fields": None,
            "extraction_confidence": 0.9,
        }
    )
    assert parsed.opportunity_type == "unknown"
    assert parsed.eligible_branches == []
    assert parsed.eligible_batches == []
    assert parsed.required_skills == []
    assert parsed.uncertain_fields == []
