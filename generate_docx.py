import os
import re
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

INPUT_PATH = "0204Shafici.Umm.Shamela0001655-ara1-TR.txt"
OUTPUT_PATH = "0204Shafici.Umm.Shamela0001655-ara1-TR.docx"

# Arabic headings mapping to Turkish
arabic_headings_map = {
    "[غسل النجاسات]": "[Necasetlerin Yıkanması]",
    "[باب كلام الإمام وجلوسe بعد السلام]": "[İmamın Selamdan Sonra Konuşması ve Oturması Bölümü]",
    "[حجة أن يكون على من بعدهم حجة]": "[Sonrakilere Karşı Delil Olması Konusundaki Delil]",
    "[مسافة القصر]": "[Namazı Kısaltma Mesafesi]",
    "[الحكم في تارك الصلاة]": "[Namazı Terk Edenin Hükmü]",
    "[باب ما يكون بعد الدفن]": "[Definden Sonra Yapılacaklar Bölümü]",
    "[باب كيف تعد الماشية]": "[Zekat Hayvanlarının Nasıl Sayılacağı Bölümü]",
    "[باب تعجيل الصدقة]": "[Zekatın Vaktinden Önce Verilmesi Bölümü]",
    "[باب زكاة مال القراض]": "[Mudarebe (Karaz) Malının Zekatı Bölümü]",
    "[باب من طلب من أهل السهمan]": "[Zekat Payı Sahiplerinden İsteyenin Durumu Bölümü]",
    "[كتاب البيوع]": "[Alım-Satım (Büyû') Kitabı]",
    "[باب في الجائحة]": "[Semavi Afetler (Câiha) Bölümü]",
    "[باب صفات الحيوان إذا كانت دينا]": "[Borç Olarak Hayvan Verildiğinde Aranacak Nitelikler Bölümü]",
    "[الإقرار بغصب الدار ثم ببيعها]": "[Evin Gasp Edildiğini İkrar Ettikten Sonra Satılması]",
    "[الغصب]": "[Gasp (Haksız El Koyma)]",
    "[في كراء الأرض والدار]": "[Arazi ve Ev Kiralama Hakkında]",
    "[كتاب الوصايا]": "[Vasiyetler Kitabı]",
    "[باب الوصية وترك الوصية]": "[Vasiyet Yapmak ve Yapmamak Bölümü]",
    "[باب الوصية بمثل نصيب أحد ولده أو أحد ورثته]": "[Çocuklarından Veya Varislerinden Birinin Payı Kadar Vasiyet Etme Bölümü]",
    "[الخلاف في قتال أهل البغي]": "[Asilerle (Bağîlerle) Savaşma Konusundaki İhtilaf]",
    "[باب إتيان النساء في أدبارهن]": "[Kadınlara Arkadan Yaklaşma Bölümü]",
    "[باب الاستمناء]": "[İstimna (Mastürbasyon) Bölümü]",
    "[باب نفقة المطلقة]": "[Boşanmış Kadının Nafakası Bölümü]",
    "[المرأة تقتل حبلى وتقتل]": "[Gebe Kadının Öldürülmesi ve Cezalandırılması]",
    "[الحكم بين أهل الذمة in القتل]": "[Cinayet Konusunda Zımmîler Arasındaki Hüküm]",
    "[الحكم بين أهل الذمة في القتل]": "[Cinayet Konusunda Zımmîler Arasındaki Hüküm]",
    "[كتاب النفي في الزنا]": "[Zinada Sürgün (Nefiy) Kitabı]",
    "[حد الخمر]": "[İçki Cezası (Haddi)]",
    "[في معنى فقد يفترقان في غيره]": "[İki Şeyin Başka Konularda Ayrılması Anlamında]",
    "[باب بيع الثمار قبل أن يبدو صلاحها]": "[Olgunlaşmadan Önce Meyvelerin Satışı Bölümü]",
    "[باب الوكالة في الخصومة]": "[Davalarda Vekalet Bölümü]",
    "[كتاب السجود]": "[Secde Kitabı]",
    "[حمالة العبيد]": "[Kölelerin Kefaleti]",
    "[كتاب المكاتب]": "[Mükâteb (Kitabet Sözleşmeli Köleler) Kitabı]"
}

def add_page_number(run):
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = "PAGE"
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    r = run._r
    r.append(fldChar1)
    r.append(instrText)
    r.append(fldChar2)
    r.append(fldChar3)

def format_page_marker(marker):
    match = re.search(r"PageV(\d+)P(\d+)", marker)
    if match:
        vol = int(match.group(1))
        page = int(match.group(2))
        if vol == 0:
            return f"— {page}. Sayfa —"
        else:
            return f"— Cilt {vol}, Sayfa {page} —"
    return marker

def translate_heading(heading_line):
    text = heading_line[5:].strip()
    if text in arabic_headings_map:
        text = arabic_headings_map[text]
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    return text

def add_styled_heading(doc, text, level):
    heading = doc.add_paragraph()
    heading.paragraph_format.keep_with_next = True
    if level == 1:
        heading.paragraph_format.page_break_before = True
        heading.paragraph_format.space_before = Pt(24)
        heading.paragraph_format.space_after = Pt(12)
        run = heading.add_run(text)
        run.font.name = 'Georgia'
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = RGBColor(128, 0, 0) # Dark Maroon
    elif level == 2:
        heading.paragraph_format.space_before = Pt(16)
        heading.paragraph_format.space_after = Pt(6)
        run = heading.add_run(text)
        run.font.name = 'Georgia'
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(44, 62, 80) # Slate Blue
    else:
        heading.paragraph_format.space_before = Pt(12)
        heading.paragraph_format.space_after = Pt(6)
        run = heading.add_run(text)
        run.font.name = 'Georgia'
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = RGBColor(44, 62, 80)
    return heading

def add_styled_paragraph(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)
    return p

def add_page_marker_paragraph(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = 'Georgia'
    run.font.size = Pt(9.5)
    run.font.bold = True
    run.font.italic = True
    run.font.color.rgb = RGBColor(128, 128, 128)
    return p

def main():
    print(f"Reading file: {INPUT_PATH}...")
    if not os.path.exists(INPUT_PATH):
        print(f"Error: {INPUT_PATH} not found.")
        sys.exit(1)

    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        lines = f.readlines()

    print(f"Read {len(lines)} lines. Parsing paragraphs...")

    arabic_char_pattern = re.compile(r"[\u0600-\u06FF]")
    latin_char_pattern = re.compile(r"[a-zA-ZğüşıöçĞÜŞİÖÇ]")

    paragraphs = []
    current_text = []

    def flush():
        nonlocal current_text
        if current_text:
            txt = " ".join(current_text)
            txt = re.sub(r"\s+", " ", txt).strip()
            if txt:
                paragraphs.append(("text", txt))
            current_text.clear()

    for idx, line in enumerate(lines):
        line_str = line.strip()
        if not line_str:
            continue
        
        # Skip header metadata lines (we will build cover page manually)
        if line_str.startswith("######OpenITI#") or line_str.startswith("#META#"):
            flush()
            continue
            
        if line_str.startswith("# PageV"):
            flush()
            paragraphs.append(("page_marker", line_str))
            continue
            
        if line_str.startswith("### |"):
            flush()
            paragraphs.append(("heading", line_str))
            continue
            
        # Check if Arabic content line
        ar_chars = len(arabic_char_pattern.findall(line_str))
        lat_chars = len(latin_char_pattern.findall(line_str))
        if ar_chars > 0 and lat_chars <= 2:
            # Discard Arabic content line
            continue
            
        # It is a Turkish content line!
        is_continuation = line_str.startswith("~~") or line_str.startswith("~")
        
        # Strip prefixes
        cleaned = line_str
        if cleaned.startswith("~~"):
            cleaned = cleaned[2:]
        elif cleaned.startswith("#"):
            cleaned = cleaned[1:]
        cleaned = cleaned.strip()
        
        if is_continuation:
            current_text.append(cleaned)
        else:
            flush()
            current_text.append(cleaned)

    flush()

    print(f"Parsed {len(paragraphs)} elements. Writing to Word Document...")

    # Initialize document
    doc = docx.Document()

    # Set page margins (1 inch / 2.54 cm)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        # Enable footers
        section.different_first_page_header_footer = True
        
        # Add footer page numbers
        footer = section.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run("el-Ümm Tercümesi  |  Sayfa ")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(9.5)
        run.font.italic = True
        run.font.color.rgb = RGBColor(128, 128, 128)
        
        add_page_number(p.add_run())

    # Build Cover Page
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(120)
    title_p.paragraph_format.space_after = Pt(12)
    run_title = title_p.add_run("EL-ÜMM")
    run_title.font.name = 'Georgia'
    run_title.font.size = Pt(36)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(128, 0, 0) # Dark Maroon

    subtitle_p = doc.add_paragraph()
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_p.paragraph_format.space_after = Pt(24)
    run_sub = subtitle_p.add_run("TÜRKÇE TERCÜMESİ")
    run_sub.font.name = 'Georgia'
    run_sub.font.size = Pt(18)
    run_sub.font.bold = True
    run_sub.font.color.rgb = RGBColor(44, 62, 80) # Slate Blue

    author_p = doc.add_paragraph()
    author_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    author_p.paragraph_format.space_after = Pt(120)
    run_auth = author_p.add_run("İmam Şâfiî\n")
    run_auth.font.name = 'Georgia'
    run_auth.font.size = Pt(14)
    run_auth.font.bold = True
    run_auth_dates = author_p.add_run("(Ebû Abdullah Muhammed bin İdris eş-Şâfiî, 150 - 204 H.)")
    run_auth_dates.font.name = 'Georgia'
    run_auth_dates.font.size = Pt(11)
    run_auth_dates.font.italic = True
    run_auth_dates.font.color.rgb = RGBColor(100, 100, 100)

    info_p = doc.add_paragraph()
    info_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_info = info_p.add_run(
        "Arapça Orijinal Baskı: Darü'l-Ma'rifet, Beyrut, 1410 H. / 1990 M.\n"
        "Cilt Sayısı: 8 Cilt (2233 Orijinal Sayfa)\n"
        "Format: OpenITI Sayfa Yapısıyla Uyumlu Türkçe Çeviri"
    )
    run_info.font.name = 'Times New Roman'
    run_info.font.size = Pt(10.5)
    run_info.font.italic = True
    run_info.font.color.rgb = RGBColor(128, 128, 128)

    # Content loop
    total_elements = len(paragraphs)
    for index, (p_type, p_val) in enumerate(paragraphs):
        # Progress indication
        if (index + 1) % 1000 == 0 or index + 1 == total_elements:
            print(f"Processed {index + 1}/{total_elements} elements...")
            
        if p_type == "page_marker":
            marker_text = format_page_marker(p_val)
            add_page_marker_paragraph(doc, marker_text)
            
        elif p_type == "heading":
            heading_text = translate_heading(p_val)
            lowered = heading_text.lower()
            if "kitab" in lowered or "kitâb" in lowered:
                add_styled_heading(doc, heading_text, level=1)
            else:
                add_styled_heading(doc, heading_text, level=2)
                
        elif p_type == "text":
            add_styled_paragraph(doc, p_val)

    print("Saving document...")
    doc.save(OUTPUT_PATH)
    print(f"Successfully generated DOCX file: {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
