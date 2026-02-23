from fastapi import FastAPI, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from typing import TypedDict
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain.agents.middleware import dynamic_prompt, ModelRequest
from langchain_community.document_loaders import (
    UnstructuredPowerPointLoader,
    PyPDFLoader,
)
from pathlib import Path
from dotenv import load_dotenv
import os
import shutil
import uuid
from fpdf import FPDF

load_dotenv()
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")

app = FastAPI(title="Document Language Converter API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("files")
UPLOAD_DIR.mkdir(exist_ok=True)


class FromLangToLang(TypedDict):
    from_lang: str
    to_lang: str


@dynamic_prompt
def language_converter_prompt(request: ModelRequest) -> str:
    """Generate system prompt based on user role."""
    from_lang = request.runtime.context.get("from_lang", "English")
    to_lang = request.runtime.context.get("to_lang", "Urdu")
    base_prompt = f"""You are a helpful assistant that converts text from {from_lang} to {to_lang}."""
    return base_prompt


agent = create_agent(
    model=ChatOpenAI(model="gpt-4.1", api_key=os.getenv("OPENAI_API_KEY")),
    middleware=[language_converter_prompt],
    context_schema=FromLangToLang,
)


def cleanup_files(*file_paths: Path):
    for path in file_paths:
        try:
            if path.exists():
                path.unlink()
        except Exception as e:
            print(f"Error cleaning up file {path}: {e}")


@app.post("/api/convert")
async def convert_document(
    background_tasks: BackgroundTasks,
    file: UploadFile,
    from_lang: str = Form("English"),
    to_lang: str = Form("Urdu"),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No selected file")

    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in [".pdf", ".pptx"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    # Save uploaded file temporarily
    unique_id = uuid.uuid4().hex
    temp_input_path = UPLOAD_DIR / f"input_{unique_id}{file_extension}"

    try:
        with temp_input_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    try:
        if temp_input_path.suffix == ".pptx":
            loader = UnstructuredPowerPointLoader(str(temp_input_path))
        elif temp_input_path.suffix == ".pdf":
            loader = PyPDFLoader(str(temp_input_path))

        data = loader.load()
        text_content = "\n\n".join([doc.page_content for doc in data])

        result = agent.invoke(
            {"messages": [{"role": "user", "content": text_content}]},
            context={"from_lang": from_lang, "to_lang": to_lang},
        )

        if isinstance(result, dict) and "messages" in result:
            translated_text = result["messages"][-1].content
        else:
            translated_text = str(result)

        # Generate PDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # Handle RTL if it's Urdu/Arabic
        is_rtl = to_lang.lower() in ["urdu", "arabic", "farsi", "persian"]

        font_path = Path(__file__).parent / "fonts" / "NotoNastaliqUrdu-Regular.ttf"

        if is_rtl and font_path.exists():
            pdf.add_font("NotoNastaliqUrdu", "", str(font_path))
            pdf.set_font("NotoNastaliqUrdu", size=14)
            pdf.set_text_shaping(True)
            align = "R"
        else:
            pdf.set_font("helvetica", size=14)
            align = "L"

        pdf.multi_cell(w=0, h=10, text=translated_text, align=align)

        output_pdf_path = UPLOAD_DIR / f"output_{unique_id}.pdf"
        pdf.output(str(output_pdf_path))

        # Schedule cleanup
        background_tasks.add_task(cleanup_files, temp_input_path, output_pdf_path)

        return FileResponse(
            path=str(output_pdf_path),
            filename=f"translated_{file.filename}.pdf",
            media_type="application/pdf",
        )

    except Exception as e:
        # Cleanup input file on error
        cleanup_files(temp_input_path)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
