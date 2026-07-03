import os
import re
import json
import time
import base64
import requests
import fitz  # PyMuPDF

# Constants
ENV_PATH = ".env"
INPUT_PDF = "columbia_aco000196_hi_2 2026-06-25 pmt 12.52.24.pdf"
OUTPUT_TXT = "Kitabul-Cebr-vel-Mukabele-TR.txt"
OUTPUT_DOCX = "Kitabul-Cebr-vel-Mukabele-TR.docx"
PROGRESS_PATH = "cebr_translation_progress.json"
MODEL_NAME = "google/gemini-2.5-flash"  # Use 2.5 via OpenRouter

# Load OpenRouter API Key
def load_api_key():
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("OPENROUTER_API_KEY="):
                return line.strip().split("=", 1)[1].strip()
    raise ValueError("OPENROUTER_API_KEY not found")

# Convert a PDF page to base64-encoded PNG
def page_to_base64(pdf_doc, page_num, dpi=150):
    page = pdf_doc[page_num]
    pix = page.get_pixmap(dpi=dpi)
    img_bytes = pix.tobytes("png")
    return base64.standard_b64encode(img_bytes).decode("utf-8")

# Translate a single page image via OpenRouter API
def translate_page(api_key, img_b64, page_num, total_pages):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    prompt = (
        "Bu görüntü, Harezmî'nin 'Kitâbu'l-Cebr ve'l-Mukâbele' adlı Arapça matematik eserinin "
        "taranmış bir sayfasıdır (1939 Kahire baskısı).\n\n"
        "### GÖREV:\n"
        "1. Sayfadaki Arapça metni oku ve DOĞRUDAN GÜNÜMÜZ TÜRKÇESİNE çevir.\n"
        "2. Matematiksel ifadeleri, denklemleri ve formülleri olduğu gibi koru.\n"
        "3. Sayfa numarasını varsa başa yaz.\n"
        "4. Dipnotları ve kenar notlarını da çevir.\n"
        "5. Eğer sayfada metin yoksa (boş sayfa, sadece resim vb.) '[Boş sayfa]' veya '[Şekil]' yaz.\n"
        "6. SADECE çevrilmiş Türkçe metni döndür. Yorum veya açıklama ekleme.\n"
        "7. Sade, günlük Türkçe kullan. Herkesin anlayabileceği bir dil kullan.\n"
    )

    data = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_b64}"
                        }
                    }
                ]
            }
        ],
        "temperature": 0.2
    }

    retries = 8
    backoff = 3
    for attempt in range(retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=120)
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                print(f"\nAPI Error {response.status_code}: {response.text[:200]}")
                time.sleep(backoff)
                backoff *= 2
        except Exception as e:
            print(f"\nRequest exception: {e}. Retrying in {backoff}s...")
            time.sleep(backoff)
            backoff *= 2

    raise RuntimeError(f"Failed to translate page {page_num+1} after {retries} attempts.")

# Convert TXT output to DOCX
def convert_to_docx(txt_path, docx_path):
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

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


def main():
    try:
        api_key = load_api_key()
    except Exception as e:
        print(f"Error: {e}")
        return

    print(f"OpenRouter API key loaded. Model: {MODEL_NAME}")

    pdf_doc = fitz.open(INPUT_PDF)
    total_pages = len(pdf_doc)
    print(f"PDF loaded: {total_pages} pages")

    # Load progress
    progress = {}
    if os.path.exists(PROGRESS_PATH):
        try:
            with open(PROGRESS_PATH, "r", encoding="utf-8") as f:
                progress = json.load(f)
            print(f"Resumed: {len(progress)}/{total_pages} pages already done.")
        except Exception as e:
            print(f"Error loading progress: {e}, starting fresh.")

    # Translate each page
    for i in range(total_pages):
        key = str(i)
        if key in progress:
            continue

        print(f"Page {i+1}/{total_pages}...", end="", flush=True)
        img_b64 = page_to_base64(pdf_doc, i)
        try:
            translated = translate_page(api_key, img_b64, i, total_pages)
            progress[key] = translated
            with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
                json.dump(progress, f, indent=2, ensure_ascii=False)
            print(" [OK]")
            time.sleep(2.0)  # Rate limit buffer
        except Exception as e:
            print(f"\nFATAL on page {i+1}: {e}")
            print("Progress saved. Rerun to resume.")
            return

    # Compile TXT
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


if __name__ == "__main__":
    main()
