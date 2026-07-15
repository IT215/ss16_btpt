"""
=====================================================================
PHÂN TÍCH VÀ THIẾT KẾ LIÊN KẾT N-N TRONG SQLALCHEMY ORM
Bài toán: Student <-> Course qua bảng trung gian Enrollment
=====================================================================

PHẦN 1: PHÂN TÍCH VÀ ĐỀ XUẤT ĐA GIẢI PHÁP CẤU HÌNH
---------------------------------------------------------------------

6.1. Phân tích truy xuất quan hệ
---------------------------------
- ForeignKey đóng vai trò gì?
  ForeignKey là ràng buộc đảm bảo tính toàn vẹn tham chiếu: giá trị
  cột khóa ngoại phải tồn tại trong bảng gốc mà nó trỏ tới. Trong
  quan hệ N-N, một dòng dữ liệu ở 2 bảng chính (Student, Course)
  không thể chứa trực tiếp nhiều giá trị khóa ngoại của nhau, nên
  bắt buộc phải có 1 bảng trung gian (Enrollment) để "cắt" quan hệ
  N-N thành 2 quan hệ 1-N.
  => ForeignKey phải đặt ở bảng Enrollment (bảng trung gian), gồm:
     - student_id -> FK trỏ tới students.id
     - course_id  -> FK trỏ tới courses.id
  Hai bảng Student và Course không chứa FK của nhau.

- back_populates có bắt buộc trùng tên bảng trong DB không?
  KHÔNG. back_populates chỉ là tên thuộc tính (attribute) ở tầng
  Python/ORM, dùng để 2 relationship "biết" đối ứng với nhau và tự
  đồng bộ 2 chiều khi 1 bên thay đổi. Nó hoàn toàn độc lập với tên
  bảng/tên cột thật trong database - có thể đặt bất kỳ tên nào miễn
  là khớp giữa 2 phía relationship (ví dụ Student.enrollments
  back_populates="student" <-> Enrollment.student
  back_populates="enrollments").

6.2. Đề xuất hai giải pháp cấu hình Model
------------------------------------------
Giải pháp 1 - Dùng tham số secondary:
  Khai báo relationship trực tiếp giữa Student và Course, không cần
  khai báo class Enrollment thành Model có relationship riêng (chỉ
  cần khai báo là 1 Table hoặc Model đơn giản làm bảng trung gian).
      students = relationship(
          "Student", secondary="enrollments", back_populates="courses"
      )
  SQLAlchemy sẽ tự sinh câu JOIN qua bảng enrollments khi truy cập
  course.students hoặc student.courses. Phù hợp khi bảng trung gian
  chỉ chứa 2 khóa ngoại, không có thêm dữ liệu nghiệp vụ nào khác.

Giải pháp 2 - Hai quan hệ 1-N song song (không dùng secondary):
  Enrollment được coi là 1 Model độc lập, có 2 relationship 1-N với
  Student và Course:
      Student 1---N Enrollment N---1 Course
  Khi cần lấy danh sách sinh viên của 1 course, phải duyệt qua
  course.enrollments rồi lấy .student của từng enrollment:
      students = [e.student for e in course.enrollments]
  Phù hợp khi bảng Enrollment có thêm cột dữ liệu nghiệp vụ (ví dụ
  ngày đăng ký, điểm số, trạng thái...) cần thao tác trực tiếp.

PHẦN 2: SO SÁNH VÀ LỰA CHỌN CẤU HÌNH
---------------------------------------------------------------------

6.3. Bảng so sánh
------------------
| Tiêu chí                          | GP1 (secondary)        | GP2 (2 quan hệ 1-N)          |
|------------------------------------|-------------------------|-------------------------------|
| Độ ngắn gọn code                  | Ngắn gọn hơn            | Dài hơn, cần thêm bước duyệt |
| Truy xuất course.students          | course.students (trực   | Phải viết vòng lặp:          |
|                                     | tiếp, gọn)               | [e.student for e in          |
|                                     |                          | course.enrollments]          |
| Độ phức tạp khi đọc hiểu (newbie)  | Dễ đọc, nhưng "ẩn" cơ    | Rõ ràng, tường minh từng      |
|                                     | chế JOIN phía sau        | bước, dễ hình dung luồng dữ  |
|                                     |                          | liệu qua bảng trung gian     |

- Giải pháp nào giúp code ngắn gọn hơn khi truy xuất?
  => Giải pháp 1 (secondary) ngắn gọn hơn hẳn vì chỉ cần gọi thẳng
     course.students, không cần viết vòng lặp thủ công.

- Giải pháp nào được khuyến khích dùng trong thực tế/slide?
  => Slide khuyến khích Giải pháp 2 (hai quan hệ 1-N qua Enrollment)
     vì đây là dạng bảng trung gian "tường minh" (association object
     pattern), cho phép mở rộng thêm cột dữ liệu về sau (ngày đăng
     ký, điểm số...) mà không phải đổi cấu trúc quan hệ. secondary
     chỉ nên dùng khi bảng trung gian THỰC SỰ chỉ có 2 FK và không
     bao giờ cần thêm cột nghiệp vụ nào khác.

6.4. Lựa chọn giải pháp
-------------------------
Chọn: Giải pháp 2 - Hai quan hệ 1-N song song qua Enrollment.

Lý do kỹ thuật:
  1. Bảng Enrollment mang ý nghĩa nghiệp vụ rõ ràng (một lượt đăng
     ký học), rất dễ phát sinh thêm cột trong tương lai (ngày đăng
     ký, học phí, trạng thái hoàn thành...). Nếu dùng secondary,
     muốn thêm cột phải đổi hẳn sang association object -> phải sửa
     lại toàn bộ cấu hình model.
  2. Việc có object Enrollment độc lập giúp thao tác CRUD riêng trên
     từng lượt đăng ký (sửa, xóa 1 enrollment cụ thể) dễ dàng hơn,
     trong khi secondary chỉ thao tác được ở mức "thêm/xóa quan hệ",
     không truy cập được thuộc tính riêng của dòng trung gian.
  3. Đánh đổi về việc code dài hơn 1 chút (phải viết list
     comprehension) là chấp nhận được so với lợi ích mở rộng lâu dài.

PHẦN 3: THIẾT KẾ VÀ TRIỂN KHAI SOURCE CODE MODEL
---------------------------------------------------------------------

6.5. Các bước thực hiện
-------------------------
1. Import các thành phần cần thiết từ sqlalchemy và
   sqlalchemy.orm (Column, Integer, String, ForeignKey,
   relationship, declarative_base).
2. Tạo Base = declarative_base() làm lớp cha cho tất cả Model.
3. Khai báo Model Student với các cột id, full_name, email.
4. Khai báo Model Course với các cột id, name.
5. Khai báo Model Enrollment (bảng trung gian) với:
   - id: PrimaryKey riêng của bảng trung gian.
   - student_id: ForeignKey trỏ tới students.id.
   - course_id: ForeignKey trỏ tới courses.id.
6. Cấu hình relationship 2 chiều Student <-> Enrollment bằng
   back_populates.
7. Cấu hình relationship 2 chiều Course <-> Enrollment bằng
   back_populates.
8. Kiểm tra lại: từ 1 course, duyệt course.enrollments rồi lấy
   .student để ra danh sách sinh viên; nếu chưa có ai đăng ký thì
   course.enrollments trả về [] (danh sách rỗng), không lỗi.

6.6. Source code Model (chỉ phần khai báo Model, không viết API/CRUD)
------------------------------------------------------------------------
"""

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)

    # Quan hệ 1-N: 1 student có nhiều enrollment
    enrollments = relationship(
        "Enrollment",
        back_populates="student"
    )


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)

    # Quan hệ 1-N: 1 course có nhiều enrollment
    enrollments = relationship(
        "Enrollment",
        back_populates="course"
    )


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)

    # Quan hệ N-1 ngược lại về Student và Course
    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")


# ----------------------------------------------------------------
# Ví dụ cách lấy danh sách sinh viên của 1 course (Giải pháp 2):
#
#   students_of_course = [e.student for e in course.enrollments]
#
# Nếu course chưa có ai đăng ký -> course.enrollments = []
# -> students_of_course = [] (không lỗi)
# ----------------------------------------------------------------