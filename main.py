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
from fpdf import FPDF

load_dotenv()

os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")

input_document_path = Path("files/test-1.pdf")

if input_document_path.suffix == ".pptx":
    loader = UnstructuredPowerPointLoader(input_document_path)
elif input_document_path.suffix == ".pdf":
    loader = PyPDFLoader(input_document_path)
else:
    raise Exception("Unsupported file type")

data = loader.load()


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

# The system prompt will be set dynamically based on context
text_content = "\n\n".join([doc.page_content for doc in data])
result = agent.invoke(
    {"messages": [{"role": "user", "content": text_content}]},
    context={"from_lang": "English", "to_lang": "Urdu"},
)

# Extract translated text from the final AI message
if isinstance(result, dict) and "messages" in result:
    translated_text = result["messages"][-1].content
else:
    translated_text = str(result)

# Generate PDF with RTL text shaping using FPDF2
print("Generating PDF...")
pdf = FPDF()
pdf.add_page()
pdf.set_auto_page_break(auto=True, margin=15)

# Add the Urdu font (assuming it's relative to the script directory)
font_path = Path(__file__).parent / "fonts" / "NotoNastaliqUrdu-Regular.ttf"
if not font_path.exists():
    print(f"Warning: Font file not found at {font_path}")
    print("Please download NotoNastaliqUrdu-Regular.ttf into the 'fonts' folder.")
else:
    pdf.add_font("NotoNastaliqUrdu", "", str(font_path))
    pdf.set_font("NotoNastaliqUrdu", size=14)

    # Enable text shaping for complex Arabic/Urdu ligatures
    pdf.set_text_shaping(True)

    # align="R" ensures RTL reading direction and formatting
    pdf.multi_cell(w=0, h=10, text=translated_text, align="R")

    output_pdf_path = "translated_document.pdf"
    pdf.output(output_pdf_path)
    print(f"PDF successfully generated and saved to {output_pdf_path}")
