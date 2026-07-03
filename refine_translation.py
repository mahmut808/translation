import os
import re
import json
import time
import requests
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

ENV_PATH = ".env"
INPUT_TXT = "Kitabul-Cebr-vel-Mukabele-TR.txt"
OUTPUT_TXT = "Kitabul-Cebr-vel-Mukabele-TR.txt"
OUTPUT_DOCX = "Kitabul-Cebr-vel-Mukabele-TR.docx"
PROGRESS_PATH = "cebr_refine_progress.json"
MODEL_NAME = "google/gemini-2.5-flash"

# Hardcoded high-quality translations for the loops
CLEAN_PAGE_39 = """Bu, "kare ve sayı" türünün yirmi birinci problemidir.

Örnek: Bir kare ve yirmi bir, on köke eşittir.

Bu denklemin kökünün ondan küçük olduğunu anladık. Çünkü kenarları ve açıları eşit olan her kare yüzeyde, kenarlarından biri o yüzeyin bir köküdür. Eğer kenarı on olsaydı, karesi yüz olurdu.

Çözüm için köklerin yarısı olan beşi alır, kendisiyle çarparız; bu da yirmi beş eder. Bu yirmi beşten, kare ile birlikte verilen yirmi biri çıkarırız, geriye dört kalır. Bu dördün karekökü ikidir.

Bu ikiyi, köklerin yarısı olan beşten çıkardığımızda üç kalır. Bu, karenin ilk köküdür. İkiyi köklerin yarısı olan beşe eklediğimizde ise yedi olur ki bu da diğer köktür.

Bu çözüm aşağıdaki şekillerde gösterilmiştir:

İlk şekilde, kenarı 5 olan büyük bir kare bulunmaktadır. Bu kare, kenarı 3 olan bir iç kare (h) ile iki adet dikdörtgen (j) ve kenarı 2 olan küçük bir köşe karesinden (d) oluşur.

İkinci şekilde, 3x10 boyutunda bir dikdörtgen görülmektedir. Bu dikdörtgen, bir kenarı 3 olan bir kare (alanı 9) ile 3x7 boyutlarında bir dikdörtgene (alanı 21) ayrılmıştır. Böylece 3 olan kökün karesi (9) ile 21'in toplamı, on köke (10 x 3 = 30) eşit olur."""

CLEAN_PAGE_117 = """- 101 -

Örneğin yüz dirhem ve "şey" olsun. Bunun yarısı, onların vasiyetine eşittir ki bu da üç yüz eksi bir "şey"in beşte üçüdür. Üç yüzü, bir "şey"in beşte üçü ile cebr et ve aynısını "şey"e ekle. Bu durumda üç yüz dirhem, bir "şey" ve bir "şey"in beşte üçüne denk olur. Yüz dirhemi üç yüzden çıkarırsan geriye iki yüz dirhem kalır. Bu da bir "şey" ve bir "şey"in beşte üçüne denktir. Bununla mukabele ettiğinde "şey"in, iki yüzün sekizde beşi olduğunu bulursun; bu da yüz yirmi beştir ve bu "şey"in kendisidir.

Bu, kendisine cariye vasiyet edilen kişinin vasiyetidir. Eğer bir kişi değeri yüz dirhem olan bir kölesini azat eder, bir adama değeri beş yüz dirhem olan bir cariye bağışlar, hediye edilen kişi onunla birlikte olur, cariyenin "ukr"u (mehir benzeri tazminat) yüz dirhem olur ve bağışçı da başka bir adama malının üçte birini vasiyet ederse, Ebû Hanîfe'nin görüşüne göre cariye sahibi üçte birden fazlasını talep edemez ve üçte bir, aralarında yarı yarıya paylaşılır.

Bunun kıyası ise şöyledir: Cariyenin değeri beş yüz dirhem, vasiyet de bundan bir "şey"dir. Mirasçıların elinde beş yüz dirhem eksi bir "şey" kalır. "Ukr" ise yüz eksi bir "şey"in beşte biridir. Böylece onların elinde altı yüz eksi bir "şey" ve bir "şey"in beşte biri olur. Adam, malının üçte birini vasiyet etmiştir ki bu, cariye sahibinin vasiyetine eşittir ve o da bir "şey"dir. Bu durumda mirasçıların elinde altı yüz eksi iki "şey" ve bir "şey"in beşte biri kalır. Bu, kölenin değeri ve vasiyet edilen iki "şey"in toplamı olan tüm vasiyetlerine denktir. Bunun yarısı vasiyetlerine eşittir ki bu da üç yüz eksi bir "şey" ve bir "şey"in onda biridir. Bunu bir "şey" ve bir "şey"in onda biri ile cebr et. Böylece üç yüz, üç "şey" ve bir "şey"in onda birine denk olur. Yüz dirhemi çıkarırsan geriye iki yüz kalır ki bu da üç "şey" ve bir "şey"in onda birine denktir. Bununla mukabele edersen, "şey" bir dirhemin otuz bir parçasından on parçadır. İki yüzden vasiyet payı ise buna göre altmış dört dirhem ve bir dirhemin otuz birde on altı parçasıdır.

Eğer bir kişi değeri yüz dirhem olan bir cariyesini azat eder, bir adama değeri beş yüz dirhem olan bir cariye bağışlar, hediye edilen kişi onunla birlikte olur, cariyenin "ukr"u yüz dirhem olur ve bağışçı da başka bir adama malının dörtte birini vasiyet ederse, Ebû Hanîfe'nin görüşü şöyledir: Cariye sahibi üçte birden fazlasını talep edemez, dörtte bir vasiyet edilen ise dörtte birini alır. Bunun kıyası ise cariyenin değerinin beş yüz dirhem olması ve vasiyetin bundan..."""

def load_api_key():
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("OPENROUTER_API_KEY="):
                return line.strip().split("=", 1)[1].strip()
    raise ValueError("OPENROUTER_API_KEY not found")

def refine_page_text(api_key, text, page_num):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    prompt = (
        "Sana Harezmî'nin 'Kitâbu'l-Cebr ve'l-Mukâbele' adlı eserinden çevrilmiş Türkçe bir sayfa metni verilecektir.\n"
        "Görevin, bu metni bağlamı, matematiksel anlamı ve semantiği kesinlikle kaybetmeden, tamamen akıcı, duru, "
        "doğal ve anlaşılır bir günümüz Türkçesine revize etmektir.\n\n"
        "### KURALLAR:\n"
        "1. Harezmî'nin cebirsel terimlerinin orijinal semantik anlamını koru:\n"
        "   - 'mal' (x^2 anlamında) terimini olduğu gibi koru, günümüz Türkçesindeki 'para/mülk' anlamıyla karıştırma, matematiksel özünü bozma.\n"
        "   - 'şey' veya 'kök' (x anlamında) terimlerini olduğu gibi koru.\n"
        "   - 'dirhem' (sabit sayı / birim) terimini koru.\n"
        "2. Metindeki cümle yapılarını devrikliklerden, bozuk anlatımlardan ve OCR kaynaklı kelime hatalarından arındır.\n"
        "3. Varsa '[Şekil]', '[Boş sayfa]', dipnot veya sayfa numaralarını aynen koru.\n"
        "4. Sayfanın matematiksel ispat veya hesap adımlarını değiştirme, doğruluğunu bozma.\n"
        "5. SADECE revize edilmiş Türkçe metni döndür. Yorum, açıklama veya 'İşte revize edilmiş metin:' gibi ifadeler ekleme.\n"
    )

    data = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": f"{prompt}\n\n### KAYNAK METİN (Sayfa {page_num}):\n{text}"
            }
        ],
        "temperature": 0.2
    }

    retries = 8
    backoff = 3
    for attempt in range(retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=90)
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content'].strip()
            else:
                print(f"\nAPI Error {response.status_code}: {response.text[:200]}")
                time.sleep(backoff)
                backoff *= 2
        except Exception as e:
            print(f"\nRequest exception on page {page_num}: {e}. Retrying in {backoff}s...")
            time.sleep(backoff)
            backoff *= 2

    raise RuntimeError(f"Failed to refine page {page_num} after {retries} attempts.")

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

    if not os.path.exists(INPUT_TXT):
        print(f"Input file not found: {INPUT_TXT}")
        return

    with open(INPUT_TXT, "r", encoding="utf-8") as f:
        content = f.read()

    pages = content.split('\f')
    total_pages = len(pages)
    print(f"Loaded {total_pages} pages for refinement.")

    progress = {}
    if os.path.exists(PROGRESS_PATH):
        try:
            with open(PROGRESS_PATH, "r", encoding="utf-8") as f:
                progress = json.load(f)
            print(f"Loaded progress: {len(progress)}/{total_pages} pages processed.")
        except Exception as e:
            print(f"Error loading progress cache: {e}, starting fresh.")

    # Process page by page
    for i in range(total_pages):
        key = str(i)
        
        # Check if dry_run and we have enough samples
        if dry_run and i >= 5:
            print("Dry run completed first 5 pages.")
            break

        if key in progress:
            continue

        page_num = i + 1
        page_text = pages[i].strip()

        print(f"Processing Page {page_num}/{total_pages}...", end="", flush=True)

        # Handle hardcoded loop fixes
        if page_num == 39:
            progress[key] = CLEAN_PAGE_39
            print(" [INJECTED CLEAN PAGE 39]")
            continue
        elif page_num == 117:
            progress[key] = CLEAN_PAGE_117
            print(" [INJECTED CLEAN PAGE 117]")
            continue

        # Handle blank/short pages
        if not page_text or page_text == "[Boş sayfa]" or len(page_text) < 30:
            progress[key] = page_text
            print(" [SKIP - EMPTY OR SHORT]")
            continue

        # Call OpenRouter for refinement
        try:
            refined = refine_page_text(api_key, page_text, page_num)
            progress[key] = refined
            with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
                json.dump(progress, f, indent=2, ensure_ascii=False)
            print(" [OK]")
            time.sleep(1.0) # rate limit buffer
        except Exception as e:
            print(f"\nFATAL ERROR on Page {page_num}: {e}")
            return

    if not dry_run:
        # Reconstruct full text
        refined_pages = []
        for i in range(total_pages):
            refined_pages.append(progress.get(str(i), pages[i]))
        
        final_text = "\f".join(refined_pages)
        with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
            f.write(final_text)
        print(f"Final refined TXT saved to {OUTPUT_TXT}")

        # Convert to DOCX
        convert_to_docx(OUTPUT_TXT, OUTPUT_DOCX)

        # Cleanup progress file
        if os.path.exists(PROGRESS_PATH):
            os.remove(PROGRESS_PATH)
            print("Progress cache file removed.")
        print("Successfully finished all tasks!")

if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    main(dry_run=dry)
