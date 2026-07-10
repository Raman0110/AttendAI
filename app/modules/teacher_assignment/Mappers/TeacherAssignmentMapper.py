from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment
from app.modules.teacher_assignment.Dtos.TeacherAssignmentRequestDto import TeacherAssignmentCreateRequestDto
from app.modules.teacher_assignment.Dtos.TeacherAssignmentResponseDto import TeacherAssignmentResponseDto


class TeacherAssignmentMapper:

    @staticmethod
    def to_entity(dto: TeacherAssignmentCreateRequestDto) -> TeacherAssignment:
        return TeacherAssignment(
            teacher_id=dto.teacher_id,
            program_id=dto.program_id,
            semester_id=dto.semester_id,
            subject_id=dto.subject_id,
        )

    @staticmethod
    def to_response(entity: TeacherAssignment) -> TeacherAssignmentResponseDto:
        return TeacherAssignmentResponseDto(
            id=entity.id,
            teacher_id=entity.teacher_id,
            teacher_name=entity.teacher.full_name if entity.teacher else None,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            semester_id=entity.semester_id,
            semester_name=entity.semester.name if entity.semester else None,
            subject_id=entity.subject_id,
            subject_name=entity.subject.name if entity.subject else None,
            is_active=entity.is_active,
            created_date=entity.created_date,
        )
