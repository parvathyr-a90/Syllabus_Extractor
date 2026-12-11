import hashlib
import json
import logging

from psycopg import errors

from database import db_pool
from syllabusResponse import SyllabusOutput

logger = logging.getLogger(__name__)

EXTRACTION_VERSION = "v1"


class SyllabusPersistenceError(Exception):
    """Raised when a syllabus cannot be saved."""


def calculate_source_hash(pdf_bytes: bytes) -> str:
    """Return a stable SHA-256 hash for the uploaded PDF."""

    if not pdf_bytes:
        raise ValueError("PDF bytes cannot be empty.")

    return hashlib.sha256(pdf_bytes).hexdigest()


async def save_syllabus(
    syllabus: SyllabusOutput,
    source_hash: str
) -> tuple[int, bool]:
    """
    Save a validated syllabus in one transaction.

    Returns:
        Tuple containing:
        - syllabus_id
        - created: True if inserted, False if already present
    """

    raw_response = json.dumps(
        syllabus.model_dump(mode="json"),
        ensure_ascii=False
    )

    try:
        async with db_pool.connection() as conn:

            async with conn.transaction():

                # Insert the parent record only if this PDF/version
                # has not already been processed.
                async with conn.cursor() as cursor:
                    await cursor.execute(
                        """
                        INSERT INTO syllabus (
                            class_name,
                            academic_year,
                            source_hash,
                            extraction_version,
                            raw_llm_response
                        )
                        VALUES (
                            %s,
                            %s,
                            %s,
                            %s,
                            %s::jsonb
                        )
                        ON CONFLICT (
                            source_hash,
                            extraction_version
                        )
                        DO NOTHING
                        RETURNING syllabus_id
                        """,
                        (
                            syllabus.class_name.strip(),
                            (
                                syllabus.academic_year.strip()
                                if syllabus.academic_year
                               else None
                            ),
                            source_hash,
                            EXTRACTION_VERSION,
                            raw_response
                        )
                    )

                    inserted_row = await cursor.fetchone()

                    # The same PDF and extraction version
                    # already exist.
                    if inserted_row is None:
                        await cursor.execute(
                            """
                            SELECT syllabus_id
                            FROM syllabus
                            WHERE source_hash = %s
                              AND extraction_version = %s
                            """,
                            (
                                source_hash,
                                EXTRACTION_VERSION
                            )
                        )

                        existing_row = await cursor.fetchone()

                        if existing_row is None:
                            raise SyllabusPersistenceError(
                                "Existing syllabus could not be located."
                            )

                        return existing_row[0], False

                    syllabus_id = inserted_row[0]

                    # Insert the normalized hierarchy.
                    for term_order, term in enumerate(
                        syllabus.terms,
                        start=1
                    ):
                        await cursor.execute(
                            """
                            INSERT INTO terms (
                                syllabus_id,
                                term_name,
                                term_order
                            )
                            VALUES (%s, %s, %s)
                            RETURNING term_id
                            """,
                            (
                                syllabus_id,
                                term.term_name.strip(),
                                term_order
                            )
                        )

                        term_row = await cursor.fetchone()

                        if term_row is None:
                            raise SyllabusPersistenceError(
                                "Term ID was not returned."
                            )

                        term_id = term_row[0]

                        for subject_order, subject in enumerate(
                            term.subjects,
                            start=1
                        ):
                            await cursor.execute(
                                """
                                INSERT INTO subjects (
                                    term_id,
                                    subject_name,
                                    subject_order
                                )
                                VALUES (%s, %s, %s)
                                RETURNING subject_id
                                """,
                                (
                                    term_id,
                                    subject.subject_name.strip(),
                                    subject_order
                                )
                            )

                            subject_row = await cursor.fetchone()

                            if subject_row is None:
                                raise SyllabusPersistenceError(
                                    "Subject ID was not returned."
                                )

                            subject_id = subject_row[0]

                            for chapter in subject.chapters:
                                await cursor.execute(
                                    """
                                    INSERT INTO chapters (
                                        subject_id,
                                        chapter_number,
                                        chapter_name
                                    )
                                    VALUES (%s, %s, %s)
                                    RETURNING chapter_id
                                    """,
                                    (
                                        subject_id,
                                        chapter.chapter_number,
                                        chapter.chapter_name.strip()
                                    )
                                )

                                chapter_row = await cursor.fetchone()

                                if chapter_row is None:
                                    raise SyllabusPersistenceError(
                                        "Chapter ID was not returned."
                                    )

                                chapter_id = chapter_row[0]

                                topic_rows = [
                                    (
                                        chapter_id,
                                        topic.strip(),
                                        topic_order
                                    )
                                    for topic_order, topic in enumerate(
                                        chapter.topics or [],
                                        start=1
                                    )
                                    if topic and topic.strip()
                                ]

                                if topic_rows:
                                    await cursor.executemany(
                                        """
                                        INSERT INTO chapter_topics (
                                            chapter_id,
                                            topic_name,
                                            topic_order
                                        )
                                        VALUES (%s, %s, %s)
                                        """,
                                        topic_rows
                                    )

                return syllabus_id, True

    except errors.UniqueViolation as exc:
        logger.warning(
            "Duplicate syllabus hierarchy detected: %s",
            exc
        )
        raise SyllabusPersistenceError(
            "The syllabus contains duplicate terms, "
            "subjects, chapters, or topic positions."
        ) from exc

    except SyllabusPersistenceError:
        raise

    except Exception as exc:
        logger.exception("Failed to save syllabus")

        raise SyllabusPersistenceError(
            "The syllabus could not be saved."
        ) from exc
