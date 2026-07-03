# Yapay Zeka Dil Çeviri Araçları

Bu havuz, tarihi fıkıh, bilim, mekanik ve tasavvuf eserlerinin (Arapça ve Osmanlıca) günümüz Türkçesine çevrilmesi ve sadeleştirilmesi için geliştirilmiş çeşitli yapay zeka (Gemini API & OpenRouter) tabanlı dil çeviri ve biçimlendirme araçlarını içermektedir.

## İçerik ve Araçlar

### 1. Çeviri ve Sadeleştirme Scriptleri

*   **`translate_umm.py`**
    *   **Açıklama:** İmam Şâfiî'nin fıkıh klasiği olan **"el-Ümm"** adlı eserinin Arapça OpenITI formatındaki metinlerini, Gemini API kullanarak akademik standartlara uygun şekilde akıcı Türkçe'ye çevirir. Metin içindeki sayfa numaraları, başlık ve paragraf işaretleri gibi OpenITI format etiketlerini korur.
*   **`translate_book.py`**
    *   **Açıklama:** El-Cezerî'nin mekanik aletlerini anlatan transkripsiyonlu Osmanlıca metinleri, günümüz Türkçesinde anlaşılır sade bir dile dönüştürür. Eski kelimeleri otomatik olarak modern karşılıklarıyla eşleştirir ve mekanik terimlerin doğru çevrilmesini sağlar.
*   **`translate_marifetname.py`**
    *   **Açıklama:** Erzurumlu İbrahim Hakkı'nın **"Marifetnâme"** adlı eserinin taranmış Türkçe PDF sayfalarını Gemini Vision kullanarak okur ve günümüz okuyucusu için akıcı ve sade bir Türkçeye uyarlar.
*   **`translate_pdf_vision.py`**
    *   **Açıklama:** Harezmî'nin ünlü matematik eseri **"Kitâbu'l-Cebr ve'l-Mukâbele"**'nin taranmış Arapça sayfalarını Gemini Vision (OpenRouter üzerinden) kullanarak doğrudan Türkçe'ye çevirir. Formülleri ve matematiksel yapıları aynen korur.
*   **`refine_translation.py`**
    *   **Açıklama:** Çevirisi yapılan cebir metinlerindeki anlatım bozukluklarını, devrik cümleleri ve OCR hatalarını düzeltmek için ikinci bir düzenleme (refinement) aşaması yürütür. Matematiksel terimlerin (mal, şey, kök vb.) anlam bütünlüğünü korur.

### 2. Doküman Biçimlendirme ve Yardımcı Araçlar

*   **`convert_to_docx.py`**
    *   **Açıklama:** Çevrilen düz metin (TXT) dosyalarını, markdown başlıklarını ve sayfa sonlarını (`\f`) algılayarak profesyonel Microsoft Word (.docx) belgelerine dönüştürür.
*   **`generate_docx.py`**
    *   **Açıklama:** "el-Ümm" tercüme çıktılarını, Arapça başlık eşleştirmeleri, şık bir kapak sayfası, özel sayfa numaraları ve dipnot yapısıyla Word (.docx) belgesine dönüştüren özel bir formattır.
*   **`markdown_to_text.py`**
    *   **Açıklama:** Belirtilen URL'den markdown veya HTML içeriğini çekip tüm etiketleri temizleyerek sade düz metin haline getiren genel amaçlı bir yardımcı araçtır.
*   **`cross_validator.py`**
    *   **Açıklama:** Yapılan çevirilerin bütünlüğünü ve kalitesini ölçmek amacıyla orijinal PDF, transkripsiyon dosyası ve çevrilmiş dosyayı karşılaştırarak otomatik bir doğrulama raporu (`cross_validation_report.md`) oluşturur.

---

## Kurulum ve Yapılandırma

Çeviri araçlarının çalışması için bir API anahtarına ihtiyaç vardır.

1.  **Bağımlılıkların Yüklenmesi:**
    ```bash
    pip install requests pymupdf python-docx beautifulsoup4 markdown
    ```

2.  **Çevre Değişkenleri:**
    Çeviri yapmak istediğiniz script ile aynı dizinde bir `.env` (veya `translation.env`) dosyası oluşturun ve API anahtarınızı ekleyin:
    ```env
    GEMINI_API_KEY=Kendi_Gemini_API_Anahtariniz
    OPENROUTER_API_KEY=Kendi_OpenRouter_API_Anahtariniz
    ```

## Kullanım

Her bir script komut satırından parametrelerle veya doğrudan çalıştırılabilir:

```bash
# el-Ümm Çevirisini Başlatma
python3 translate_umm.py

# Kitabü't-Tercüme-i Hiyel Çevirisini Başlatma
python3 translate_book.py

# PDF Formata Dönüştürme
python3 convert_to_docx.py
```

---

## Lisans

Bu proje **Creative Commons Attribution 4.0 International (CC BY 4.0)** lisansı ile korunmaktadır. Atıfta bulunulması (atıf şartıyla) ve kaynak gösterilmesi durumunda serbestçe kullanılabilir, paylaşılabilir ve değiştirilebilir.
