import os
import re
import json
import time
import base64
import requests
import fitz  # PyMuPDF
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Constants
ENV_PATH = ".env"
INPUT_PDF = "613501769-Ibrahim-Hakki-Marifetname-8066аа.pdf"
OUTPUT_TXT = "Ibrahim-Hakki-Marifetname-TR.txt"
OUTPUT_DOCX = "Ibrahim-Hakki-Marifetname-TR.docx"
PROGRESS_PATH = "marifetname_progress.json"

# Load Gemini API Key
def load_api_key():
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("GEMINI_API_KEY="):
                return line.strip().split("=", 1)[1].strip()
    raise ValueError("GEMINI_API_KEY not found")

# Convert a PDF page to base64-encoded PNG
def page_to_base64(pdf_doc, page_num, dpi=130):
    page = pdf_doc[page_num]
    pix = page.get_pixmap(dpi=dpi)
    img_bytes = pix.tobytes("png")
    return base64.standard_b64encode(img_bytes).decode("utf-8")

# Translate a single page image via Gemini API
def translate_page(api_key, img_b64, page_num, total_pages):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent?key={api_key}"
    headers = {
        "Content-Type": "application/json"
    }

    prompt = (
        "Bu görüntü, Erzurumlu İbrahim Hakkı'nın 'Marifetnâme' adlı eserinin Türkçe çevirisinin "
        "taranmış bir sayfasıdır.\n\n"
        "### GÖREV:\n"
        "1. Sayfadaki Türkçe metni oku ve bağlamı, anlamı ve semantiği kesinlikle bozmadan tamamen akıcı, duru, "
        "doğal ve anlaşılır bir günümüz Türkçesine çevir (sadeleştir).\n"
        "2. Dini, tasavvufi, ahlaki ve bilimsel terimlerin özünü, ruhunu ve anlamını koru, "
        "fakat günümüz okuyucusunun rahatça anlayabileceği şekilde ifade et.\n"
        "3. Sayfa başlıklarını, sayfa numaralarını veya dipnotları varsa oldukları yerde koru.\n"
        "4. SADECE çevrilmiş/sadeleştirilmiş Türkçe metni döndür. Yorum, açıklama veya açıklayıcı not ekleme.\n"
        "5. Tekrarlara girmekten kesinlikle kaçın. Tekrarlayan cümleler yazma.\n"
    )

    data = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": "image/png",
                            "data": img_b64
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2
        }
    }

    retries = 8
    backoff = 3
    for attempt in range(retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=90)
            if response.status_code == 200:
                result = response.json()
                return result['candidates'][0]['content']['parts'][0]['text'].strip()
            else:
                print(f"\nAPI Error {response.status_code} on page {page_num+1}: {response.text[:200]}")
                time.sleep(backoff)
                backoff *= 2
        except Exception as e:
            print(f"\nRequest exception on page {page_num+1}: {e}. Retrying in {backoff}s...")
            time.sleep(backoff)
            backoff *= 2

    raise RuntimeError(f"Failed to translate page {page_num+1} after {retries} attempts.")

# Convert TXT output to DOCX
def convert_to_docx(txt_path, docx_path):
    doc = Document()

    # Page setup
    for section in doc.sections:
        from docx.shared import Inches
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Styles
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)

    COLOR_HEAD = RGBColor(0x1B, 0x36, 0x5D)
    COLOR_PAGE = RGBColor(0x8B, 0x00, 0x00)

    with open(txt_path, 'r', encoding='utf-8') as f:
        content = f.read()

    pages = content.split('\f')

    first = True
    for page_text in pages:
        page_text = page_text.strip()
        if not page_text:
            continue

        if not first:
            doc.add_page_break()
        first = False

        paragraphs = page_text.split('\n\n')
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # Page markers
            if para.startswith('[Boş sayfa]') or para.startswith('[Şekil]'):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(para)
                run.italic = True
                run.font.color.rgb = COLOR_PAGE
                run.font.size = Pt(10)
                continue

            # Page number line (e.g. "Sayfa 5" or just a number)
            if re.match(r'^(Sayfa\s+)?\d+$', para.strip()):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(para)
                run.bold = True
                run.font.color.rgb = COLOR_PAGE
                run.font.size = Pt(9)
                continue

            # Regular paragraph
            p = doc.add_paragraph(para)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(6)

    doc.save(docx_path)
    print(f"DOCX saved to {docx_path}")

def main(dry_run=False):
    try:
        api_key = load_api_key()
    except Exception as e:
        print(f"Error loading API key: {e}")
        return

    if not os.path.exists(INPUT_PDF):
        print(f"Input PDF not found: {INPUT_PDF}")
        return

    pdf_doc = fitz.open(INPUT_PDF)
    total_pages = len(pdf_doc)
    print(f"PDF loaded: {total_pages} pages. Using direct Gemini API.")

    # Load progress
    progress = {}
    if os.path.exists(PROGRESS_PATH):
        try:
            with open(PROGRESS_PATH, "r", encoding="utf-8") as f:
                progress = json.load(f)
            print(f"Resumed: {len(progress)}/{total_pages} pages already done.")
        except Exception as e:
            print(f"Error loading progress cache: {e}, starting fresh.")

    pages_to_process = range(total_pages)
    if dry_run:
        print("Dry run active: Processing first 5 pages only.")
        pages_to_process = range(min(5, total_pages))

    # Translate pages
    for i in pages_to_process:
        key = str(i)
        if key in progress:
            continue

        print(f"Page {i+1}/{total_pages}...", end="", flush=True)
        try:
            img_b64 = page_to_base64(pdf_doc, i)
            translated = translate_page(api_key, img_b64, i, total_pages)
            progress[key] = translated
            with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
                json.dump(progress, f, indent=2, ensure_ascii=False)
            print(" [OK]")
            time.sleep(4.5)  # 4.5s delay to stay within the 15 RPM limit of the free tier
        except Exception as e:
            print(f"\nFATAL error on page {i+1}: {e}")
            print("Progress saved. Rerun to resume.")
            return

    if not dry_run:
        print("Compiling final document...")
        parts = []
        for i in range(total_pages):
            parts.append(progress[str(i)])
        final = "\f".join(parts)

        with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
            f.write(final)
        print(f"TXT saved to {OUTPUT_TXT}")

        # Convert to DOCX
        convert_to_docx(OUTPUT_TXT, OUTPUT_DOCX)

        # Cleanup progress
        if os.path.exists(PROGRESS_PATH):
            os.remove(PROGRESS_PATH)
            print("Progress file cleaned up.")
        print("DONE!")
    else:
        print("Dry run finished successfully. First 5 pages translated.")
        print("Sample translations saved in the progress JSON cache file.")

if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    main(dry_run=dry)
