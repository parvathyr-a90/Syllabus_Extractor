from pydantic import BaseModel, Field


class Subject(BaseModel):
    name: str = Field(
        description="Name of the subject"
    )

    chapters: list[str] = Field(
        description="Chapters for this subject"
    )


class Term(BaseModel):
    name: str = Field(
        description="Name of the term"
    )

    subjects: list[Subject] = Field(
        description="Subjects for this term"
    )


class Syllabus(BaseModel):
    class_name: str | None = Field(
        default=None,
        description="Class or grade"
    )
    academic_year: str | None = Field(
      default=None, description="Academic year if mentioned"
   )

    terms: list[Term] = Field(
        description="Term-wise syllabus"
    )