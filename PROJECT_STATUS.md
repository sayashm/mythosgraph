# MythosGraph - گزارش وضعیت و نقطه تحویل

**آخرین ممیزی:** 2026-10-31 (Europe/Brussels)

**مخزن واقعی بررسی شده:** `/Users/sajjad/MyProjects/mythosgraph`

**شاخه:** `main`

**Implementation checkpoint:** `6d104f6` - `Stabilize source ingestion schema`

**Remote baseline:** `423baf0` - `origin/main` هنگام ممیزی

**Active task:** Phase 1 provenance closure - locally complete, not committed

**قاعده این سند:** فقط شواهدی که از فایل های محلی، Git یا اجرای مستقیم فرمان ها به دست آمده اند «تأییدشده» محسوب می شوند.

## 1. راهنمای برچسب های وضعیت

- **تأییدشده - مخزن:** فایل، خروجی یا رفتار در مخزن محلی دیده یا دوباره اجرا شده است.
- **تأییدشده - سند مرجع:** مطلب در یکی از سه PDF مبنای پروژه دیده و همه صفحات آن PDF نیز بصری بررسی شده است، اما لزوما در کد پیاده نشده است.
- **گزارش قبلی:** در گفت وگوی قبلی یا یک فایل گزارش شده، ولی در ممیزی فعلی مستقلا اثبات نشده است.
- **تأییدنشده / برنامه:** تصمیم باز، کار آینده یا ادعایی است که هنوز معیار پذیرش آن اجرا نشده است.

## 2. خلاصه اجرایی

MythosGraph اکنون یک مخزن Python 3.12 با ساختار اولیه، Ruff، pytest و CI دارد. شش فایل منبع محلی در سه قالب TXT، TEI XML و PDF ثبت شده اند. قرارداد schema نسخه `1.0` برای `Source`، `Document` و `Passage` پیاده شده و manifest مرجع canonical source ID است. سه منبع TEI XML در اجرای فعلی 602 passage تولید می کنند: 209 برای *Library*، 177 برای *Epitome* و 216 برای *Theogony*.

Task 2.0 تکمیل، محلی تأیید و در checkpoint `6d104f6` ثبت شده است: source IDها با `data/sources.json` منطبق اند، هر passage ده فیلد استاندارد دارد و سه ingestor تست مستقیم دارند. provenance فاز 1 نیز برای توسعه محلی بسته شده است: URL دقیق، تاریخ دریافت با basis مشخص، upstream revision/fingerprint، hash و سیاست بازنشر هر شش منبع ثبت و validate شده اند. موارد حقوقی حل نشده صریحا محدود باقی مانده اند و به عنوان مجوز قطعی معرفی نمی شوند.

این وضعیت هنوز پایان فاز 2 نیست؛ PDF parser و TXT parser ساخته نشده اند، editorial noteها جدا ذخیره نمی شوند و offsets/ranges دقیق citation هنوز تعریف نشده اند. فایل های خام و پردازش شده طبق `.gitignore` در Git نگهداری نمی شوند و commitهای محلی هنوز push نشده اند.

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

### وضعیت پس از checkpoint

checkpoint اصلی با این مرز ساخته شد:

- **Commit:** `6d104f6` شامل کد، manifest، تست ها، گزارش های منبع، `pyproject.toml` و `uv.lock` است.
- **Handoff:** `PROJECT_STATUS.md` و `PROJECT_ROADMAP.md` در commit `1bfb04b` ثبت شده اند.
- **Current task:** تکمیل provenance در working tree است و هنوز commit نشده است.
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
│   ├── sources.json                  # manifest شش منبع؛ tracked و در task فعلی modified
│   ├── raw/{pdf,txt,xml}/             # فایل های منبع؛ ignored
│   ├── processed/                    # سه JSON خروجی TEI؛ ignored
│   └── chunks/                       # فقط placeholder
├── docs/
│   ├── mvp_scope.md                  # دامنه MVP؛ tracked
│   ├── source_review.md              # provenance و بررسی مقدماتی مجوز؛ tracked
│   └── source_quality_report.md       # کنترل فنی مقدماتی منابع؛ tracked
├── scripts/
│   ├── ingest_library.py             # اجرای تک منبع Library؛ tracked
│   ├── ingest_tei.py                 # اجرای سه منبع TEI؛ tracked
│   └── validate_sources.py           # validation provenance و hash فایل های محلی
├── src/mythosgraph/
│   ├── processing/xml_extractor.py   # حذف note و نرمال سازی فاصله ها؛ tracked
│   ├── ingestion/schema.py           # Source/Document/Passage schema v1.0؛ tracked
│   ├── ingestion/tei_ingestor.py     # Library/Epitome/Theogony؛ tracked
│   └── {embeddings,evaluation,extraction,graph,retrieval}/
│                                      # فعلا فقط placeholder
└── tests/
    ├── fixtures/theogony_sample.xml
    ├── test_basic.py
    ├── test_ingestion_schema.py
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
سه TEI XML -> clean_text() -> سه ingestor
        |
        v
Passage(schema_version, passage_id, document_id, source_id,
        source_type, language, reference, section, page, text)
        |
        v
سه فایل JSON schema v1.0
```

### اجزایی که فقط طراحی شده اند و هنوز وجود ندارند

- ingestion برای PDF و TXT.
- ذخیره مستقل رکوردهای `Document` و editorial noteها؛ offsets/ranges دقیق citation.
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
| پاکسازی XML | `note`های ویرایشی حذف می شوند و tail و فاصله ها حفظ/نرمال می شوند | تأییدشده - کد و تست |
| schema v1.0 | مدل های `Source`، `Document` و `Passage`، loader و validator manifest/output وجود دارد | تأییدشده - کد و تست |
| canonical IDs | `passage_id` و `document_id` از source ID رسمی manifest ساخته می شوند | تأییدشده - اجرای 2026-10-31 |
| TEI ingestion | توابع جدا و تست مستقیم برای Library، Epitome و Theogony وجود دارد | تأییدشده - مخزن |
| خروجی Library | 209 passage از `1.1.1` تا `3.16.2` | تأییدشده - اجرای 2026-10-31 |
| خروجی Epitome | 177 passage از `1.1` تا `7.40` | تأییدشده - اجرای 2026-10-31 |
| خروجی Theogony | 216 passage از marker `1` تا `1020` | تأییدشده - اجرای 2026-10-31 |
| بازتولیدپذیری خروجی | hash هر سه JSON schema v1.0 قبل و بعد از اجرای دوباره یکسان ماند | تأییدشده - اجرای 2026-10-31 |
| یکپارچگی JSON | 602 شناسه canonical و یکتا، بدون متن خالی یا section مفقود | تأییدشده - اجرای 2026-10-31 |
| markerهای Theogony | `929a`، `929e`، `929j`، `929o` و `929t` به صورت string حفظ شدند | تأییدشده - اجرای 2026-10-31 |

## 6. نتایج اجرای اعتبارسنجی

فرمان های زیر در 2026-10-31 روی مخزن واقعی اجرا شدند:

```text
uv run ruff format --check .  -> 16 files already formatted
uv run ruff check .           -> All checks passed
uv run pytest -v              -> 12 passed in 0.05s
uv run python scripts/validate_sources.py
  -> 6 source records and local files validated
uv run python scripts/ingest_tei.py
  apollodorus_library.json: 209 passages
  apollodorus_epitome.json: 177 passages
  hesiod_theogony.json: 216 passages
```

hash خروجی های فعلی:

```text
apollodorus_epitome.json  1453c085621256cac9e17ed8cbd6df301dcf86105bdf52f64e848213374e8aed
apollodorus_library.json  28484969ddf5c9666131ece35f1ce9e754d58b4bf641988bd571dc911d789800
hesiod_theogony.json      44afcae7ecc4a8ac248af1608ea046b219eea749fba466bbc3f73963789e0ce2
```

هشت تست ingestion/schema اکنون canonical IDs، provenance اجباری، پوشش review، schema مشترک، سه ingestor، duplicate source ID و duplicate passage ID را پوشش می دهند. نمونه های ابتدا/میانه/انتهای هر خروجی دستی مرور شدند. محدوده تأیید همچنان مهم است: صحت معنایی تمام 602 passage، completeness نسخه ها و range دقیق citationها به طور کامل اثبات نشده است.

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

1. **کار task فعلی commit نشده:** تغییرات provenance، validator و مستندات در working tree هستند و هنوز checkpoint تازه ندارند.
2. **provenance سطح passage هنوز کامل نیست:** schema v1.0 شناسه، نوع، زبان، section و page را دارد، اما رکورد مستقل Document، offsets/ranges و editorial note storage هنوز به خروجی پایدار نوشته نمی شوند.
3. **پوشش محتوایی محدود:** تست ها قرارداد و رفتار نمونه را می سنجند، نه صحت معنایی و completeness همه passageها.

### ریسک های مهم

- `Theogony line N` فعلا ممکن است marker آغاز یک بلوک باشد، نه یک خط منفرد؛ range دقیق citation تأیید نشده است.
- گزارش quality برای Epitome نمونه مشکل فاصله گذاری مانند `territoryheld` را ثبت کرده است.
- noteهای ویرایشی از متن اصلی حذف می شوند، اما جداگانه ذخیره نمی شوند.
- completeness متن ها و تطبیق editionهای هم پوشان هنوز بررسی نشده است.
- دو PDF text layer دارند، ولی صفحات بدون متن و headingهای تصویری به handling ساختاری نیاز دارند؛ نیاز OCR صفحه به صفحه هنوز نهایی نشده است.
- `README.md` هنوز «Current Phase: 0» می گوید و وضعیت واقعی را منعکس نمی کند.
- فایل `LICENSE` وجود ندارد؛ task 0.1 سند roadmap به طور کامل بسته نشده است.
- `pymupdf` نصب شده، اما PDF parser هنوز وجود ندارد.
- `scripts/ingest_library.py` و `scripts/ingest_tei.py` مقداری هم پوشانی اجرایی دارند.
- CI فعلی فقط commitهای موجود در remote را می سنجد؛ working tree فعلی در CI اجرا نشده است.

### تأییدنشده

- صحت معنایی همه 602 passage.
- کامل بودن section/line coverage نسبت به edition اصلی.
- مجوز نهایی انتشار فایل های خام یا dataset مشتق شده.
- کارایی و مصرف حافظه Qdrant، Neo4j، embedding یا مدل محلی روی M1/8GB.
- هر ادعایی درباره برتری Hybrid RAG؛ این فقط فرضیه ارزیابی است.

## 9. نقطه دقیق ادامه کار

**provenance فاز 1 برای توسعه محلی کامل است. گام بعدی: Task 2.1 - PDF parser صفحه به صفحه.**

دامنه task بعدی:

1. `pdf_ingestor.py` با PyMuPDF بسازیم و هر صفحه دارای متن را به Passage schema v1.0 تبدیل کنیم.
2. `page` و locator پایدار `page:<number>` را ثبت کنیم؛ صفحه بدون متن نباید بی صدا گم شود و باید در گزارش جدا بیاید.
3. parser را روی دو PDF محلی اجرا کنیم، اما خروجی و متن استخراج شده را به repository عمومی اضافه نکنیم.
4. با PDF موقت در تست، Unicode، صفحه خالی، page numbering، canonical IDs و فایل خراب را پوشش دهیم.

**معیار خروج:** دو PDF بدون crash پردازش شوند؛ تعداد کل صفحات و صفحات بدون متن با گزارش quality تطبیق داشته باشد؛ هر passage به source canonical و page اصلی برگردد؛ hash ورودی ها تغییر نکند؛ و تست/lint سبز باشند. OCR، TXT parser، chunking و embedding هنوز خارج از محدوده اند.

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
