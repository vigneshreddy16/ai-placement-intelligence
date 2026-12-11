from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.opportunity import Opportunity, OpportunitySource
from app.models.profile import StudentProfile
from app.models.user import User
from app.services.deduplication import canonicalize_url
from app.services.ingestion import evaluate_opportunity_for_all_students


def seed_demo_data_if_empty(db: Session) -> None:
    """
    Seed clearly labeled demo accounts and sample placement opportunities
    only when the database has zero opportunities.
    """
    if db.query(Opportunity).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # Create demo admin if missing
    admin = db.query(User).filter(User.email == "admin@placementdemo.com").first()
    if not admin:
        admin = User(
            email="admin@placementdemo.com",
            full_name="Placement Cell Admin (Demo)",
            password_hash=hash_password("AdminDemo@123"),
            role="admin",
            onboarding_completed=True,
        )
        db.add(admin)
        db.flush()

    # Create demo student if missing
    student = db.query(User).filter(User.email == "student@placementdemo.com").first()
    if not student:
        student = User(
            email="student@placementdemo.com",
            full_name="Aarav Sharma (Demo Student)",
            password_hash=hash_password("StudentDemo@123"),
            role="student",
            onboarding_completed=True,
        )
        db.add(student)
        db.flush()
        db.add(
            StudentProfile(
                user_id=student.id,
                college="National Institute of Technology",
                branch="CSE",
                cgpa=8.45,
                graduation_year=2027,
                active_backlogs=0,
                backlog_history=0,
                skills=["Python", "TypeScript", "React", "SQL", "FastAPI", "Docker"],
                preferred_roles=["Software Engineer", "Backend Engineer", "Full Stack Intern"],
                preferred_locations=["Bengaluru", "Hyderabad", "Remote"],
            )
        )

    demo_opportunities = [
        {
            "company_name": "Stripe India",
            "job_role": "Software Engineer — New Grad",
            "opportunity_type": "full_time",
            "job_description": "Build resilient payments APIs and distributed ledger services in Bengaluru. Strong DSA and system design fundamentals required.",
            "eligible_branches": ["CSE", "IT", "AI/ML", "ECE"],
            "eligible_batches": [2027],
            "min_cgpa": 7.5,
            "max_active_backlogs": 0,
            "backlog_requirement_text": "No active backlogs",
            "required_skills": ["Python", "TypeScript", "SQL", "Docker"],
            "location": "Bengaluru",
            "salary_or_stipend": "28 LPA CTC",
            "application_deadline": now + timedelta(hours=36),
            "application_link": "https://stripe.com/jobs/university",
            "extraction_confidence": 0.96,
            "uncertain_fields": [],
            "has_deadline_conflict": False,
            "conflicting_deadlines": [],
            "needs_admin_review": False,
            "is_verified": True,
            "source_type": "gmail",
            "source_label": "Demo Placement Cell Email",
        },
        {
            "company_name": "Atlassian",
            "job_role": "Backend Engineering Intern",
            "opportunity_type": "internship_ppo",
            "job_description": "6-month internship with PPO opportunity working on Jira & Confluence cloud microservices.",
            "eligible_branches": ["CSE", "IT"],
            "eligible_batches": [2027],
            "min_cgpa": 8.0,
            "max_active_backlogs": 0,
            "backlog_requirement_text": "0 active backlogs",
            "required_skills": ["Java", "Python", "SQL", "AWS"],
            "location": "Bengaluru / Remote",
            "salary_or_stipend": "₹1,10,000 / month + PPO",
            "application_deadline": now + timedelta(days=4),
            "application_link": "https://www.atlassian.com/company/careers/students",
            "extraction_confidence": 0.94,
            "uncertain_fields": [],
            "has_deadline_conflict": False,
            "conflicting_deadlines": [],
            "needs_admin_review": False,
            "is_verified": True,
            "source_type": "telegram",
            "source_label": "Demo Telegram Forward (Off-Campus Alerts)",
        },
        {
            "company_name": "Razorpay",
            "job_role": "Frontend Engineer Intern",
            "opportunity_type": "internship",
            "job_description": "Work with the Checkout & Merchant Dashboard team using React and TypeScript.",
            "eligible_branches": ["ALL"],
            "eligible_batches": [2027],
            "min_cgpa": 7.0,
            "max_active_backlogs": 0,
            "backlog_requirement_text": "No active backlogs",
            "required_skills": ["React", "TypeScript", "JavaScript"],
            "location": "Bengaluru",
            "salary_or_stipend": "₹65,000 / month",
            "application_deadline": now + timedelta(hours=18),
            "application_link": "https://razorpay.com/jobs/",
            "extraction_confidence": 0.78,
            "uncertain_fields": ["application_deadline"],
            "has_deadline_conflict": True,
            "conflicting_deadlines": [
                {"deadline": (now + timedelta(hours=18)).isoformat(), "source": "WhatsApp CSE Group"},
                {"deadline": (now + timedelta(days=2)).isoformat(), "source": "LinkedIn Recruiter Post"},
            ],
            "needs_admin_review": True,
            "is_verified": False,
            "source_type": "linkedin",
            "source_label": "Demo LinkedIn Post",
        },
        {
            "company_name": "Texas Instruments",
            "job_role": "Embedded Firmware Engineer",
            "opportunity_type": "full_time",
            "job_description": "Low-level C/RTOS firmware development for automotive radar chipsets.",
            "eligible_branches": ["ECE", "EEE"],
            "eligible_batches": [2027],
            "min_cgpa": 7.5,
            "max_active_backlogs": 0,
            "backlog_requirement_text": "No active backlogs",
            "required_skills": ["C", "Embedded Systems", "RTOS"],
            "location": "Bengaluru",
            "salary_or_stipend": "21 LPA CTC",
            "application_deadline": now + timedelta(days=6),
            "application_link": "https://careers.ti.com/",
            "extraction_confidence": 0.92,
            "uncertain_fields": [],
            "has_deadline_conflict": False,
            "conflicting_deadlines": [],
            "needs_admin_review": False,
            "is_verified": True,
            "source_type": "web_text",
            "source_label": "Demo Campus Notice",
        },
        {
            "company_name": "Vercel",
            "job_role": "Developer Experience Intern",
            "opportunity_type": "internship",
            "job_description": "Help developers ship faster on Next.js and edge infrastructure.",
            "eligible_branches": [],
            "eligible_batches": [2027],
            "min_cgpa": None,
            "max_active_backlogs": None,
            "backlog_requirement_text": None,
            "required_skills": ["TypeScript", "React", "Node.js"],
            "location": "Remote",
            "salary_or_stipend": "$45 / hr",
            "application_deadline": now + timedelta(days=9),
            "application_link": "https://vercel.com/careers",
            "extraction_confidence": 0.72,
            "uncertain_fields": ["eligible_branches"],
            "has_deadline_conflict": False,
            "conflicting_deadlines": [],
            "needs_admin_review": True,
            "is_verified": False,
            "source_type": "web_url",
            "source_label": "Demo Public Career Page",
        },
    ]

    for item in demo_opportunities:
        opp = Opportunity(
            company_name=item["company_name"],
            job_role=item["job_role"],
            opportunity_type=item["opportunity_type"],
            job_description=item["job_description"],
            eligible_branches=item["eligible_branches"],
            eligible_batches=item["eligible_batches"],
            min_cgpa=item["min_cgpa"],
            max_active_backlogs=item["max_active_backlogs"],
            backlog_requirement_text=item["backlog_requirement_text"],
            required_skills=item["required_skills"],
            location=item["location"],
            salary_or_stipend=item["salary_or_stipend"],
            application_deadline=item["application_deadline"],
            application_link=item["application_link"],
            canonical_url=canonicalize_url(item["application_link"]),
            extraction_confidence=item["extraction_confidence"],
            extraction_mode="demo_seed",
            is_demo=True,
            uncertain_fields=item["uncertain_fields"],
            extraction_notes="Clearly labeled demo opportunity seeded for evaluation.",
            has_deadline_conflict=item["has_deadline_conflict"],
            conflicting_deadlines=item["conflicting_deadlines"],
            needs_admin_review=item["needs_admin_review"],
            is_verified=item["is_verified"],
            created_by_user_id=admin.id,
        )
        db.add(opp)
        db.flush()

        db.add(
            OpportunitySource(
                opportunity_id=opp.id,
                submitted_by_user_id=admin.id,
                source_type=item["source_type"],
                source_label=item["source_label"],
                raw_content=f"[DEMO RECORD] {item['company_name']} - {item['job_role']}\n{item['job_description']}",
                raw_hash=f"demo-{opp.id}",
                extracted_payload={"demo": True},
                detected_deadline=item["application_deadline"],
                is_private=False,
            )
        )
        evaluate_opportunity_for_all_students(db, opp)

    db.commit()
