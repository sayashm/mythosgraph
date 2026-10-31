# MythosGraph - گزارش وضعیت و نقطه تحویل

**آخرین ممیزی:** 2026-10-31 (Europe/Brussels)

**مخزن واقعی بررسی شده:** `/Users/sajjad/MyProjects/mythosgraph`

**شاخه:** `task/3.2-chunking` (شاخه جدا از `main`؛ هنوز merge نشده)

**Implementation checkpoint:** `572978d` - `feat: add citation-safe PDF cleaning (Task 3.1)` روی `main`؛ Task 3.2 روی شاخه `task/3.2-chunking`

**Remote baseline:** `423baf0` - `origin/main` هنگام ممیزی

**Active task:** Task 3.2 complete on branch `task/3.2-chunking` (by Claude Code); next after review/merge: Task 3.3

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

Task 3.1 در working tree پیاده و تأیید شده است. خروجی کامل ingestion دست نخورده می ماند و دو خروجی پاک شده جدا برای PDFها ساخته می شود. از 851 passage PDF، تعداد 374 passage شامل 229 متن اصلی انگلیسی و 145 پاورقی نگه داشته شده اند. تمام 525 تصمیم صفحه و 477 passage حذف شده با دلیل، نمونه قبل/بعد و hash خروجی در `pdf_cleaning_report.json` ثبت می شوند. این تغییرات توسط Claude Code دوباره اجرا و با hashهای یکسان تأیید و در commit `572978d` روی `main` ثبت شدند.

Task 3.2 روی شاخه `task/3.2-chunking` پیاده و تأیید شده است. سه روش fixed-size، recursive و section-aware با بودجه یکسان 160 کلمه روی 2188 passage ورودی (چهار خروجی canonical غیر PDF و دو خروجی cleaned PDF) اجرا شدند. هر chunk با `spans` شامل passage ID و offset کاراکتری به passage اصلی برمی گردد و validator رفت و برگشت متن، پوشش کامل و بودجه را برای هر سه روش کنترل می کند. روش منتخب section-aware است: صفر chunk ترکیبی note/body (در برابر 954 و 449)، صفر chunk عبورکننده از مرز ساختاری و کمترین نرخ sentence cut (0.212). 65 تست سبز است؛ embedding هنوز شروع نشده است.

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
- پاکسازی citation-safe PDF، سیاست صفحه های source-specific، runner و تست های Task 3.1 (commit `572978d`).
- Task 3.2 روی شاخه `task/3.2-chunking`: ماژول chunking، معیارهای کیفیت، runner، 10 تست و سند مقایسه.

### وضعیت پس از checkpoint

checkpoint اصلی با این مرز ساخته شد:

- **Commit:** `6d104f6` شامل کد، manifest، تست ها، گزارش های منبع، `pyproject.toml` و `uv.lock` است.
- **Handoff:** `PROJECT_STATUS.md` و `PROJECT_ROADMAP.md` در commit `1bfb04b` ثبت شده اند.
- **PDF checkpoints:** `54c5a76` برای canonical Passageها، `1804f38` برای runner، `16a8b3a` برای edge tests و `d885841` برای پاورقی PDF اسکن شده.
- **TXT checkpoint:** `7012369` شامل parser، runner، پنج تست unit و یک تست integration فایل واقعی است.
- **Validation checkpoint:** `7e702c5` شامل validator سخت گیرانه، audit شش منبع و تست های metadata/hash/empty output است.
- **Error-matrix checkpoint:** `d5d372a` شامل malformed/missing/empty/Unicode/duplicate tests و sample review است.
- **TEI-note checkpoint:** `542a781` شامل استخراج noteهای TEI، Passageهای جدا، تست linkage/Unicode/empty note و countهای واقعی جدید است.
- **Task 3.1 checkpoint:** `572978d` روی `main` شامل پاکسازی PDF، سیاست، runner و تست ها؛ `.gitignore` نیز `claude_report.md` و `codex_report.md` را ignore می کند.
- **Task 3.2 branch:** `task/3.2-chunking` شامل chunking سه روشی و سند مقایسه؛ پس از review کاربر باید به `main` merge شود.
- **Ignored:** فایل `.env`، همه فایل های `data/raw/`، همه خروجی های `data/processed/`، cacheها و `.DS_Store`.
- **Remote:** شاخه محلی پس از checkpoint از `origin/main` جلوتر است؛ push و CI راه دور انجام نشده اند.

نتیجه: کد ingestion دیگر فقط در working tree نیست، اما هنوز در `origin/main` وجود ندارد و CI راه دور آن را بررسی نکرده است. فایل های ignored همچنان باید جداگانه و امن نگهداری شوند.

## 4. معماری و فایل های موجود

```text
mythosgraph/
├── README.md                         # معرفی کلی و فاز جاری
├── PROJECT_STATUS.md                 # همین گزارش handoff
├── PROJECT_ROADMAP.md                # تعریف پروژه، فازها و workflow عامل های کدنویسی
├── pyproject.toml                    # Python 3.12، PyMuPDF، dotenv، Ruff، pytest
├── uv.lock
├── .github/workflows/ci.yml          # lint، format check و pytest روی main/PR
├── data/
│   ├── sources.json                  # manifest شش منبع؛ tracked
│   ├── raw/{pdf,txt,xml}/             # فایل های منبع؛ ignored
│   ├── processed/                    # ingestion، cleaned PDF و گزارش ها؛ ignored
│   └── chunks/                       # خروجی سه روش و گزارش مقایسه؛ ignored
├── docs/
│   ├── ingestion_error_matrix.md      # پوشش خطاها، sample review و gate فاز 2؛ tracked
│   ├── mvp_scope.md                  # دامنه MVP؛ tracked
│   ├── pdf_cleaning_policy.md        # سیاست و نتایج Task 3.1؛ tracked
│   ├── chunking_comparison.md        # روش، نتایج و تصمیم Task 3.2
│   ├── source_review.md              # provenance و بررسی مقدماتی مجوز؛ tracked
│   └── source_quality_report.md       # کنترل فنی مقدماتی منابع؛ tracked
├── scripts/
│   ├── ingest_library.py             # اجرای تک منبع Library؛ tracked
│   ├── ingest_tei.py                 # اجرای سه منبع TEI؛ tracked
│   ├── ingest_pdf.py                 # اجرای دو منبع PDF و گزارش quality؛ tracked
│   ├── clean_pdf.py                  # نمای پاک شده PDF و گزارش تصمیم ها؛ tracked
│   ├── chunk_corpus.py               # اجرای سه روش chunking و گزارش مقایسه
│   ├── ingest_txt.py                 # اجرای Theogony از مجموعه TXT و گزارش؛ tracked
│   ├── review_ingestion_samples.py   # نمونه های deterministic هر خروجی؛ tracked
│   ├── validate_ingestion.py         # audit مشترک Source/Document/Passage؛ tracked
│   └── validate_sources.py           # validation provenance و hash فایل های محلی
├── src/mythosgraph/
│   ├── processing/xml_extractor.py   # جداسازی note و نرمال سازی فاصله ها؛ tracked
│   ├── ingestion/schema.py           # Source/Document/Passage schema v1.0؛ tracked
│   ├── ingestion/tei_ingestor.py     # Library/Epitome/Theogony؛ tracked
│   ├── ingestion/pdf_ingestor.py     # extraction صفحه، footnote و canonical Passage؛ tracked
│   ├── processing/pdf_cleaner.py      # طبقه بندی صفحه و پاکسازی؛ tracked
│   ├── processing/chunking.py         # سه روش chunking، spans و validator
│   ├── processing/chunk_quality.py    # length/duplicate/sentence-cut/mixed metrics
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
    ├── test_pdf_cleaner.py
    ├── test_chunking.py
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

دو خروجی کامل PDF -> policy صفحه + پاکسازی deterministic
        |
        v
دو خروجی cleaned PDF + گزارش تمام retain/exclude decisionها
        |
        v
4 خروجی canonical + 2 cleaned PDF -> fixed / recursive / section_aware
        |
        v
data/chunks/<strategy>/<source_id>.json + chunking_comparison_report.json
```

### اجزایی که فقط طراحی شده اند و هنوز وجود ندارند

- ذخیره مستقل رکوردهای `Document`؛ offsets/ranges دقیق citation و metadata کامل editorial noteها.
- خروجی نهایی chunk با schema تثبیت شده (فعلا `0.1` آزمایشی) و ادامه chunk بدنه PDF روی صفحه بعدی؛ Task 3.3.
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
| پاکسازی PDF | NFKC، soft hyphen، شکست خط انگلیسی و running header/footer به صورت deterministic پاک می شوند | تأییدشده - کد، تست و اجرای 2026-10-31 |
| طبقه بندی PDF | 525 صفحه در کلاس های primary/front/back/glossary/summary/study/source-text/scan/blank قرار گرفتند؛ unclassified برابر صفر | تأییدشده - تست، گزارش و بازبینی تصویری |
| خروجی cleaned PDF | 851 -> 374 passage؛ 229 body و 145 footnote؛ هر 477 حذف دارای دلیل است | تأییدشده - `pdf_cleaning_report.json` |
| citation preservation | `passage_id`، `source_id`، `document_id`، `reference` و `page` رکوردهای retained حفظ می شوند | تأییدشده - کد و تست |
| مقایسه chunking | سه روش روی 2188 passage و 253859 کلمه با `max_words=160`؛ fixed: 1984 chunk، recursive: 1924، section-aware: 2176 | تأییدشده - `chunking_comparison_report.json` |
| citation chunk | `chunk.text` دقیقا برابر join بازه های `spans` است؛ همه کلمات همه passageها پوشش داده می شوند | تأییدشده - validator، تست و اجرای 2026-10-31 |
| روش منتخب | section-aware: 0 mixed note/body، 0 cross-group، cut rate 0.212، redundancy 1.0 | تأییدشده - گزارش، نمونه های دستی و `docs/chunking_comparison.md` |
| بازتولیدپذیری chunking | دو اجرای پیاپی خروجی و گزارش byte-identical دادند | تأییدشده - اجرای 2026-10-31 |

## 6. نتایج اجرای اعتبارسنجی

فرمان های زیر در 2026-10-31 روی مخزن واقعی اجرا شدند:

```text
uv run ruff format --check .  -> 37 files already formatted
uv run ruff check .           -> All checks passed
uv run pytest -q              -> 65 passed, 7 PyMuPDF/SWIG deprecation warnings
uv run python scripts/validate_sources.py
  -> 6 source records and local files validated
uv run python scripts/ingest_tei.py
  apollodorus_library.json: 1033 passages (209 body, 824 footnotes)
  apollodorus_epitome.json: 414 passages (177 body, 237 footnotes)
  hesiod_theogony.json: 248 passages (216 body, 32 footnotes)
uv run python scripts/ingest_pdf.py
  hesiod_theogony_heumann_2021_pdf: 69 passages, 53 pages, 2 blank pages
  pseudo_apollodorus_library_frazer_1921_vol1_pdf: 782 passages, 472 pages, 13 blank pages
uv run python scripts/clean_pdf.py
  hesiod_theogony_heumann_2021_pdf: 69 -> 48 passages
  pseudo_apollodorus_library_frazer_1921_vol1_pdf: 782 -> 326 passages
uv run python scripts/ingest_txt.py
  hesiod_evelyn_white_1914: 119 passages (88 body, 31 footnotes)
uv run python scripts/validate_ingestion.py
  -> 6 sources, 6 documents, 2665 passages validated
uv run python scripts/review_ingestion_samples.py
  -> first/middle/last و first footnote برای 6 خروجی
uv run python scripts/chunk_corpus.py
  fixed_size: 1984 chunks, cut rate 0.975, mixed note/body 954, cross-group 1063
  recursive: 1924 chunks, cut rate 0.23, mixed note/body 449, cross-group 488
  section_aware: 2176 chunks, cut rate 0.212, mixed note/body 0, cross-group 0
```

hash خروجی های فعلی:

```text
apollodorus_epitome.json  6fe5566c30e529cc4f615d89b8c6c4d3439372bddfee9cb83bf5aa36c5d8b26c
apollodorus_library.json  bcc0b1680761e45f2f5de7033e22b10118d59a5507adbea29f3f80e084b19fad
hesiod_theogony.json      fa174eeccd165cf8428afc0ec80ee6a724683303022c02acaee697af314243c3
hesiod_theogony_heumann_2021_pdf.json                    93f4a518cba429f32b314af8534b8f2abd2eee3bb39f41a7b4f745ac35a53238
pseudo_apollodorus_library_frazer_1921_vol1_pdf.json      998d7326eab4abab3fe7bcbc19be318af759c41a03e99fcd66044055c5efe061
pdf_ingestion_report.json                                2ebf2c18d126d0d50558dcb82d14f4f882aec4c0959e5f89ac07d04715f92700
hesiod_evelyn_white_1914.json                            c719adc646593fa2bf8a466da51962f6c760e305652bf81ef9d78111d4743537
txt_ingestion_report.json                                27b050b05ae8b6ba61bb43fea5bac7e9acdad8e0c759c3032ced8f66e9b06706
ingestion_validation_report.json                         dbebedaafb087f212b7be22db97bec9c31935f41dbe3f6054164f7cee1121e9b
ingestion_sample_review.json                             7b7f61b24a4bfb290a279a24ff30b5a43382fe1cdadfbff449679e2dae77909f
cleaned/hesiod_theogony_heumann_2021_pdf.json             19a2a5c9489ce59f2b6490b4267e6f3e2b44a9ca788c619b893ef07ded6c97eb
cleaned/pseudo_apollodorus_library_frazer_1921_vol1_pdf.json
                                                          adcf1215bbb0ed05c7cad0187721647e28cfd7805f4f3d5bbc5ce8a0d4a725fa
pdf_cleaning_report.json                                 ef0beea0acc6e385e44a36d3d2bb16f5289c0cc9217c2bae54c51c1d714ac4e7
../chunks/chunking_comparison_report.json                e3855b1135819e67524befdcc4f8edf36cd10f234eefe4076d7991e135e4d57c
../chunks/section_aware/pseudo_apollodorus_library_frazer_1921_xml.json
                                                          a72e7a9f432af7db89dfe9de807d64cc9470c525de6ae1591f28879422100ba2
```

hash همه 18 فایل chunk در `chunking_comparison_report.json` ثبت شده است.

پنجاه وپنج تست اکنون canonical ID، provenance، schema مشترک، malformed/missing input، encoding، Unicode، empty text، duplicate، output shape، hash mismatch، note linkage و سیاست های پاکسازی PDF را پوشش می دهند. نمونه های مرزی PDF بصری بازبینی و قبل/بعدهای متن در گزارش deterministic ثبت شدند. محدوده تأیید همچنان مهم است: صحت معنایی همه passageها، completeness نسخه ها و اصلاح معنایی OCR به طور کامل اثبات نشده است.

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
6. **chunkهای بدنه PDF از مرز صفحه عبور نمی کنند:** جمله ای که در صفحه بعد ادامه دارد بریده می ماند (Heumann: cut rate 0.753 در برابر 0.444 در recursive). کاندیدای اصلی بهبود در Task 3.3 است.
7. **تشخیص جمله regex است:** فهرست abbreviationها محدود است؛ خطای آن روی هر سه روش یکسان اثر می گذارد.
8. **OCR نسخه Frazer همچنان خطا دارد:** Task 3.1 صفحات یونانی و front/back matter را از نمای cleaned کنار می گذارد، اما غلط های OCR متن انگلیسی را حدس نمی زند و اصلاح معنایی نمی کند.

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

**Task 3.2 روی شاخه `task/3.2-chunking` کامل و با تست، validator رفت و برگشت، گزارش deterministic و بازبینی دستی نمونه ها تأیید شده است. گام بعدی پس از review و merge کاربر: Task 3.3، تثبیت خروجی chunk روش section-aware.**

دامنه task بعدی:

1. schema chunk را از `0.1` آزمایشی به نسخه پایدار با سند و migration note تبدیل کنیم.
2. فقط خروجی section-aware را به عنوان corpus رسمی chunk بنویسیم و validator آن را در audit مشترک قرار دهیم.
3. اجازه ادامه chunk بدنه PDF روی صفحه retained بعدی (با دو span) را بسنجیم و فقط در صورت بهبود sentence cut بدون از دست رفتن citation بپذیریم.
4. درباره noteهای بسیار کوتاه (کمتر از 20 کلمه) تصمیم ثبت کنیم: embed جدا، فیلتر یا نگهداری.

**معیار خروج:** خروجی رسمی chunk با schema پایدار، audit سبز، صفر mixed note/body، پوشش کامل passageها و تست ها سبز. embedding هنوز خارج از محدوده است.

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
