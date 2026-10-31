# MythosGraph Ingestion Error Matrix

**آخرین اجرای محلی:** 2026-10-31 (Europe/Brussels)

**دامنه:** parserهای TEI XML، PDF و TXT، validator مشترک خروجی و sample review شش منبع canonical.

## 1. ماتریس خطا و edge case

| رفتار | TEI XML | PDF | TXT | validation مشترک |
|---|---|---|---|---|
| فایل مفقود | `test_ingest_theogony_rejects_missing_file` | `test_ingest_pdf_rejects_missing_file` | `test_ingest_theogony_txt_rejects_missing_file` | missing output با `FileNotFoundError` رد می شود |
| فایل خراب / encoding خراب | `test_ingest_theogony_rejects_malformed_xml` | `test_ingest_pdf_rejects_corrupt_file` | `test_ingest_theogony_txt_rejects_invalid_utf8` | malformed JSON با `test_load_passage_output_rejects_malformed_json` |
| extension نامعتبر | parser بر مبنای محتوای XML است؛ N/A | `test_ingest_pdf_rejects_wrong_extension` | `test_ingest_theogony_txt_rejects_wrong_extension` | N/A |
| source type اشتباه | `test_ingest_theogony_rejects_non_xml_source` | `test_ingest_pdf_rejects_non_pdf_source` | `test_ingest_theogony_txt_rejects_non_txt_source` | metadata ناسازگار با Document رد می شود |
| متن خالی | note-only line حذف می شود و Unicode line حفظ می شود | blank page گزارش می شود و Passage خالی ساخته نمی شود | empty line range با خطا رد می شود | empty output و empty Passage رد می شوند |
| Unicode | Greek/Unicode در تست XML حفظ می شود | `café` در fixture PDF حفظ می شود | `café` و `naïve` حفظ می شوند | JSON با UTF-8 خوانده می شود |
| شناسه تکراری | duplicate marker با validator رد می شود | page locator از شماره فیزیکی ساخته می شود؛ duplicate سراسری در audit رد می شود | duplicate line range رد می شود | duplicate درون و بین خروجی ها رد می شود |
| ساختار مفقود | ساختار نامرتبط Passage تولید نمی کند | page-based؛ N/A | heading، next-work boundary و endnote مفقود رد می شوند | mapping باید تمام Sourceهای manifest را پوشش دهد |
| شکل JSON نامعتبر | N/A | N/A | N/A | non-list و non-object payload رد می شوند |
| hash ورودی تغییرکرده | audit نهایی | audit نهایی | audit نهایی | `test_audit_ingestion_outputs_rejects_source_hash_mismatch` |

## 2. نتیجه اجرای خودکار

- `ruff format --check .`: همه فایل ها format شده اند.
- `ruff check .`: بدون خطا.
- `pytest -q`: 47 تست موفق؛ 7 هشدار deprecation از PyMuPDF/SWIG.
- `scripts/validate_ingestion.py`: 6 Source، 6 Document و 1572 Passage؛ صفر متن خالی و صفر ID تکراری.

## 3. sample review واقعی

سیاست نمونه گیری deterministic است: اولین، میانی و آخرین body passage؛ و اولین footnote در صورت وجود. گزارش ignored در `data/processed/ingestion_sample_review.json` ذخیره می شود.

### نتیجه های سبز

- TXT Evelyn-White: اولین، میانی، آخرین line range و note 1601 با مرز درست Theogony.
- Perseus Theogony XML: lineهای ابتدا، میانه و پایان با reference پایدار.
- Library و Epitome XML: sectionهای ابتدا، میانه و پایان با canonical ID.
- Heumann PDF: نمونه میانی متن اصلی و footnote separation قابل خواندن است.

### محدودیت های مشاهده شده

- PDF آپولودور شامل جلد و صفحات انتهایی با OCR کم کیفیت است؛ صفحات یونانی نیز در خروجی page-level حضور دارند. این PDF نباید بدون quality filtering منبع اصلی semantic retrieval باشد.
- PDF هزیود علاوه بر شعر، title/copyright، introduction، glossary و study questions را نیز شامل می شود. section classification هنوز وجود ندارد.
- اولین footnote در بعضی PDFها می تواند license text یا OCR حاشیه ای باشد، نه scholarly note.
- parserهای TEI فعلی elementهای `<note>` را از متن اصلی حذف می کنند، اما آن ها را به Passage جدا تبدیل نمی کنند. این مورد با خواسته Task 2.2 برای noteهای جدا منطبق نیست.
- line rangeهای Gutenberg عین منبع حفظ می شوند و overlap/gapهای ثبت شده در `PROJECT_STATUS.md` اصلاح حدسی نمی شوند.

## 4. تصمیم gate فاز 2

Task 2.5 از نظر error matrix، اجرای خودکار و sample review کامل است. با این حال فاز 2 هنوز بسته نیست، چون ذخیره جداگانه noteهای TEI یک شکاف صریح Task 2.2 است.

پیش از فاز 3 باید یکی از این دو تصمیم ثبت و اجرا شود:

1. noteهای TEI به Passageهای `section="footnotes"` تبدیل شوند؛ یا
2. با تصمیم معماری مستند، noteهای editorial عمداً خارج از corpus نگه داشته شوند و معیار Task 2.2 اصلاح شود.

پاکسازی front/back matter و تشخیص زبان/کیفیت صفحات PDF در دامنه فاز 3 قرار می گیرد، مگر اینکه پیش از آن به‌عنوان gate داده انتخاب شود.
