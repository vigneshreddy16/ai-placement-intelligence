import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from app.models.opportunity import Opportunity
from app.models.profile import StudentProfile

# Canonical branch alias groups for deterministic rule-based matching
BRANCH_ALIASES: Dict[str, Set[str]] = {
    "CSE": {"cse", "cs", "computer science", "computer science and engineering", "comp sci", "cs&e", "software engineering"},
    "IT": {"it", "information technology", "information science", "ise"},
    "AI/ML": {"ai", "ml", "ai/ml", "aiml", "artificial intelligence", "machine learning", "data science", "ds", "ai & ds", "aids"},
    "ECE": {"ece", "electronics", "electronics and communication", "e&c", "etc", "electronic"},
    "EEE": {"eee", "electrical", "electrical and electronics", "ee"},
    "ME": {"me", "mech", "mechanical", "mechanical engineering"},
    "CE": {"ce", "civil", "civil engineering"},
    "CHEM": {"chem", "chemical", "chemical engineering"},
    "ALL": {"all", "all branches", "any", "any branch", "all streams"},
}


def normalize_branch(branch: Optional[str]) -> Optional[str]:
    if not branch:
        return None
    cleaned = re.sub(r"[^a-z0-9\s/&]", " ", branch.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None
    for canonical, aliases in BRANCH_ALIASES.items():
        if cleaned in aliases:
            return canonical
        for alias in aliases:
            if len(alias) > 2 and alias in cleaned:
                return canonical
    return cleaned.upper()


def evaluate_eligibility(
    opportunity: Opportunity,
    profile: Optional[StudentProfile],
    now: Optional[datetime] = None,
) -> Tuple[str, float, str, List[Dict[str, Any]]]:
    """
    Deterministic Python rule-based eligibility engine.

    Possible statuses:
    - Deadline Passed
    - Not Eligible
    - Insufficient Information
    - Needs Verification
    - Eligible
    """
    current_time = now or datetime.now(timezone.utc)
    reasons: List[Dict[str, Any]] = []
    hard_fail = False
    needs_verification = False
    missing_profile_info = False

    # 1. Deadline Check
    deadline = opportunity.application_deadline
    if deadline is not None:
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if deadline < current_time:
            reasons.append(
                {
                    "rule": "Application Deadline",
                    "passed": False,
                    "detail": f"Deadline passed on {deadline.strftime('%d %b %Y %H:%M UTC')}.",
                }
            )
            return (
                "Deadline Passed",
                0.0,
                f"Application deadline passed on {deadline.strftime('%d %b %Y')}.",
                reasons,
            )
        reasons.append(
            {
                "rule": "Application Deadline",
                "passed": True,
                "detail": f"Open until {deadline.strftime('%d %b %Y %H:%M UTC')}.",
            }
        )
    else:
        needs_verification = True
        reasons.append(
            {
                "rule": "Application Deadline",
                "passed": None,
                "detail": "Deadline was not specified in the source notification; verify on official link.",
            }
        )

    if opportunity.has_deadline_conflict:
        needs_verification = True
        reasons.append(
            {
                "rule": "Deadline Consistency",
                "passed": None,
                "detail": "Conflicting deadlines reported across multiple forwarded sources.",
            }
        )

    # Check if student profile exists
    if profile is None:
        reasons.append(
            {
                "rule": "Student Profile",
                "passed": None,
                "detail": "Complete your student profile (branch, CGPA, graduation year, backlogs) to evaluate eligibility.",
            }
        )
        return (
            "Insufficient Information",
            0.0,
            "Complete your academic profile to determine eligibility.",
            reasons,
        )

    # 2. Graduation Year / Batch Check
    req_batches = opportunity.eligible_batches or []
    if req_batches:
        if profile.graduation_year is None:
            missing_profile_info = True
            reasons.append(
                {
                    "rule": "Graduation Batch",
                    "passed": None,
                    "detail": f"Required batch(es): {', '.join(map(str, req_batches))}. Your graduation year is not set.",
                }
            )
        elif profile.graduation_year in req_batches:
            reasons.append(
                {
                    "rule": "Graduation Batch",
                    "passed": True,
                    "detail": f"Your batch ({profile.graduation_year}) matches eligible batch(es): {', '.join(map(str, req_batches))}.",
                }
            )
        else:
            hard_fail = True
            reasons.append(
                {
                    "rule": "Graduation Batch",
                    "passed": False,
                    "detail": f"Your batch ({profile.graduation_year}) does not match required batch(es): {', '.join(map(str, req_batches))}.",
                }
            )
    else:
        needs_verification = True
        reasons.append(
            {
                "rule": "Graduation Batch",
                "passed": None,
                "detail": "Eligible graduation batch not specified in notification.",
            }
        )

    # 3. Branch Check
    req_branches_raw = opportunity.eligible_branches or []
    req_branches_norm = {normalize_branch(b) for b in req_branches_raw if b}
    if req_branches_norm:
        if "ALL" in req_branches_norm:
            reasons.append(
                {
                    "rule": "Academic Branch",
                    "passed": True,
                    "detail": "Open to all academic branches.",
                }
            )
        elif not profile.branch:
            missing_profile_info = True
            reasons.append(
                {
                    "rule": "Academic Branch",
                    "passed": None,
                    "detail": f"Eligible branches: {', '.join(req_branches_raw)}. Your branch is not set in profile.",
                }
            )
        else:
            student_branch = normalize_branch(profile.branch)
            # Treat CSE / IT / AI-ML as closely checked only by exact normalized code unless specified
            if student_branch in req_branches_norm:
                reasons.append(
                    {
                        "rule": "Academic Branch",
                        "passed": True,
                        "detail": f"Your branch ({profile.branch}) is included in eligible branches ({', '.join(req_branches_raw)}).",
                    }
                )
            else:
                hard_fail = True
                reasons.append(
                    {
                        "rule": "Academic Branch",
                        "passed": False,
                        "detail": f"Your branch ({profile.branch}) is not listed in eligible branches ({', '.join(req_branches_raw)}).",
                    }
                )
    else:
        needs_verification = True
        reasons.append(
            {
                "rule": "Academic Branch",
                "passed": None,
                "detail": "Eligible branches not explicitly listed; verify official JD.",
            }
        )

    # 4. CGPA Check
    if opportunity.min_cgpa is not None:
        if profile.cgpa is None:
            missing_profile_info = True
            reasons.append(
                {
                    "rule": "Minimum CGPA",
                    "passed": None,
                    "detail": f"Requires minimum {opportunity.min_cgpa:.2f} CGPA. Add your CGPA in profile.",
                }
            )
        elif profile.cgpa >= opportunity.min_cgpa:
            reasons.append(
                {
                    "rule": "Minimum CGPA",
                    "passed": True,
                    "detail": f"Your CGPA ({profile.cgpa:.2f}) meets the minimum requirement ({opportunity.min_cgpa:.2f}).",
                }
            )
        else:
            hard_fail = True
            reasons.append(
                {
                    "rule": "Minimum CGPA",
                    "passed": False,
                    "detail": f"Your CGPA ({profile.cgpa:.2f}) is below the minimum cutoff ({opportunity.min_cgpa:.2f}).",
                }
            )
    else:
        reasons.append(
            {
                "rule": "Minimum CGPA",
                "passed": True,
                "detail": "No minimum CGPA cutoff stated.",
            }
        )

    # 5. Backlogs Check
    if opportunity.max_active_backlogs is not None:
        if profile.active_backlogs <= opportunity.max_active_backlogs:
            reasons.append(
                {
                    "rule": "Active Backlogs",
                    "passed": True,
                    "detail": f"Your active backlogs ({profile.active_backlogs}) are within limit (max {opportunity.max_active_backlogs}).",
                }
            )
        else:
            hard_fail = True
            reasons.append(
                {
                    "rule": "Active Backlogs",
                    "passed": False,
                    "detail": f"Your active backlogs ({profile.active_backlogs}) exceed allowed limit (max {opportunity.max_active_backlogs}).",
                }
            )
    elif opportunity.backlog_requirement_text:
        needs_verification = True
        reasons.append(
            {
                "rule": "Backlog Policy",
                "passed": None,
                "detail": f"Backlog policy requires manual check: '{opportunity.backlog_requirement_text}'.",
            }
        )

    # 6. Uncertain AI extraction check
    if opportunity.uncertain_fields:
        needs_verification = True
        reasons.append(
            {
                "rule": "Extraction Confidence",
                "passed": None,
                "detail": f"Uncertain extracted fields: {', '.join(opportunity.uncertain_fields)}.",
            }
        )

    # 7. Skill alignment score (informational, does not hard-fail eligibility)
    req_skills = {s.strip().lower() for s in (opportunity.required_skills or []) if s.strip()}
    student_skills = {s.strip().lower() for s in (profile.skills or []) if s.strip()}
    skill_score = 1.0
    if req_skills:
        matched_skills = req_skills & student_skills
        skill_score = len(matched_skills) / len(req_skills)
        reasons.append(
            {
                "rule": "Skills Match",
                "passed": True if matched_skills else None,
                "detail": f"Matched {len(matched_skills)}/{len(req_skills)} listed skills"
                + (f" ({', '.join(sorted(matched_skills))})" if matched_skills else "")
                + ".",
            }
        )

    # Final Status Decision
    if hard_fail:
        failed_rules = [r["rule"] for r in reasons if r["passed"] is False]
        return (
            "Not Eligible",
            round(skill_score * 40.0, 1),
            f"Not eligible based on: {', '.join(failed_rules)}.",
            reasons,
        )

    if missing_profile_info:
        return (
            "Insufficient Information",
            round(50.0 + skill_score * 30.0, 1),
            "Some profile details (CGPA, branch, or batch) are missing to verify full eligibility.",
            reasons,
        )

    if needs_verification:
        return (
            "Needs Verification",
            round(65.0 + skill_score * 25.0, 1),
            "No disqualifying criteria found, but some recruitment details need verification.",
            reasons,
        )

    return (
        "Eligible",
        round(80.0 + skill_score * 20.0, 1),
        "All stated eligibility criteria (branch, batch, CGPA, backlogs, deadline) are satisfied.",
        reasons,
    )
