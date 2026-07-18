from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from . import models, schemas


def create_clinic(
    db: Session, data: schemas.ClinicCreate
) -> models.Clinic:
    clinic = models.Clinic(**data.model_dump())
    try:
        db.add(clinic)
        db.commit()
        db.refresh(clinic)
        return clinic
    except Exception:
        db.rollback()
        raise


def get_clinic_detail(
    db: Session, clinic_id: int
) -> models.Clinic | None:
    stmt = (
        select(models.Clinic)
        .where(models.Clinic.id == clinic_id)
        .options(
            selectinload(models.Clinic.doctors).selectinload(
                models.Doctor.license
            )
        )
    )
    return db.scalar(stmt)


def update_doctor(
    db: Session, doctor_id: int, data: schemas.DoctorUpdate
) -> models.Doctor | None:
    doctor = db.get(models.Doctor, doctor_id)
    if not doctor:
        return None
    update_data = data.model_dump(exclude_unset=True)
    try:
        for key, value in update_data.items():
            setattr(doctor, key, value)
        db.commit()
        db.refresh(doctor)
        return doctor
    except Exception:
        db.rollback()
        raise


def delete_license(db: Session, license_id: int) -> bool:
    license_obj = db.get(models.License, license_id)
    if not license_obj:
        return False
    try:
        db.delete(license_obj)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
