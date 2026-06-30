# Import all models to ensure they are loaded and their relationships are resolved
from app.models.user import User
from app.models.role import Role
from app.models.module import Module
from app.models.permission import Permission
from app.models.module_permission import ModulePermission
from app.models.role_module_permission import RoleModulePermission
from app.models.user_role import UserRole
from app.models.student import Student
from app.models.face_encoding import FaceEncoding
from app.models.attendance_record import AttendanceRecord
from app.models.program import Program
from app.models.semester import Semester
