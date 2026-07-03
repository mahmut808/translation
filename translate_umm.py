import os
import re
import json
import time
import argparse
import requests
import threading
import concurrent.futures
import random

# Constants
ENV_PATH = "translation.env"
INPUT_PATH = "0204Shafici.Umm.Shamela0001655-ara1"
OUTPUT_PATH = "0204Shafici.Umm.Shamela0001655-ara1-TR.txt"
PROGRESS_PATH = "umm_translation_progress.json"
DEFAULT_MODEL = "gemini-3.1-flash-lite"

# Global rate limiter
rate_limiter = None

class RateLimiter:
    def __init__(self, rpm):
        self.rpm = rpm
        self.delay = 60.0 / rpm if rpm > 0 else 0.0
        self.last_request_time = 0.0
        self.lock = threading.Lock()

    def wait(self):
        if self.delay <= 0:
            return
        with self.lock:
            now = time.time()
            elapsed = now - self.last_request_time
            if elapsed < self.delay:
                sleep_time = self.delay - elapsed
                time.sleep(sleep_time)
            self.last_request_time = time.time()

def load_config():
    if not os.path.exists(ENV_PATH):
        raise FileNotFoundError(f"Could not find configuration file at {ENV_PATH}")
    config = {
        "GEMINI_API_KEY": None,
        "GEMINI_MODEL": DEFAULT_MODEL,
        "MAX_RPM": 14,       # Default safe limit (14 RPM)
        "NUM_THREADS": 10    # Default number of threads
    }
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip()
                if key in ["MAX_RPM", "NUM_THREADS"]:
                    try:
                        config[key] = int(val)
                    except ValueError:
                        pass
                else:
                    config[key] = val
    if not config["GEMINI_API_KEY"]:
        raise ValueError("GEMINI_API_KEY not found in translation.env file.")
    return config

def translate_chunk(api_key, model_name, chunk_text, page_num):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    
    prompt = (
        "Sen Arapça ve İslam Hukuku (Fıkıh) konusunda uzman bir çevirmensin. "
        "Görevin, aşağıda verilen İmam Şafii'nin 'el-Ümm' adlı eserine ait OpenITI formatındaki Arapça metni "
        "akıcı, doğru, akademik ve anlaşılır bir Türkçe'ye çevirmektir.\n\n"
        "### ÖNEMLİ BİÇİMLENDİRME KURALLARI:\n"
        "1. Metin OpenITI formatındadır. Satır başlarındaki özel işaretleri KESİNLİKLE KORUMALISIN:\n"
        "   - Sayfa numaraları (örn: `# PageVxxPxxx`) satır başında aynen kalmalıdır.\n"
        "   - Paragraf başlarındaki `# ` işareti satır başında aynen kalmalıdır.\n"
        "   - Satır devamlarındaki `~~` işareti satır başında aynen kalmalıdır.\n"
        "   - Başlık ve bölüm adlarındaki `### | ` işareti aynen kalmalıdır (örn: `### | [Kitabü't-Taharet]` şeklinde çevrilmelidir).\n"
        "   - Metin içindeki `msXXXX` (örn: `ms3956`) şeklindeki el yazması sayfa numarası işaretçileri oldukları yerde aynen korunmalıdır.\n"
        "2. Ayet ve Hadislerin çevirisinde azami özen göster. Ayetler veya özel ibareler süslü parantez `{...}` veya köşeli parantez `[...]` içindeyse, parantezleri ve yapıyı aynen koru.\n"
        "3. Şafiî mezhebinin fıkıh terimlerini doğru Türkçe karşılıklarıyla aktar (örn: 'taharet', 'abdest', 'gusül', 'namaz' vb.).\n"
        "4. SADECE çevrilmiş metni döndür. Herhangi bir açıklama, not, önsöz veya giriş/çıkış cümlesi ekleme.\n\n"
        f"### ÇEVRİLECEK METİN:\n{chunk_text}"
    )
    
    data = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1
        },
        "safetySettings": [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
        ]
    }
    
    retries = 15
    backoff = 2
    for attempt in range(retries):
        try:
            if rate_limiter:
                rate_limiter.wait()
            response = requests.post(url, headers=headers, json=data, timeout=90)
            if response.status_code == 200:
                result = response.json()
                if 'candidates' not in result or not result['candidates']:
                    raise RuntimeError(f"No candidates returned (possible safety block). Details: {result}")
                candidate = result['candidates'][0]
                if 'content' not in candidate or 'parts' not in candidate['content']:
                    raise RuntimeError(f"Candidate content missing. Details: {result}")
                translated_text = candidate['content']['parts'][0]['text']
                return translated_text.strip()
            elif response.status_code == 429:
                sleep_time = min(backoff + random.uniform(0.5, 2.0), 30.0)
                print(f"\n[429] Rate limit hit. Details: {response.text}")
                print(f"Waiting {sleep_time:.2f} seconds (Attempt {attempt+1}/{retries})...")
                time.sleep(sleep_time)
                backoff = min(backoff * 2, 30.0)
            elif response.status_code == 503:
                sleep_time = min(backoff + random.uniform(0.5, 2.0), 30.0)
                print(f"\n[503] Service unavailable. Waiting {sleep_time:.2f} seconds (Attempt {attempt+1}/{retries})...")
                time.sleep(sleep_time)
                backoff = min(backoff * 2, 30.0)
            else:
                print(f"\nAPI Error {response.status_code}: {response.text}")
                sleep_time = min(backoff + random.uniform(0.5, 2.0), 30.0)
                time.sleep(sleep_time)
                backoff = min(backoff * 2, 30.0)
        except Exception as e:
            sleep_time = min(backoff + random.uniform(0.5, 2.0), 30.0)
            print(f"\nRequest exception on Page {page_num}: {e}. Retrying in {sleep_time:.2f} seconds...")
            time.sleep(sleep_time)
            backoff = min(backoff * 2, 30.0)
            
    raise RuntimeError(f"Failed to translate page {page_num} after {retries} attempts.")

def main():
    parser = argparse.ArgumentParser(description="Translate el-Ümm to Turkish using Gemini API.")
    parser.add_argument("--pages", type=int, default=None, help="Number of pages to translate (for dry run).")
    parser.add_argument("--model", type=str, default=None, help="Gemini model name to use.")
    parser.add_argument("--dry-run", action="store_true", help="Print translated pages to stdout instead of file.")
    args = parser.parse_args()

    try:
        config = load_config()
        api_key = config["GEMINI_API_KEY"]
        model_name = args.model if args.model is not None else config["GEMINI_MODEL"]
        max_rpm = config["MAX_RPM"]
        num_threads = config["NUM_THREADS"]
    except Exception as e:
        print(f"Error loading configuration: {e}")
        return
        
    global rate_limiter
    rate_limiter = RateLimiter(max_rpm)
    print(f"Loaded translation configuration successfully.")
    print(f"Model: {model_name} | Max RPM: {max_rpm} | Threads: {num_threads}")
    
    if not os.path.exists(INPUT_PATH):
        print(f"Input file not found at {INPUT_PATH}")
        return

    print("Parsing input file by OpenITI page markers...")
    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Split metadata header
    header_marker = "#META#Header#End#"
    header_idx = content.find(header_marker)
    if header_idx != -1:
        header = content[:header_idx + len(header_marker)]
        body = content[header_idx + len(header_marker):]
    else:
        header = ""
        body = content

    # Find page markers and split pages
    # A page starts with `# PageV`
    page_splits = re.split(r'(?=# PageV)', body)
    
    pages = []
    # Clean up empty splits
    for p in page_splits:
        p_strip = p.strip()
        if p_strip:
            pages.append(p_strip)
            
    total_pages = len(pages)
    print(f"Detected metadata header and {total_pages} pages.")

    # Limit pages if specified
    if args.pages is not None:
        print(f"Limiting translation to first {args.pages} pages.")
        pages = pages[:args.pages]
        total_pages = len(pages)

    # Load progress
    progress = {}
    if os.path.exists(PROGRESS_PATH) and not args.dry_run:
        try:
            with open(PROGRESS_PATH, "r", encoding="utf-8") as f:
                progress = json.load(f)
            print(f"Loaded progress. {len(progress)} / {total_pages} pages already translated.")
        except Exception as e:
            print(f"Error reading progress file: {e}. Starting fresh.")

    # Translate pages in parallel
    progress_lock = threading.Lock()
    completed_buffer = {}
    
    # Find the first missing page index to ensure sequential writing starts correctly
    next_to_write = 0
    while str(next_to_write) in progress:
        next_to_write += 1
    
    pages_to_translate = []
    for i, page in enumerate(pages):
        page_key = str(i)
        if page_key not in progress:
            pages_to_translate.append((i, page))
            
    if pages_to_translate:
        limiter_str = f"Rate limiter active: {max_rpm} RPM" if max_rpm > 0 else "Rate limiter disabled"
        print(f"Starting parallel translation of {len(pages_to_translate)} pages with {num_threads} threads ({limiter_str})...")
        
        def worker(idx, page_content):
            nonlocal next_to_write
            try:
                translated = translate_chunk(api_key, model_name, page_content, idx+1)
                print(f" [FINISHED] Page {idx+1} translated, buffering...")
                
                with progress_lock:
                    completed_buffer[idx] = translated
                    
                    while (next_to_write in completed_buffer) or (str(next_to_write) in progress):
                        if str(next_to_write) in progress:
                            next_to_write += 1
                            continue
                        txt = completed_buffer.pop(next_to_write)
                        progress[str(next_to_write)] = txt
                        if args.dry_run:
                            print(f" [DRY RUN OK] Page {next_to_write+1} translated successfully.")
                        else:
                            # Sort progress by key numerically to maintain order in JSON file
                            sorted_progress = {k: progress[k] for k in sorted(progress.keys(), key=int)}
                            with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
                                json.dump(sorted_progress, f, indent=2, ensure_ascii=False)
                            print(f" [OK] Page {next_to_write+1} translated successfully.")
                        next_to_write += 1
            except Exception as e:
                print(f"\n[ERROR] Page {idx+1} failed: {e}")
                raise e

        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = {executor.submit(worker, idx, page): idx for idx, page in pages_to_translate}
            for future in concurrent.futures.as_completed(futures):
                idx = futures[future]
                try:
                    future.result()
                except Exception as e:
                    print(f"Stopping translation due to fatal error on Page {idx+1}: {e}")
                    raise e

    if args.dry_run:
        print("Dry run completed. No files written.")
        return

    # Compile the final document
    print("All pages translated. Compiling final document...")
    final_body_parts = []
    for i in range(total_pages):
        final_body_parts.append(progress[str(i)])
        
    final_body = "\n\n".join(final_body_parts)
    
    # Save output
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        if header:
            f.write(header + "\n\n")
        f.write(final_body)
        
    print(f"Translation complete! Saved to {OUTPUT_PATH}")
    
    # Clean up progress file
    if os.path.exists(PROGRESS_PATH) and args.pages is None:
        os.remove(PROGRESS_PATH)
        print("Cleaned up temporary progress file.")

if __name__ == "__main__":
    main()
