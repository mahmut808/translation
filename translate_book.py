import os
import re
import json
import time
import requests

# Constants
ENV_PATH = ".env"
INPUT_PATH = "967789767-TERCUME-İ-HİYEL.txt"
OUTPUT_PATH = "967789767-TERCUME-İ-HİYEL-SADE.txt"
PROGRESS_PATH = "translation_progress.json"
MODEL_NAME = "gemini-3.1-flash-lite"

# Load API Key from .env
def load_api_key():
    if not os.path.exists(ENV_PATH):
        raise FileNotFoundError(f"Could not find .env file at {ENV_PATH}")
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("GEMINI_API_KEY="):
                return line.strip().split("=")[1].strip()
    raise ValueError("GEMINI_API_KEY not found in .env file.")

# Translation function using requests
def translate_chunk(api_key, chunk_text, chunk_index, total_chunks):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    
    prompt = (
        "Sen Osmanlı Türkçesi konusunda uzman bir çevirmensin. "
        "Görevin, aşağıdaki metni GÜNÜMÜZ SADE TÜRKÇESİNE çevirmektir. "
        "Herhangi bir Osmanlıca veya akademik bilgisi olmayan, sıradan bir Türk vatandaşının rahatça anlayabileceği bir dil kullan.\n\n"
        "### ÖNEMLİ KURALLAR:\n"
        "1. ESKİ KELİMELERİ KULLANMA. Şu tür kelimeleri asla kullanma ve bunların yerine günlük karşılıklarını yaz:\n"
        "   - 'mezkûr' → 'bahsedilen' veya 'bu'\n"
        "   - 'vaz etmek/vaz olunmak' → 'koymak/konulmak'\n"
        "   - 'pes' → 'böylece' veya 'dolayısıyla'\n"
        "   - 'bi'z-zarure' → 'zorunlu olarak' veya 'kaçınılmaz olarak'\n"
        "   - 'keyfiyet' → 'durum' veya 'nasıl çalıştığı'\n"
        "   - 'sûret' → 'görünüş' veya 'şekil'\n"
        "   - 'beyan etmek' → 'açıklamak' veya 'anlatmak'\n"
        "   - 'kaçan ki' → 'ne zaman'\n"
        "   - 'hînde' → 'o anda'\n"
        "   - 'ba'dehu/ba'de zalik' → 'bundan sonra' veya 'sonra'\n"
        "   - 'muttasıl' → 'bağlı' veya 'birleşik'\n"
        "   - 'muhkem' → 'sağlam' veya 'iyice'\n"
        "   - 'sühûlet' → 'kolaylık'\n"
        "   - 'ilka etmek' → 'bırakmak' veya 'atmak'\n"
        "   - 'makam' → 'yer' veya 'konum'\n"
        "   - 'avdet etmek' → 'geri dönmek'\n"
        "   - 'finkân/binkâm' → 'su saati' veya 'saat düzeneği'\n"
        "   - 'tarcehâr' → 'kâse şeklinde kap' veya 'şamandıra kabı'\n"
        "   - 'mikebbe' → 'kubbe şeklinde kapak'\n"
        "   - 'serîr' → 'platform' veya 'oturma yeri'\n"
        "   - 'bunduka/benâdık' → 'bilye' veya 'küçük top'\n"
        "   - 'zevrak' → 'kayık'\n"
        "   - 'feyyâl' → 'fil sürücüsü'\n"
        "   - 'şebeh' → 'pirinç (metal)'\n"
        "   - 'nuhâs' → 'bakır'\n"
        "   - 'zu'bân/su'bân' → 'yılan' veya 'ejderha'\n"
        "   - 'minkar' → 'gaga'\n"
        "   - 'mir'ât' → 'ayna' veya 'metal levha'\n"
        "   - 'sadr' → 'ön kısım' veya 'göğüs'\n"
        "   - Benzer tüm eski kelimeleri modern karşılıklarıyla değiştir.\n\n"
        "2. Cümleleri kısa ve anlaşılır tut. Uzun, iç içe geçmiş Osmanlıca cümle yapılarını böl.\n"
        "3. Teknik mekanik terimleri açıklayıcı şekilde çevir. Örneğin 'çark-ı har' yerine 'çark' veya 'dişli çark', 'düstûr' yerine 'hesap çizelgesi' gibi.\n"
        "4. Zaten günümüz Türkçesinde olan kısımları (Giriş, akademik açıklamalar) olduğu gibi bırak.\n\n"
        "### METİN ÖZELLİKLERİ:\n"
        "- Metin, Latin harfli transkripsiyonla yazılmış Osmanlıca bir el yazması çevirisidir.\n"
        "- Özel karakterler: √=h(ح), «/»=h(خ), ≠=z(ذ), §=s(ص), ∂=d/z(ض), †/‰=t(ط), @=z(ظ), ¡=ayn(ع), π=g(غ), …/¢=k(ق), ¿/&=s(ث)\n"
        "- El-Cezerî'nin mekanik aletlerini (su saatleri, otomatlar, fıskiyeler vb.) anlatan 16. yüzyıl çevirisidir.\n\n"
        "### BİÇİMLENDİRME:\n"
        "1. [1b], [2a] gibi sayfa işaretlerini aynen koru.\n"
        "2. Hiçbir teknik detayı, şekil numarasını veya ismi atlama.\n"
        "3. Bölüm başlıklarını sadeleştir (NEV¡-İ EVVEL → BİRİNCİ BÖLÜM, ŞEKL-İ EVVEL → BİRİNCİ ŞEKİL, Fa§l → Bölüm/Kısım).\n"
        "4. SADECE çevrilmiş metni döndür. Açıklama, uyarı veya yorum ekleme.\n\n"
        f"### ÇEVRİLECEK METİN:\n{chunk_text}"
    )
    
    data = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2
        }
    }
    
    retries = 5
    backoff = 2
    for attempt in range(retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=60)
            if response.status_code == 200:
                result = response.json()
                translated_text = result['candidates'][0]['content']['parts'][0]['text']
                return translated_text
            elif response.status_code == 429:
                print(f"\n[429] Rate limit hit. Waiting {backoff} seconds (Attempt {attempt+1}/{retries})...")
                time.sleep(backoff)
                backoff *= 2
            elif response.status_code == 503:
                print(f"\n[503] Service unavailable. Waiting {backoff} seconds (Attempt {attempt+1}/{retries})...")
                time.sleep(backoff)
                backoff *= 2
            else:
                print(f"\nAPI Error {response.status_code}: {response.text}")
                time.sleep(backoff)
                backoff *= 2
        except Exception as e:
            print(f"\nRequest exception: {e}. Retrying in {backoff} seconds...")
            time.sleep(backoff)
            backoff *= 2
            
    raise RuntimeError(f"Failed to translate chunk after {retries} attempts.")

def main():
    try:
        api_key = load_api_key()
    except Exception as e:
        print(f"Error loading API Key: {e}")
        return
        
    print(f"Loaded API key successfully. Model: {MODEL_NAME}")
    
    if not os.path.exists(INPUT_PATH):
        print(f"Input file not found at {INPUT_PATH}")
        return

    # Read file (supports PDF and TXT)
    pages = []
    if INPUT_PATH.lower().endswith(".pdf"):
        print("Reading PDF input file...")
        try:
            import fitz
            doc = fitz.open(INPUT_PATH)
            for page in doc:
                pages.append(page.get_text())
            print(f"Total PDF pages loaded: {len(pages)}")
        except Exception as e:
            print(f"Error reading PDF file: {e}")
            return
    else:
        print("Reading TXT input file...")
        with open(INPUT_PATH, "r", encoding="utf-8") as f:
            content = f.read()
        pages = content.split("\f")
        print(f"Total pages: {len(pages)}")
    
    # Group pages into chunks of ~4000 characters
    chunks = []
    current_chunk = []
    current_length = 0
    
    for page in pages:
        current_chunk.append(page)
        current_length += len(page)
        if current_length >= 4000:
            chunks.append("\f".join(current_chunk))
            current_chunk = []
            current_length = 0
            
    if current_chunk:
        chunks.append("\f".join(current_chunk))
        
    total_chunks = len(chunks)
    print(f"Grouped pages into {total_chunks} chunks.")
    
    import sys
    dry_run = "--dry-run" in sys.argv
    if dry_run:
        print("Running in DRY-RUN mode. Only the first 3 chunks will be translated and output to console.")
        chunks = chunks[:3]
        total_chunks = len(chunks)

    # Load progress if exists
    progress = {}
    if os.path.exists(PROGRESS_PATH) and not dry_run:
        try:
            with open(PROGRESS_PATH, "r", encoding="utf-8") as f:
                progress = json.load(f)
            print(f"Loaded progress. {len(progress)} / {total_chunks} chunks already translated.")
        except Exception as e:
            print(f"Error reading progress file: {e}. Starting fresh.")
            
    # Translate chunks
    for i, chunk in enumerate(chunks):
        chunk_key = str(i)
        if chunk_key in progress:
            continue
            
        print(f"Translating chunk {i+1}/{total_chunks}... ({len(chunk)} chars)", end="", flush=True)
        try:
            translated = translate_chunk(api_key, chunk, i, total_chunks)
            progress[chunk_key] = translated
            if dry_run:
                print(" [OK]")
                print(f"\n--- DRY RUN TRANSLATED CHUNK {i+1} ---")
                print(translated[:1000] + "\n...")
                print("------------------------------------\n")
            else:
                # Save progress
                with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
                    json.dump(progress, f, indent=2, ensure_ascii=False)
                print(" [OK]")
                # Short sleep to prevent hitting rate limits aggressively
                time.sleep(1.0)
        except Exception as e:
            print(f"\nFatal error translating chunk {i+1}: {e}")
            if not dry_run:
                print("Progress saved. You can rerun the script to resume.")
            return

    if dry_run:
        print("Dry run translation complete! No files written.")
        return

    # Compile the final document
    print("All chunks translated. Compiling final document...")
    final_text = []
    for i in range(total_chunks):
        final_text.append(progress[str(i)])
        
    final_output = "\f".join(final_text)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(final_output)
        
    print(f"Translation complete! Saved to {OUTPUT_PATH}")
    
    # Clean up progress file
    if os.path.exists(PROGRESS_PATH):
        os.remove(PROGRESS_PATH)
        print("Cleaned up temporary progress file.")

if __name__ == "__main__":
    main()
