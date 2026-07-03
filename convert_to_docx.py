import os
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

INPUT_PATH = "967789767-TERCUME-İ-HİYEL-SADE.txt"
OUTPUT_PATH = "967789767-TERCUME-İ-HİYEL-SADE.docx"

def convert():
    doc = Document()
    
    # Configure page setup
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
    
    # Configure Normal Style
    normal_style = doc.styles['Normal']
    normal_font = normal_style.font
    normal_font.name = 'Calibri'
    normal_font.size = Pt(11)
    normal_font.color.rgb = RGBColor(0x22, 0x22, 0x22) # Dark grey for softer reading
    
    # Define custom colors
    COLOR_PRIMARY = RGBColor(0x1B, 0x36, 0x5D)  # Deep Navy for Headings
    COLOR_SECONDARY = RGBColor(0x70, 0x80, 0x90) # Slate Grey for subheadings
    COLOR_ACCENT = RGBColor(0x8B, 0x00, 0x00)    # Dark Red for folio markers [162a]
    
    # Add a custom heading function
    def add_custom_heading(text, level):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.bold = True
        
        if level == 1:
            run.font.size = Pt(16)
            run.font.color.rgb = COLOR_PRIMARY
        elif level == 2:
            run.font.size = Pt(13)
            run.font.color.rgb = COLOR_SECONDARY
        else:
            run.font.size = Pt(11)
            run.font.color.rgb = COLOR_SECONDARY
        return p

    def add_markdown_paragraph(text, align=None, is_folio=False):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(6)
        if align:
            p.alignment = align
            
        if is_folio:
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(text)
            run.font.name = 'Calibri'
            run.font.size = Pt(9.5)
            run.bold = True
            run.italic = True
            run.font.color.rgb = COLOR_ACCENT
            return p
            
        # Parse simple markdown bold **text** and italic *text*
        tokens = re.split(r'(\*\*.*?\*\*|\*.*?\*)', text)
        for token in tokens:
            if token.startswith('**') and token.endswith('**'):
                clean = token[2:-2]
                if clean:
                    run = p.add_run(clean)
                    run.bold = True
            elif token.startswith('*') and token.endswith('*'):
                clean = token[1:-1]
                if clean:
                    run = p.add_run(clean)
                    run.italic = True
            else:
                if token:
                    p.add_run(token)
        return p

    with open(INPUT_PATH, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split by form-feeds (page breaks)
    pages = content.split('\f')
    
    first_page = True
    
    for page in pages:
        if not page.strip():
            continue
            
        if not first_page:
            doc.add_page_break()
        first_page = False
        
        # Split page into paragraphs
        paragraphs = page.split('\n\n')
        
        for para in paragraphs:
            para_text = para.strip()
            if not para_text:
                continue
                
            # Check for folio markers like [162a] or [1b]
            if re.match(r'^\[\d+[ab]\]$', para_text):
                add_markdown_paragraph(f"--- Folio {para_text[1:-1]} ---", align=WD_ALIGN_PARAGRAPH.CENTER, is_folio=True)
                continue
                
            # Check for headings
            # If paragraph starts and ends with ** or is a major heading indicator
            # E.g. **ALTINCI BÖLÜM - Hileler Tercümesi**
            is_heading = False
            if para_text.startswith('**') and para_text.endswith('**') and len(para_text) < 200:
                clean_text = para_text[2:-2].strip()
                # Check level
                if "BÖLÜM" in clean_text.upper() or "NEVİ" in clean_text.upper() or "SÖZLÜK" in clean_text.upper() or clean_text.isupper():
                    add_custom_heading(clean_text, level=1)
                else:
                    add_custom_heading(clean_text, level=2)
                is_heading = True
            elif (para_text.startswith('Birinci Bölüm:') or para_text.startswith('İkinci Bölüm:') or 
                  para_text.startswith('Üçüncü Bölüm:') or para_text.startswith('Dördüncü Bölüm:') or
                  para_text.startswith('Beşinci Bölüm:') or para_text.startswith('Birinci Kısım:') or
                  para_text.startswith('İkinci Kısım:') or para_text.startswith('Üçüncü Kısım:') or
                  para_text.startswith('Dördüncü Kısım:') or para_text.startswith('Beşinci Kısım:') or
                  para_text.startswith('Altıncı Bölüm:') or para_text.startswith('Yedinci Bölüm:') or
                  para_text.startswith('Sekizinci Bölüm:') or para_text.startswith('Dokuzuncu Bölüm:') or
                  para_text.startswith('Onuncu Bölüm:') or para_text.startswith('On Birinci Bölüm:') or
                  para_text.startswith('On İkinci Bölüm:') or para_text.startswith('On Üçüncü Bölüm:') or
                  para_text.startswith('On Dördüncü Bölüm:') or para_text.startswith('On Beşinci Bölüm:')) and len(para_text) < 150:
                add_custom_heading(para_text, level=2)
                is_heading = True
            elif (para_text.startswith('BİRİNCİ BÖLÜM') or para_text.startswith('İKİNCİ BÖLÜM') or
                  para_text.startswith('ÜÇÜNCÜ BÖLÜM') or para_text.startswith('DÖRDÜNCÜ BÖLÜM') or
                  para_text.startswith('BEŞİNCİ BÖLÜM') or para_text.startswith('ALTINCI BÖLÜM') or
                  para_text.startswith('TERCÜME-İ HİYEL') or para_text.startswith('TAKDİM') or
                  para_text.startswith('İÇİNDEKİLER')) and len(para_text) < 100:
                add_custom_heading(para_text, level=1)
                is_heading = True
            
            if is_heading:
                continue
                
            # Handle regular text
            # Determine alignment
            align = None
            # Check if text is just center-aligned signature block (e.g. Cumhurbaşkanı)
            if "Recep Tayyip Erdoğan" in para_text or "Cumhurbaşkanı" in para_text or "T. C." == para_text:
                align = WD_ALIGN_PARAGRAPH.CENTER
            elif para_text.startswith('[Şekil'):
                # Center figures
                align = WD_ALIGN_PARAGRAPH.CENTER
                # Style figure captions nicely
                p = doc.add_paragraph()
                p.alignment = align
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(8)
                p.paragraph_format.keep_with_next = True
                run = p.add_run(para_text)
                run.font.name = 'Calibri'
                run.font.size = Pt(10)
                run.bold = True
                run.italic = True
                run.font.color.rgb = COLOR_SECONDARY
                continue
                
            add_markdown_paragraph(para_text, align=align)

    doc.save(OUTPUT_PATH)
    print(f"Successfully converted to {OUTPUT_PATH}")

if __name__ == "__main__":
    convert()
