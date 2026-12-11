from fastapi import File, HTTPException, UploadFile

from syllabus_repository import (
    SyllabusPersistenceError,
    calculate_source_hash,
    save_syllabus
)


@app.post("/syllabi", status_code=201)
async def create_syllabus(
    file: UploadFile = File(...)
):
    pdf_bytes = await file.read()

    if not pdf_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF is empty."
        )

    try:
        # Your existing processing functions
        pages = extract_pdf_from_bytes(pdf_bytes)
        cleaned_pages = clean_pdf_pages(pages)

        final_text = "\n\n".join(
            f"--- Page {page['page_number']} ---\n"
            f"{page['text']}"
            for page in cleaned_pages
        )

        # Returns the validated Syllabus Pydantic model
        syllabus = await generate_termwise_syllabus(
            final_text
        )

        source_hash = calculate_source_hash(pdf_bytes)

        syllabus_id, created = await save_syllabus(
            syllabus=syllabus,
            source_hash=source_hash
        )

        return {
            "syllabus_id": syllabus_id,
            "created": created,
            "message": (
                "Syllabus created successfully."
                if created
                else "This PDF was already processed."
            )
        }

    except SyllabusPersistenceError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        ) from exc

    finally:
        await file.close()