from typing import List, Optional
from pydantic import BaseModel, Field


class Chapter(BaseModel):
  chapter_number: int = Field(description="Sequential number of the chapter")
  chapter_name: str = Field(description="Title of the chapter")
  topics: Optional[List[str]] = Field(
      default=None, description="Key sub-topics or concepts covered"
  )


class Subject(BaseModel):
  subject_name: str = Field(
      description="Name of the subject, e.g., Mathematics, Physics"
  )
  chapters: List[Chapter] = Field(
      description="List of chapters belonging to this subject in the specific term"
  )


class Term(BaseModel):
  term_name: (
      str  # e.g., "Term 1", "Semester 1", "Quarter 1", "Mid-Year Assessment"
  )
  subjects: List[Subject]


class SyllabusOutput(BaseModel):
  class_name: str = Field(
      description="The target class/grade level, e.g., 'Grade 10'"
  )
  academic_year: Optional[str] = Field(default=None)
  terms: List[Term] = Field(
      description="Breakdown of terms and their corresponding subjects and chapters"
  )