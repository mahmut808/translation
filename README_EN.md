# AI Language Translation Tools

This repository contains various AI (Gemini API & OpenRouter) based translation and formatting tools developed to translate and simplify historical Islamic jurisprudence, science, mechanics, and Sufi texts (Arabic and Ottoman Turkish) into modern Turkish.

## Contents and Tools

### 1. Translation and Simplification Scripts

*   **`translate_umm.py`**
    *   **Description:** Translates the Arabic OpenITI formatted text of Imam al-Shafi'i's classical jurisprudence work **"el-Ümm"** into academic and fluent Turkish using the Gemini API. It preserves all OpenITI formatting tags such as page numbers, titles, and paragraph markers.
*   **`translate_book.py`**
    *   **Description:** Simplifies transcribed Ottoman Turkish texts describing al-Jazari's mechanical devices into clear, modern Turkish. It automatically replaces archaic words with modern equivalents and ensures the correct translation of mechanical terminology.
*   **`translate_marifetname.py`**
    *   **Description:** Reads scanned Turkish PDF pages of Erzurumlu Ibrahim Hakki's **"Marifetnâme"** using Gemini Vision and adapts them into fluent, modern Turkish.
*   **`translate_pdf_vision.py`**
    *   **Description:** Translates scanned Arabic pages of Al-Khwarizmi's famous mathematical treatise **"Kitab al-Jabr wa'l-Muqabala"** directly into Turkish using Gemini Vision (via OpenRouter). It fully preserves formulas and mathematical structures.
*   **`refine_translation.py`**
    *   **Description:** Performs a second refinement phase to correct syntax issues, awkward phrasing, and OCR errors in translated algebra texts. It preserves the mathematical integrity of historical terms (such as mal, şey, kök).

### 2. Document Formatting and Helper Tools

*   **`convert_to_docx.py`**
    *   **Description:** Converts translated plain text (TXT) files into professional Microsoft Word (.docx) documents, detecting markdown headings and form-feed (`\f`) page breaks.
*   **`generate_docx.py`**
    *   **Description:** A custom formatter that converts "el-Ümm" translation outputs into a Word (.docx) document complete with Arabic heading mappings, a stylized cover page, custom page numbering, and footers.
*   **`markdown_to_text.py`**
    *   **Description:** A general utility tool that fetches markdown or HTML content from a URL and strips all tags to produce clean plain text.
*   **`cross_validator.py`**
    *   **Description:** Automatically generates a validation report (`cross_validation_report.md`) by comparing the translation against the original PDF and transcription file page-by-page.

---

## Installation and Configuration

These translation tools require an API key to function.

1.  **Installing Dependencies:**
    ```bash
    pip install requests pymupdf python-docx beautifulsoup4 markdown
    ```

2.  **Environment Variables:**
    Create a `.env` (or `translation.env`) file in the same directory as the script you want to run and add your API keys:
    ```env
    GEMINI_API_KEY=Your_Gemini_API_Key
    OPENROUTER_API_KEY=Your_OpenRouter_API_Key
    ```

## Usage

Each script can be run from the command line with optional parameters:

```bash
# Start el-Ümm Translation
python3 translate_umm.py

# Start Kitabü't-Tercüme-i Hiyel Translation
python3 translate_book.py

# Convert to DOCX Format
python3 convert_to_docx.py
```

---

## License

This project is licensed under the **Creative Commons Attribution 4.0 International (CC BY 4.0)** License. You are free to share and adapt the material as long as appropriate credit/attribution is given.
