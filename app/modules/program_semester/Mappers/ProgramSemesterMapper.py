from app.modules.program_semester.ProgramSemester import ProgramSemester
from app.modules.program_semester.Dtos.ProgramSemesterResponseDto import ProgramSemesterResponseDto


class ProgramSemesterMapper:

    @staticmethod
    def to_response(entity: ProgramSemester) -> ProgramSemesterResponseDto:
        return ProgramSemesterResponseDto(
            id=entity.id,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            semester_id=entity.semester_id,
            semester_name=entity.semester.name if entity.semester else None,
            semester_code=entity.semester.code if entity.semester else None,
            is_active=entity.is_active,
            created_date=entity.created_date,
        )