# MythosGraph - گزارش وضعیت و نقطه تحویل

**آخرین ممیزی:** 2026-10-31 (Europe/Brussels)

**مخزن واقعی بررسی شده:** `/Users/sajjad/MyProjects/mythosgraph`

**شاخه:** `main`

**Implementation checkpoint:** `542a781` - `feat: preserve TEI notes as passages`

**Remote baseline:** `423baf0` - `origin/main` هنگام ممیزی

**Active task:** Phase 2 complete; next task is Phase 3.1 text cleanup and content classification

**قاعده این سند:** فقط شواهدی که از فایل های محلی، Git یا اجرای مستقیم فرمان ها به دست آمده اند «تأییدشده» محسوب می شوند.

## 1. راهنمای برچسب های وضعیت

- **تأییدشده - مخزن:** فایل، خروجی یا رفتار در مخزن محلی دیده یا دوباره اجرا شده است.
- **تأییدشده - سند مرجع:** مطلب در یکی از سه PDF مبنای پروژه دیده و همه صفحات آن PDF نیز بصری بررسی شده است، اما لزوما در کد پیاده نشده است.
- **گزارش قبلی:** در گفت وگوی قبلی یا یک فایل گزارش شده، ولی در ممیزی فعلی مستقلا اثبات نشده است.
- **تأییدنشده / برنامه:** تصمیم باز، کار آینده یا ادعایی است که هنوز معیار پذیرش آن اجرا نشده است.

## 2. خلاصه اجرایی

MythosGraph اکنون یک مخزن Python 3.12 با ساختار اولیه، Ruff، pytest و CI دارد. شش فایل منبع محلی در سه قالب TXT، TEI XML و PDF ثبت شده اند. قرارداد schema نسخه `1.0` برای `Source`، `Document` و `Passage` پیاده شده و manifest مرجع canonical source ID است. سه منبع TEI XML تعداد 1695 passage شامل 602 متن اصلی و 1093 یادداشت، دو PDF تعداد 851 passage و TXT هدفمند Theogony تعداد 119 passage تولید می کنند؛ در مجموع 2665 passage محلی schema v1.0 وجود دارد.

Task 2.0 تکمیل، محلی تأیید و در checkpoint `6d104f6` ثبت شده است: source IDها با `data/sources.json` منطبق اند، هر passage ده فیلد استاندارد دارد و سه ingestor تست مستقیم دارند. provenance فاز 1 نیز برای توسعه محلی بسته شده است: URL دقیق، تاریخ دریافت با basis مشخص، upstream revision/fingerprint، hash و سیاست بازنشر هر شش منبع ثبت و validate شده اند. موارد حقوقی حل نشده صریحا محدود باقی مانده اند و به عنوان مجوز قطعی معرفی نمی شوند.

تمام Taskهای 2.0 تا 2.5 تکمیل شده اند. validator مشترک hash هر فایل خام، Source manifest، Document مشتق شده و تمام Passageهای شش خروجی را در یک زنجیره بررسی می کند. audit واقعی 6 Source، 6 Document و 2665 Passage را بدون متن خالی یا ID تکراری تأیید کرده است. error matrix با 49 تست و sample review deterministic برای هر شش خروجی ثبت شده است. عنصرهای `<note>` در سه منبع TEI از body جدا و به Passageهای `section="footnotes"` با locator پایدار تبدیل می شوند. فایل های خام و پردازش شده طبق `.gitignore` در Git نگهداری نمی شوند. معیار خروج فاز 2 برآورده شده و فاز در 2026-10-31 بسته است.

## 3. وضعیت Git و مرز وضعیت تأییدشده

### وضعیت commit شده

تاریخچه محلی نشان می دهد این موارد تا `HEAD` ثبت شده اند:

- راه اندازی اولیه مخزن و README.
- محیط Python 3.12 و `uv`.
- ساختار پوشه های اصلی.
- Ruff، pytest و GitHub Actions CI.
- تابع عمومی پاکسازی XML در `src/mythosgraph/processing/xml_extractor.py`.
- fixture و تست های پاکسازی XML.
- تعریف دامنه MVP در `docs/mvp_scope.md`.
- manifest شش منبع، گزارش review و کنترل کیفیت منابع.
- schema نسخه `1.0`، سه TEI ingestor و تست های canonical ID/validation.
- dependencyهای فعلی و lockfile در checkpoint `6d104f6`.
- PDF page extractor و ingestor با body/footnote Passageهای جدا.
- runner محلی `scripts/ingest_pdf.py` و تست های blank page، Unicode، page numbering، canonical ID و PDF خراب.
- TXT ingestor هدفمند Theogony با line range/endnote، runner محلی و تست های UTF-8، duplicate، boundary و parser errors.
- validator مشترک Source/Document/Passage، audit runner شش خروجی و گزارش deterministic.
- error matrix سه parser، sample-review generator و گزارش محدودیت های واقعی خروجی.

### وضعیت پس از checkpoint

checkpoint اصلی با این مرز ساخته شد:

- **Commit:** `6d104f6` شامل کد، manifest، تست ها، گزارش های منبع، `pyproject.toml` و `uv.lock` است.
- **Handoff:** `PROJECT_STATUS.md` و `PROJECT_ROADMAP.md` در commit `1bfb04b` ثبت شده اند.
- **PDF checkpoints:** `54c5a76` برای canonical Passageها، `1804f38` برای runner، `16a8b3a` برای edge tests و `d885841` برای پاورقی PDF اسکن شده.
- **TXT checkpoint:** `7012369` شامل parser، runner، پنج تست unit و یک تست integration فایل واقعی است.
- **Validation checkpoint:** `7e702c5` شامل validator سخت گیرانه، audit شش منبع و تست های metadata/hash/empty output است.
- **Error-matrix checkpoint:** `d5d372a` شامل malformed/missing/empty/Unicode/duplicate tests و sample review است.
- **TEI-note checkpoint:** `542a781` شامل استخراج noteهای TEI، Passageهای جدا، تست linkage/Unicode/empty note و countهای واقعی جدید است.
- **Ignored:** فایل `.env`، همه فایل های `data/raw/`، همه خروجی های `data/processed/`، cacheها و `.DS_Store`.
- **Remote:** شاخه محلی پس از checkpoint از `origin/main` جلوتر است؛ push و CI راه دور انجام نشده اند.

نتیجه: کد ingestion دیگر فقط در working tree نیست، اما هنوز در `origin/main` وجود ندارد و CI راه دور آن را بررسی نکرده است. فایل های ignored همچنان باید جداگانه و امن نگهداری شوند.

## 4. معماری و فایل های موجود

```text
mythosgraph/
├── README.md                         # معرفی کلی؛ وضعیت درج شده در آن قدیمی است
├── PROJECT_STATUS.md                 # همین گزارش handoff
├── PROJECT_ROADMAP.md                # تعریف پروژه، فازها و workflow عامل های کدنویسی
├── pyproject.toml                    # Python 3.12، PyMuPDF، dotenv، Ruff، pytest
├── uv.lock
├── .github/workflows/ci.yml          # lint، format check و pytest روی main/PR
├── data/
│   ├── sources.json                  # manifest شش منبع؛ tracked
│   ├── raw/{pdf,txt,xml}/             # فایل های منبع؛ ignored
│   ├── processed/                    # شش JSON passage و چهار گزارش ingestion؛ ignored
│   └── chunks/                       # فقط placeholder
├── docs/
│   ├── ingestion_error_matrix.md      # پوشش خطاها، sample review و gate فاز 2؛ tracked
│   ├── mvp_scope.md                  # دامنه MVP؛ tracked
│   ├── source_review.md              # provenance و بررسی مقدماتی مجوز؛ tracked
│   └── source_quality_report.md       # کنترل فنی مقدماتی منابع؛ tracked
├── scripts/
│   ├── ingest_library.py             # اجرای تک منبع Library؛ tracked
│   ├── ingest_tei.py                 # اجرای سه منبع TEI؛ tracked
│   ├── ingest_pdf.py                 # اجرای دو منبع PDF و گزارش quality؛ tracked
│   ├── ingest_txt.py                 # اجرای Theogony از مجموعه TXT و گزارش؛ tracked
│   ├── review_ingestion_samples.py   # نمونه های deterministic هر خروجی؛ tracked
│   ├── validate_ingestion.py         # audit مشترک Source/Document/Passage؛ tracked
│   └── validate_sources.py           # validation provenance و hash فایل های محلی
├── src/mythosgraph/
│   ├── processing/xml_extractor.py   # جداسازی note و نرمال سازی فاصله ها؛ tracked
│   ├── ingestion/schema.py           # Source/Document/Passage schema v1.0؛ tracked
│   ├── ingestion/tei_ingestor.py     # Library/Epitome/Theogony؛ tracked
│   ├── ingestion/pdf_ingestor.py     # extraction صفحه، footnote و canonical Passage؛ tracked
│   ├── ingestion/review.py           # انتخاب first/middle/last/footnote sample؛ tracked
│   ├── ingestion/txt_ingestor.py     # Theogony line range/endnote ingestion؛ tracked
│   ├── ingestion/validation.py       # audit شش خروجی canonical؛ tracked
│   └── {embeddings,evaluation,extraction,graph,retrieval}/
│                                      # فعلا فقط placeholder
└── tests/
    ├── fixtures/theogony_sample.xml
    ├── test_basic.py
    ├── test_ingestion_schema.py
    ├── test_pdf_ingestor.py
    ├── test_txt_ingestor.py
    ├── test_ingestion_validation.py
    ├── test_ingestion_review.py
    └── test_xml_extractor.py
```

### جریان داده ای که واقعا وجود دارد

```text
data/sources.json -> canonical Source
        |
        v
Document(schema_version, document_id, source_id, type, language, hash)
        |
        v
سه TEI XML -> body clean_text() + note extraction -> سه ingestor
دو PDF -> page/header/footer/footnote extraction -> PDF ingestor
یک TXT collection -> Theogony boundary/line range/endnote -> TXT ingestor
        |
        v
Passage(schema_version, passage_id, document_id, source_id,
        source_type, language, reference, section, page, text)
        |
        v
شش فایل JSON schema v1.0 + گزارش های محلی PDF/TXT
        |
        v
Source hash -> Document metadata -> Passage/output audit report
```

### اجزایی که فقط طراحی شده اند و هنوز وجود ندارند

- ذخیره مستقل رکوردهای `Document`؛ offsets/ranges دقیق citation و metadata کامل editorial noteها.
- chunking و metadata قابل ردیابی.
- embedding و Qdrant.
- استخراج موجودیت/ادعا با LLM.
- entity resolution و validation.
- Neo4j و graph import.
- Vector RAG، Graph RAG و Hybrid RAG.
- FastAPI، رابط React و نمایش Cytoscape.js.
- benchmark و گزارش مقایسه سه روش.

## 5. کارهای انجام شده و شواهد

| حوزه | نتیجه | وضعیت و شاهد |
|---|---|---|
| مخزن و محیط | مخزن Git روی `main`، Python 3.12، `uv` و ساختار package موجود است | تأییدشده - مخزن |
| کیفیت کد | Ruff و pytest در پروژه تنظیم شده اند؛ CI نیز در `.github/workflows/ci.yml` تعریف شده است | تأییدشده - مخزن |
| دامنه MVP | روابط خانوادگی خدایان و قهرمانان، با 12 موجودیت نمونه و چهار پرسش هدف | تأییدشده - مخزن |
| گردآوری منابع | 1 TXT، 3 XML و 2 PDF محلی وجود دارد | تأییدشده - مخزن |
| manifest | شش رکورد schema v1.0 با URL، acquisition basis، upstream revision/fingerprint، SHA-256 و سیاست بازنشر وجود دارد | تأییدشده - مخزن و validator |
| integrity منابع | SHA-256 هر شش فایل محلی با manifest برابر است | تأییدشده - اجرای 2026-10-31 |
| upstream integrity | TXT و سه XML byte-for-byte با upstream رسمی برابرند؛ هر دو PDF با MD5/SHA-1 آرشیو برابرند | تأییدشده - اجرای 2026-10-31 |
| کنترل کیفیت مقدماتی | TXT خوانا، XMLها parseable و هر دو PDF دارای text layer گزارش شده اند | گزارش در مخزن؛ hashها دوباره تأیید شدند، اما تمام جزئیات محتوایی دوباره سنجیده نشدند |
| پاکسازی XML | `note`های ویرایشی از body جدا می شوند؛ tail و فاصله ها حفظ/نرمال می شوند | تأییدشده - کد و تست |
| schema v1.0 | مدل های `Source`، `Document` و `Passage`، loader و validator manifest/output وجود دارد | تأییدشده - کد و تست |
| canonical IDs | `passage_id` و `document_id` از source ID رسمی manifest ساخته می شوند | تأییدشده - اجرای 2026-10-31 |
| TEI ingestion | توابع جدا برای Library، Epitome و Theogony وجود دارد؛ noteها با locator `<parent>:note:<N>` و `section="footnotes"` ذخیره می شوند | تأییدشده - مخزن، تست و اجرای 2026-10-31 |
| PDF ingestion | استخراج صفحه، حذف header/footer، جداسازی پاورقی و تبدیل canonical برای هر دو PDF وجود دارد | تأییدشده - کد، تست و اجرای 2026-10-31 |
| خروجی Hesiod PDF | 50 body + 19 footnote passage؛ صفحات خالی 2 و 4؛ صفحه 51 فقط header/footer | تأییدشده - اجرای 2026-10-31 |
| خروجی Apollodorus PDF | 459 body + 323 footnote passage؛ 13 صفحه بدون text layer مطابق گزارش quality | تأییدشده - اجرای 2026-10-31 |
| TXT ingestion | فقط Theogony از collection استخراج می شود؛ اثر بعدی و Gutenberg license وارد passageها نمی شوند | تأییدشده - کد، تست و اجرای 2026-10-31 |
| خروجی Evelyn-White TXT | 88 line-range passage + 31 endnote؛ 119 ID یکتا و بدون متن خالی | تأییدشده - اجرای 2026-10-31 |
| validation مشترک | 6 Source، 6 Document و 2665 Passage؛ صفر duplicate و صفر empty text | تأییدشده - تست و اجرای 2026-10-31 |
| پوشش قالب audit | XML: 1695، PDF: 851، TXT: 119 Passage | تأییدشده - `ingestion_validation_report.json` |
| error matrix | missing/corrupt/encoding/type/empty/Unicode/duplicate/shape/hash و note linkage برای سه parser و audit | تأییدشده - 49 تست و سند matrix |
| sample review | first/middle/last و اولین footnote برای هر شش خروجی ثبت شد | تأییدشده - `ingestion_sample_review.json` |
| خروجی Library | 209 body + 824 note = 1033 passage | تأییدشده - اجرای 2026-10-31 |
| خروجی Epitome | 177 body + 237 note = 414 passage | تأییدشده - اجرای 2026-10-31 |
| خروجی Theogony | 216 body + 32 note = 248 passage | تأییدشده - اجرای 2026-10-31 |
| بازتولیدپذیری خروجی | hash هر سه JSON schema v1.0 قبل و بعد از اجرای دوباره یکسان ماند | تأییدشده - اجرای 2026-10-31 |
| یکپارچگی JSON | 2665 شناسه canonical و یکتا، بدون متن خالی یا section مفقود | تأییدشده - اجرای 2026-10-31 |
| markerهای Theogony | `929a`، `929e`، `929j`، `929o` و `929t` به صورت string حفظ شدند | تأییدشده - اجرای 2026-10-31 |

## 6. نتایج اجرای اعتبارسنجی

فرمان های زیر در 2026-10-31 روی مخزن واقعی اجرا شدند:

```text
uv run ruff format --check .  -> 29 files already formatted
uv run ruff check .           -> All checks passed
uv run pytest -q              -> 49 passed, 7 PyMuPDF/SWIG deprecation warnings
uv run python scripts/validate_sources.py
  -> 6 source records and local files validated
uv run python scripts/ingest_tei.py
  apollodorus_library.json: 1033 passages (209 body, 824 footnotes)
  apollodorus_epitome.json: 414 passages (177 body, 237 footnotes)
  hesiod_theogony.json: 248 passages (216 body, 32 footnotes)
uv run python scripts/ingest_pdf.py
  hesiod_theogony_heumann_2021_pdf: 69 passages, 53 pages, 2 blank pages
  pseudo_apollodorus_library_frazer_1921_vol1_pdf: 782 passages, 472 pages, 13 blank pages
uv run python scripts/ingest_txt.py
  hesiod_evelyn_white_1914: 119 passages (88 body, 31 footnotes)
uv run python scripts/validate_ingestion.py
  -> 6 sources, 6 documents, 2665 passages validated
uv run python scripts/review_ingestion_samples.py
  -> first/middle/last و first footnote برای 6 خروجی
```

hash خروجی های فعلی:

```text
apollodorus_epitome.json  6fe5566c30e529cc4f615d89b8c6c4d3439372bddfee9cb83bf5aa36c5d8b26c
apollodorus_library.json  bcc0b1680761e45f2f5de7033e22b10118d59a5507adbea29f3f80e084b19fad
hesiod_theogony.json      fa174eeccd165cf8428afc0ec80ee6a724683303022c02acaee697af314243c3
hesiod_theogony_heumann_2021_pdf.json                    c5921c5bbad22e0317eb9a707e138d89c0011da523577d88be011519c3f7d1f2
pseudo_apollodorus_library_frazer_1921_vol1_pdf.json      a4de5e36de945fae76c063df28090dc6864a8fa17c4ddf04ae81c48ac3901151
pdf_ingestion_report.json                                2ebf2c18d126d0d50558dcb82d14f4f882aec4c0959e5f89ac07d04715f92700
hesiod_evelyn_white_1914.json                            c719adc646593fa2bf8a466da51962f6c760e305652bf81ef9d78111d4743537
txt_ingestion_report.json                                27b050b05ae8b6ba61bb43fea5bac7e9acdad8e0c759c3032ced8f66e9b06706
ingestion_validation_report.json                         18bdb645b841a157650157bced186205cfe5c3a545f29ada90204304fdc43a19
ingestion_sample_review.json                             105b4f079cd0b10f26804f8d2a31c5ec6608b776af3d7474924de62818aa16ea
```

چهل ونه تست اکنون canonical ID، provenance، schema مشترک، malformed/missing input، encoding، Unicode، empty text، duplicate، output shape، hash mismatch و note linkage را پوشش می دهند. نمونه های ابتدا/میانه/انتهای هر خروجی و اولین footnote هر شش منبع دستی مرور و در گزارش deterministic ثبت شدند. محدوده تأیید همچنان مهم است: صحت معنایی همه 2665 passage، completeness نسخه ها و range دقیق citationها به طور کامل اثبات نشده است.

## 7. وضعیت منابع و مجوزها

| منبع | فایل محلی | وضعیت فعلی |
|---|---|---|
| Hesiod / Evelyn-White 1914 | TXT | فایل رسمی دقیق تأیید شد؛ پردازش محلی مجاز فرض می شود، بازنشر عمومی منتظر بررسی jurisdiction و شرایط Gutenberg است |
| Hesiod / Evelyn-White 1914 | Perseus TEI XML | فایل pinned تأیید شد؛ CC BY-SA 4.0 از پیش فرض repository، با بررسی استثنای احتمالی فایل قبل از انتشار |
| Pseudo-Apollodorus / Frazer 1921, Library | Perseus TEI XML | فایل pinned تأیید شد؛ CC BY-SA 4.0 در header XML اعلام شده است |
| Pseudo-Apollodorus / Frazer 1921, Epitome | Perseus TEI XML | فایل pinned تأیید شد؛ CC BY-SA 4.0 در header XML اعلام شده است |
| Pseudo-Apollodorus / Frazer 1921, Vol. I | scanned PDF | fingerprint آرشیو تأیید شد؛ فقط پردازش محلی، بازنشر عمومی به دلیل حقوق نسخه دیجیتال `unverified` است |
| Hesiod / Heumann 2021 | PDF | fingerprint آرشیو تأیید شد؛ فقط استفاده غیرتجاری مقدماتی، اختیار اعطاکننده مجوز هنوز تأیید نشده است |

تا روشن شدن حقوق بازنشر، فایل های خام و متن های مشتق شده نباید وارد repository عمومی شوند. TXT و XMLهای هم ترجمه منابع مستقل برای corroboration نیستند: Evelyn-White TXT/XML یک ترجمه اند و Frazer XML/PDF نیز هم پوشانی نسخه ای دارند.

## 8. ریسک ها، ناسازگاری ها و موارد باز

### ریسک های اصلی

1. **provenance سطح passage هنوز کامل نیست:** schema v1.0 شناسه، نوع، زبان، section و page را دارد، اما رکورد مستقل Document و offsets/ranges هنوز به خروجی پایدار نوشته نمی شوند.
2. **پوشش محتوایی محدود:** تست ها قرارداد و رفتار نمونه را می سنجند، نه صحت معنایی و completeness همه passageها.
3. **تشخیص پاورقی heuristic است:** خط افقی در Hesiod و اندازه فونت/ناحیه صفحه در Apollodorus استفاده می شود؛ editionهای PDF دیگر نیاز به fixture و review جدا دارند.
4. **line rangeهای TXT عین منبع اند:** منبع Gutenberg rangeهای هم پوشان مانند `333-336`/`334-345` و یک gap در خط `992` دارد. parser آن ها را اصلاح حدسی نمی کند؛ completeness edition باید جدا بررسی شود.
5. **metadata یادداشت های TEI محدود است:** متن و پیوند parent ذخیره می شوند، اما attributeهایی مانند `resp`، `place` و `anchored` در schema فعلی Passage فیلد مستقل ندارند.
6. **sample review PDF کیفیت یکنواخت ندارد:** Apollodorus PDF صفحات یونانی و OCR ضعیف front/back دارد؛ Heumann PDF نیز front/back matter را همراه شعر ingest می کند. filtering معنایی در فاز 3 لازم است.

### ریسک های مهم

- `Theogony line N` فعلا ممکن است marker آغاز یک بلوک باشد، نه یک خط منفرد؛ range دقیق citation تأیید نشده است.
- گزارش quality برای Epitome نمونه مشکل فاصله گذاری مانند `territoryheld` را ثبت کرده است.
- noteهای ویرایشی جدا ذخیره می شوند، اما metadata کامل TEI آن ها هنوز مدل نشده است.
- completeness متن ها و تطبیق editionهای هم پوشان هنوز بررسی نشده است.
- صفحات بدون text layer فعلا report می شوند و OCR انجام نمی شود؛ اگر متن همان صفحات برای MVP لازم شود task OCR جدا لازم است.
- فایل `LICENSE` وجود ندارد؛ task 0.1 سند roadmap به طور کامل بسته نشده است.
- `scripts/ingest_library.py` و `scripts/ingest_tei.py` مقداری هم پوشانی اجرایی دارند.
- CI فعلی فقط commitهای موجود در remote را می سنجد؛ working tree فعلی در CI اجرا نشده است.

### تأییدنشده

- صحت معنایی همه 2665 passage.
- کامل بودن section/line coverage نسبت به edition اصلی.
- مجوز نهایی انتشار فایل های خام یا dataset مشتق شده.
- کارایی و مصرف حافظه Qdrant، Neo4j، embedding یا مدل محلی روی M1/8GB.
- هر ادعایی درباره برتری Hybrid RAG؛ این فقط فرضیه ارزیابی است.

## 9. نقطه دقیق ادامه کار

**فاز 2 در checkpoint `542a781` کامل و با audit نهایی تأیید شده است. گام بعدی: Task 3.1، پاکسازی متن و طبقه بندی محتوای PDF.**

دامنه task بعدی:

1. برای body، front matter، back matter، زبان و کیفیت OCR یک طبقه بندی صریح تعریف کنیم.
2. header/footer و line breakهای مزاحم را بدون از دست دادن page/reference پاکسازی کنیم.
3. درباره نگه داشتن یا کنار گذاشتن صفحات یونانی، OCR ضعیف و محتوای آموزشی PDF تصمیم مستند بگیریم.
4. count، نمونه قبل/بعد و موارد فیلترشده را گزارش کنیم؛ حذف خاموش داده مجاز نباشد.

**معیار خروج:** هر متن نگه داشته شده source/passage/page قابل ردیابی داشته باشد؛ موارد حذف یا طبقه بندی شده گزارش شوند؛ نمونه های قبل/بعد و تست ها سبز باشند. chunking فاز 3.2 و embedding هنوز خارج از محدوده این task هستند.

## 10. پروتکل به روزرسانی این سند

در پایان هر task فقط این موارد به روز شوند:

- تاریخ ممیزی، branch و commit.
- فایل های تغییرکرده و وضعیت Git.
- فرمان های واقعا اجراشده و نتیجه آن ها.
- خروجی قابل اندازه گیری مانند count، hash یا test result.
- تصمیم های جدید و دلیل آن ها.
- ریسک های حل شده یا تازه.
- تنها یک «نقطه دقیق ادامه کار» با معیار پذیرش.

هیچ فاز یا task فقط بر اساس گفت وگو «کامل» علامت نخورد؛ معیار پذیرش آن باید در مخزن یا خروجی اجرا قابل مشاهده باشد.
