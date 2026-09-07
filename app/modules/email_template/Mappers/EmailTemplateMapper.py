from app.modules.email_template.EmailTemplate import EmailTemplate
from app.modules.email_template.Dtos.EmailTemplateRequestDto import EmailTemplateCreateRequestDto, EmailTemplateUpdateRequestDto
from app.modules.email_template.Dtos.EmailTemplateResponseDto import EmailTemplateResponseDto


class EmailTemplateMapper:

    @staticmethod
    def to_entity(dto: EmailTemplateCreateRequestDto) -> EmailTemplate:
        return EmailTemplate(
            name=dto.name.strip(),
            template_type=dto.template_type.strip(),
            subject=dto.subject.strip(),
            body=dto.body,
            is_active=dto.is_active,
        )

    @staticmethod
    def apply(entity: EmailTemplate, dto: EmailTemplateUpdateRequestDto) -> EmailTemplate:
        if dto.name is not None:
            entity.name = dto.name.strip()
        if dto.template_type is not None:
            entity.template_type = dto.template_type.strip()
        if dto.subject is not None:
            entity.subject = dto.subject.strip()
        if dto.body is not None:
            entity.body = dto.body
        if dto.is_active is not None:
            entity.is_active = dto.is_active
        return entity

    @staticmethod
    def to_response(entity: EmailTemplate) -> EmailTemplateResponseDto:
        return EmailTemplateResponseDto(
            id=entity.id,
            name=entity.name or "",
            template_type=entity.template_type or "",
            subject=entity.subject or "",
            body=entity.body or "",
            is_active=entity.is_active,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )