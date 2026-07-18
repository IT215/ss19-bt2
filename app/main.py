from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from . import schemas, service
from .database import engine, Base, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Hệ thống Quản lý Y tế")


@app.post(
    "/clinics",
    response_model=schemas.ClinicDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_clinic(
    data: schemas.ClinicCreate, db: Session = Depends(get_db)
):
    try:
        clinic = service.create_clinic(db, data)
        return clinic
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Lỗi hệ thống khi tạo mới Phòng khám",
        )


@app.get(
    "/clinics/{clinic_id}",
    response_model=schemas.ClinicDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_clinic(clinic_id: int, db: Session = Depends(get_db)):
    clinic = service.get_clinic_detail(db, clinic_id)
    if not clinic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy Phòng khám",
        )
    return clinic


@app.patch(
    "/doctors/{doctor_id}",
    response_model=schemas.DoctorResponse,
    status_code=status.HTTP_200_OK,
)
def update_doctor(
    doctor_id: int,
    data: schemas.DoctorUpdate,
    db: Session = Depends(get_db),
):
    doctor = service.update_doctor(db, doctor_id, data)
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy Bác sĩ",
        )
    return doctor


@app.delete(
    "/licenses/{license_id}",
    status_code=status.HTTP_200_OK,
)
def delete_license(license_id: int, db: Session = Depends(get_db)):
    deleted = service.delete_license(db, license_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy Chứng chỉ hành nghề",
        )
    return {"detail": "Xóa Chứng chỉ hành nghề thành công"}
