from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject
from app.modules.program_semester_subject.Dtos.ProgramSemesterSubjectResponseDto import ProgramSemesterSubjectResponseDto


class ProgramSemesterSubjectMapper:

    @staticmethod
    def to_response(entity: ProgramSemesterSubject) -> ProgramSemesterSubjectResponseDto:
        return ProgramSemesterSubjectResponseDto(
            id=entity.id,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            semester_id=entity.semester_id,
            semester_name=entity.semester.name if entity.semester else None,
            subject_id=entity.subject_id,
            subject_name=entity.subject.name if entity.subject else None,
            subject_code=entity.subject.code if entity.subject else None,
            is_active=entity.is_active,
            created_date=entity.created_date,
        )
