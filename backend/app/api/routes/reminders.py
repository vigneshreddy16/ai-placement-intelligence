from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.notification import Notification, Reminder
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas.notification import CustomReminderCreateRequest, NotificationResponse, ReminderResponse
from app.services.reminder_service import create_custom_reminder, process_due_reminders

router = APIRouter(tags=["Reminders & Notifications"])


@router.get("/reminders", response_model=List[ReminderResponse])
def list_reminders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Reminder)
        .filter(Reminder.user_id == current_user.id)
        .order_by(Reminder.trigger_at.asc())
        .all()
    )
    out: List[ReminderResponse] = []
    for rem in rows:
        opp = db.query(Opportunity).filter(Opportunity.id == rem.opportunity_id).first()
        out.append(
            ReminderResponse(
                id=rem.id,
                opportunity_id=rem.opportunity_id,
                company_name=opp.company_name if opp else None,
                job_role=opp.job_role if opp else None,
                application_deadline=opp.application_deadline if opp else None,
                reminder_type=rem.reminder_type,
                trigger_at=rem.trigger_at,
                status=rem.status,
                custom_note=rem.custom_note,
                sent_at=rem.sent_at,
            )
        )
    return out


@router.post("/reminders/custom", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def add_custom_reminder(
    payload: CustomReminderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == payload.opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    rem = create_custom_reminder(db, current_user, opp, payload.trigger_at, payload.custom_note)
    return ReminderResponse(
        id=rem.id,
        opportunity_id=rem.opportunity_id,
        company_name=opp.company_name,
        job_role=opp.job_role,
        application_deadline=opp.application_deadline,
        reminder_type=rem.reminder_type,
        trigger_at=rem.trigger_at,
        status=rem.status,
        custom_note=rem.custom_note,
        sent_at=rem.sent_at,
    )


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_200_OK)
def delete_reminder(
    reminder_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = db.query(Reminder).filter(Reminder.id == reminder_id, Reminder.user_id == current_user.id).first()
    if not rem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    db.delete(rem)
    db.commit()
    return {"deleted": True, "id": reminder_id}


@router.post("/reminders/dispatch-due", status_code=status.HTTP_200_OK)
def trigger_due_reminders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = process_due_reminders(db)
    return {"dispatched": count}


@router.get("/notifications", response_model=List[NotificationResponse])
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(100)
        .all()
    )
    return [NotificationResponse.model_validate(n) for n in rows]


@router.post("/notifications/{notification_id}/read", status_code=status.HTTP_200_OK)
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"id": notif.id, "is_read": True}


@router.post("/notifications/read-all", status_code=status.HTTP_200_OK)
def mark_all_notifications_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read.is_(False)).update(
        {"is_read": True}
    )
    db.commit()
    return {"all_read": True}
