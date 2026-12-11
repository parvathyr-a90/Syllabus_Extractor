from fastapi import FastAPI, File, UploadFile, HTTPException
import pymupdf
import os
from dotenv import load_dotenv
from pathlib import Path
from openai import OpenAI

if __package__:
    from .clean_file_pdf import clean_pdf_pages
    from .pdf_extractor import extract_pdf_from_bytes
    from .syllabusResponse import SyllabusOutput
else:
    from clean_file_pdf import clean_pdf_pages
    from pdf_extractor import extract_pdf_from_bytes
    from syllabusResponse import SyllabusOutput

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)

# Get the key
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

app = FastAPI()


ALLOWED_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
}

def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
  try:
    # Open PDF directly from memory bytes using PyMuPDF
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    full_text = []
    for page_num, page in enumerate(doc):
      full_text.append(f"--- Page {page_num + 1} ---\n{page.get_text()}")
    return "\n".join(full_text)
  except Exception as e:
    raise HTTPException(
        status_code=400, detail=f"Failed to read PDF file: {str(e)}"
    )

@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.post("/api/v1/syllabus/extract")
async def extract_syllabus(
    file: UploadFile = File(...)
):

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Only PDF, JPEG and PNG files are supported."
        )
    print(f"OPENAI_API_KEY loaded: {bool(os.getenv('OPENAI_API_KEY'))}")
    content = await file.read()
    print(f"Received file: {file.filename}, size: {len(content)} bytes, type: {file.content_type}") 
    syllabus_text = extract_pdf_from_bytes(content)
    cleaned_pages = clean_pdf_pages(syllabus_text)
 # Combine only non-empty pages
    final_text = "\n\n".join(
        f"--- Page {page['page_number']} ---\n{page['text']}"
        for page in cleaned_pages
    )
    # if not cleaned_text.strip():
    #     raise HTTPException(
    #         status_code=400,
    #         detail=(
    #             "The uploaded PDF appears to be empty or scanned (image-only)."
    #             " Please provide a text-based PDF."
    #         ),
    #     )

    dynamic_input = f"""
Syllabus Content:

{final_text}
"""
    SYSTEM_PROMPT = """
You are an expert curriculum and academic syllabus parser.

Your task is to:
1. Extract the class name.
2. Structure the syllabus by term.
3. Extract only these subjects:
   - English
   - EVS
   - GK
   - Mathematics
4. For each subject, extract the topics and chapters exactly as provided.
5. Remove month names appearing under topics or chapters.
6. Do not read and include Malayalam and Hindi sections in the output, even if they help identify or understand the syllabus structure.
7. Do not assume, infer, or hallucinate chapters or details that are not
   present in the syllabus.
"""
    try:
        response = client.responses.parse(
            model="gpt-5.3-codex",
            instructions=SYSTEM_PROMPT,
            input=dynamic_input,
            text_format=SyllabusOutput,
        )
        if response.output_parsed is None:
            raise HTTPException(
                status_code=502,
                detail="AI returned no structured syllabus data.",
            )
        print(f"Response usage: {response.usage}")
        # print(f"Parsed syllabus data: {response.output_parsed}")
        return response.output_parsed
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"AI parsing failed: {str(e)}"
        ) from e
    finally:
        await file.close()