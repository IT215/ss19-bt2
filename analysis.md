# Phân tích Hệ thống Quản lý Y tế

## 1. Bài toán và Giải pháp Chuẩn hóa

### Vấn đề ban đầu

Bệnh viện tư nhân sử dụng "bảng phẳng" lưu toàn bộ thông tin (phòng khám, bác sĩ, chứng chỉ hành nghề, ca trực) trong một file duy nhất, gây ra 3 vấn đề chính:

- **Dư thừa dữ liệu (Data Redundancy):** Thông tin Chuyên khoa/Phòng khám bị lặp hàng nghìn lần tương ứng với mỗi bác sĩ trực thuộc.
- **Lỗi cập nhật (Update Anomaly):** Đổi trưởng khoa hoặc số hotline yêu cầu cập nhật toàn bộ hồ sơ bác sĩ thuộc khoa đó, dễ gây sót và bất nhất.
- **Lỗi xóa (Delete Anomaly):** Cho bác sĩ nghỉ việc và xóa bản ghi có thể kéo theo mất thông tin Chứng chỉ hành nghề y khoa cấp quốc gia.

### Giải pháp Chuẩn hóa

Áp dụng **3NF (Third Normal Form)** để tách thành 3 thực thể độc lập:

```
Bảng phẳng ban đầu:
[Clinic_Name, Specialty, Doctor_Code, Salary, License_Number, Issue_By]
                    ↓ Chuẩn hóa ↓
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Clinic    │     │     Doctor       │     │    License      │
├─────────────┤     ├──────────────────┤     ├─────────────────┤
│ id (PK)     │←───│ clinic_id (FK)   │     │ doctor_id (FK)  │
│ clinic_name │     │ id (PK)          │───→│ id (PK)          │
│ specialty   │     │ doctor_code (U)  │     │ license_no (U)  │
└─────────────┘     │ salary           │     │ issue_by        │
      1          └──────────────────┘     └─────────────────┘
                       1                          1
```

## 2. Phân tích Quan hệ giữa các thực thể

| Quan hệ | Chi tiết | Cấu hình ORM |
|---------|----------|--------------|
| **Clinic ↔ Doctor (1-N)** | Một Clinic có nhiều Doctor; mỗi Doctor thuộc về đúng một Clinic | `ForeignKey` tại Doctor, `back_populates` hai chiều |
| **Doctor ↔ License (1-1)** | Một Doctor có đúng một License; mỗi License thuộc về đúng một Doctor | `ForeignKey(unique=True)` tại License, `uselist=False` tại Doctor |

### Chi tiết cấu hình 1-1

Tại `models.py` - class `Doctor`:
```python
license = relationship("License", back_populates="doctor", uselist=False)
```

- `uselist=False`: Ép SQLAlchemy trả về **đối tượng đơn** thay vì danh sách.
- Tại class `License`, `doctor_id` vừa là FK vừa có `unique=True`, đảm bảo mỗi Doctor chỉ có tối đa một License.

## 3. Cấu trúc dự án

```
Baitap2/
├── analysis.md
└── app/
    ├── __init__.py
    ├── database.py    # Engine, SessionLocal, get_db dependency
    ├── models.py      # Clinic, Doctor, License (SQLAlchemy ORM)
    ├── schemas.py     # Pydantic schemas (validate request/response)
    ├── service.py     # Business logic (CRUD operations)
    └── main.py        # FastAPI app & 4 endpoints
```

### Mô hình phân lớp (Layered Architecture)

```
┌──────────────────────────────────────┐
│            main.py (Router)          │  ← HTTP Request/Response
├──────────────────────────────────────┤
│          schemas.py (Pydantic)       │  ← Validate & serialize data
├──────────────────────────────────────┤
│          service.py (Business Logic) │  ← CRUD + Transaction control
├──────────────────────────────────────┤
│          models.py (ORM Entities)    │  ← Database table mapping
├──────────────────────────────────────┤
│        database.py (Connection)      │  ← Engine, Session
└──────────────────────────────────────┘
```

## 4. Phân tích chi tiết các Endpoints API

### 4.1. POST /clinics — Tạo mới Phòng khám

| Thành phần | Chi tiết |
|------------|----------|
| **Method** | POST |
| **Status** | 201 Created |
| **Input** | `ClinicCreate { clinic_name, specialty }` |
| **Response** | `ClinicDetailResponse` (có danh sách doctors rỗng) |
| **Nghiệp vụ** | Giải nén dữ liệu bằng `**data.model_dump()`, lưu vào DB, commit & refresh |
| **Transaction** | Bọc trong try-except, rollback nếu lỗi |

### 4.2. GET /clinics/{clinic_id} — Lấy chi tiết Phòng khám

| Thành phần | Chi tiết |
|------------|----------|
| **Method** | GET |
| **Status** | 200 OK / 404 Not Found |
| **Response** | `ClinicDetailResponse` (kèm danh sách Doctor và License lồng ghép) |
| **Nghiệp vụ** | Sử dụng `selectinload` để eager load toàn bộ quan hệ cha-con-cháu (Clinic → Doctor → License), tránh N+1 query |
| **Tối ưu** | Chỉ 1 câu SQL duy nhất lấy toàn bộ dữ liệu liên kết nhờ eager loading |

### 4.3. PATCH /doctors/{doctor_id} — Cập nhật động Bác sĩ

| Thành phần | Chi tiết |
|------------|----------|
| **Method** | PATCH |
| **Status** | 200 OK / 404 Not Found |
| **Input** | `DoctorUpdate { doctor_code?, salary?, clinic_id? }` |
| **Response** | `DoctorResponse` |
| **Nghiệp vụ** | `model_dump(exclude_unset=True)` chỉ lấy trường thực sự được gửi → `setattr` ghi đè từng trường |
| **Transaction** | commit + refresh để đồng bộ dữ liệu mới nhất |

### 4.4. DELETE /licenses/{license_id} — Xóa vĩnh viễn Chứng chỉ hành nghề

| Thành phần | Chi tiết |
|------------|----------|
| **Method** | DELETE |
| **Status** | 200 OK / 404 Not Found |
| **Response** | `{ "detail": "Xóa Chứng chỉ hành nghề thành công" }` |
| **Nghiệp vụ** | Hard Delete — xóa vật lý bản ghi khỏi database |
| **Transaction** | Bọc trong try-except, rollback nếu lỗi |

## 5. Quy tắc an toàn dữ liệu

- **Transaction Control:** Mọi thao tác ghi (INSERT, UPDATE, DELETE) đều được bọc trong `try-except` + `db.rollback()`.
- **Ràng buộc Unique:** `doctor_code`, `license_number`, `doctor_id` đều có unique constraint tránh trùng lặp.
- **Ràng buộc NOT NULL:** Tất cả các trường bắt buộc đều có `nullable=False`.
- **Quan hệ 1-1:** `doctor_id` trong License có `unique=True` để đảm bảo tính độc bản của chứng chỉ.
- **Đồng bộ ORM hai chiều:** `back_populates` đảm bảo khi thay đổi một phía, phía còn lại tự động cập nhật.

## 6. Sơ đồ quan hệ tổng thể

```
┌──────────────────┐
│     Clinic       │
│──────────────────│
│ id        (PK)   │
│ clinic_name      │
│ specialty        │
└────────┬─────────┘
         │ 1
         │
         │ N
┌────────▼─────────┐       ┌──────────────────┐
│     Doctor       │       │     License      │
│──────────────────│  1  1 │──────────────────│
│ id        (PK)   ├───────│ id        (PK)   │
│ doctor_code (U)  │       │ license_no (U)   │
│ salary           │       │ issue_by         │
│ clinic_id (FK)   │       │ doctor_id (FK,U) │
└──────────────────┘       └──────────────────┘
```

## 7. Hướng dẫn chạy

```bash
# Cài đặt dependencies
pip install fastapi uvicorn sqlalchemy pymysql pydantic

# Đảm bảo MySQL đã chạy và database "medical_system" đã tạo
# Hoặc export DATABASE_URL trước khi chạy:
# $env:DATABASE_URL = "mysql+pymysql://user:pass@localhost:3306/medical_system"

# Chạy ứng dụng
cd Baitap2
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```
