# MythosGraph Ingestion Error Matrix

> **به روزرسانی (Task 3.5، 2026-11-01):** پس از اصلاح جداسازی پاورقی Frazer PDF، شمار passageها 2756 است (PDF برابر 942). ارقام فعلی در `docs/pdf_footnote_fix.md`.

**آخرین اجرای محلی:** 2026-10-31 (Europe/Brussels)

**دامنه:** parserهای TEI XML، PDF و TXT، validator مشترک خروجی و sample review شش منبع canonical.

## 1. ماتریس خطا و edge case

| رفتار | TEI XML | PDF | TXT | validation مشترک |
|---|---|---|---|---|
| فایل مفقود | `test_ingest_theogony_rejects_missing_file` | `test_ingest_pdf_rejects_missing_file` | `test_ingest_theogony_txt_rejects_missing_file` | missing output با `FileNotFoundError` رد می شود |
| فایل خراب / encoding خراب | `test_ingest_theogony_rejects_malformed_xml` | `test_ingest_pdf_rejects_corrupt_file` | `test_ingest_theogony_txt_rejects_invalid_utf8` | malformed JSON با `test_load_passage_output_rejects_malformed_json` |
| extension نامعتبر | parser بر مبنای محتوای XML است؛ N/A | `test_ingest_pdf_rejects_wrong_extension` | `test_ingest_theogony_txt_rejects_wrong_extension` | N/A |
| source type اشتباه | `test_ingest_theogony_rejects_non_xml_source` | `test_ingest_pdf_rejects_non_pdf_source` | `test_ingest_theogony_txt_rejects_non_txt_source` | metadata ناسازگار با Document رد می شود |
| متن خالی | body خالی Passage نمی سازد؛ note-only line به note Passage تبدیل می شود و empty note رد می شود | blank page گزارش می شود و Passage خالی ساخته نمی شود | empty line range با خطا رد می شود | empty output و empty Passage رد می شوند |
| Unicode | Greek/Unicode در تست XML حفظ می شود | `café` در fixture PDF حفظ می شود | `café` و `naïve` حفظ می شوند | JSON با UTF-8 خوانده می شود |
| شناسه تکراری | duplicate marker با validator رد می شود | page locator از شماره فیزیکی ساخته می شود؛ duplicate سراسری در audit رد می شود | duplicate line range رد می شود | duplicate درون و بین خروجی ها رد می شود |
| ساختار مفقود | ساختار نامرتبط Passage تولید نمی کند | page-based؛ N/A | heading، next-work boundary و endnote مفقود رد می شوند | mapping باید تمام Sourceهای manifest را پوشش دهد |
| شکل JSON نامعتبر | N/A | N/A | N/A | non-list و non-object payload رد می شوند |
| hash ورودی تغییرکرده | audit نهایی | audit نهایی | audit نهایی | `test_audit_ingestion_outputs_rejects_source_hash_mismatch` |

## 2. نتیجه اجرای خودکار

- `ruff format --check .`: همه فایل ها format شده اند.
- `ruff check .`: بدون خطا.
- `pytest -q`: 55 تست موفق؛ 49 تست gate فاز 2 و 6 تست سیاست پاکسازی PDF؛ 7 هشدار deprecation از PyMuPDF/SWIG.
- `scripts/validate_ingestion.py`: 6 Source، 6 Document و 2665 Passage؛ صفر متن خالی و صفر ID تکراری.
- پوشش قالب: XML برابر 1695 Passage شامل 602 body و 1093 note؛ PDF برابر 851 و TXT برابر 119 Passage.

## 3. sample review واقعی

سیاست نمونه گیری deterministic است: اولین، میانی و آخرین body passage؛ و اولین footnote در صورت وجود. گزارش ignored در `data/processed/ingestion_sample_review.json` ذخیره می شود.

### نتیجه های سبز

- TXT Evelyn-White: اولین، میانی، آخرین line range و note 1601 با مرز درست Theogony.
- Perseus Theogony XML: lineهای ابتدا، میانه و پایان و اولین footnote با reference پایدار.
- Library و Epitome XML: sectionهای ابتدا، میانه و پایان و اولین footnote با canonical ID.
- Heumann PDF: نمونه میانی متن اصلی و footnote separation قابل خواندن است.

### محدودیت های مشاهده شده

- PDF آپولودور شامل جلد و صفحات انتهایی با OCR کم کیفیت است؛ صفحات یونانی نیز در خروجی page-level حضور دارند. این PDF نباید بدون quality filtering منبع اصلی semantic retrieval باشد.
- PDF هزیود علاوه بر شعر، title/copyright، introduction، glossary و study questions را نیز شامل می شود. section classification هنوز وجود ندارد.
- اولین footnote در بعضی PDFها می تواند license text یا OCR حاشیه ای باشد، نه scholarly note.
- متن و parent locator یادداشت های TEI ذخیره می شوند، اما attributeهایی مانند `resp`، `place` و `anchored` در schema فعلی Passage فیلد مستقل ندارند.
- line rangeهای Gutenberg عین منبع حفظ می شوند و overlap/gapهای ثبت شده در `PROJECT_STATUS.md` اصلاح حدسی نمی شوند.

## 4. تصمیم gate فاز 2

Taskهای 2.0 تا 2.5 کامل اند. noteهای TEI به Passageهای `section="footnotes"` با locator `<parent>:note:<N>` تبدیل شده اند؛ اجرای دوباره hashهای یکسان تولید کرده و audit و sample review سبز هستند. بنابراین gate فاز 2 در 2026-10-31 بسته است.

گام بعد Task 3.1 است: پاکسازی front/back matter و طبقه بندی زبان/کیفیت صفحات PDF، با حفظ citation و گزارش صریح موارد فیلترشده.
