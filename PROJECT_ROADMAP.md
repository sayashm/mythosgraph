# MythosGraph - تعریف پروژه، نقشه راه و روش ادامه با Codex/Claude Code

**نسخه این handoff:** 1.0

**تاریخ:** 2026-10-31

**مبنای طراحی:** سه PDF مرجع MythosGraph به همراه ممیزی مخزن محلی

**منبع وضعیت جاری:** `PROJECT_STATUS.md`، نه این نقشه راه

## 1. اسناد مرجع تأییدشده

سه PDF زیر از فایل های پیوست بازیابی، متن آن ها استخراج و تمام صفحاتشان بصری بررسی شد:

1. **MythosGraph - Project Definition, Version 1.0, October 2026** - 6 صفحه.
2. **MythosGraph - تصمیم فنی هزینه LLM و اجرای محلی روی MacBook Air M1/8GB** - 2 صفحه، مورخ 29 اکتبر 2026.
3. **MythosGraph - Project Roadmap, Version 1.0, October 2026** - 14 صفحه.

فایل چهارمی که در cache پیدا شد مجموعه سه کارت آموزشی pytest بود و به عنوان سند تعریف/roadmap پروژه استفاده نشد.

این PDFها مشخصات طراحی و برنامه اند. وجود یک مورد در آن ها به معنی پیاده شدن آن در repository نیست. ستون «وضعیت فعلی» در این فایل از ممیزی واقعی مخزن آمده است.

## 2. تعریف پروژه

### تعریف یک خطی

MythosGraph یک سامانه کاوش اسطوره شناسی یونان مبتنی بر Hybrid RAG است که جست وجوی برداری و گراف دانش را ترکیب می کند تا روابط میان شخصیت ها، روایت های متعارض و شواهد متون باستانی قابل جست وجو، توضیح و ردیابی باشند.

### مسئله

جست وجوی معنایی می تواند قطعه متن مرتبط پیدا کند، اما به تنهایی برای این موارد کافی نیست:

- پرسش های چندگامی درباره نسبت های خانوادگی.
- نمایش مسیر رابطه میان دو شخصیت.
- نگهداری چند روایت متعارض بدون تبدیل آن ها به یک «حقیقت» جعلی.
- توضیح اینکه هر ادعا دقیقا از کدام اثر و passage آمده است.
- مقایسه تجربی Vector RAG، Graph RAG و Hybrid RAG روی داده و پرسش یکسان.

### هدف MVP

یک نمونه کار مهندسی قابل ارزیابی برای روابط خانوادگی خدایان و قهرمانان یونانی، با پاسخ های منبع دار و امکان نمایش اختلاف روایت ها. هدف MVP پوشش کامل اسطوره شناسی یونان یا ساخت محصول production-scale نیست.

### پرسش های نمونه

- Who are the parents or children of Zeus?
- How are Perseus and Heracles related?
- Which sources disagree about a character's parentage?
- What conflicting accounts exist about Medusa's origins?

### خروجی های نهایی مورد انتظار

- ingestion یکپارچه برای PDF، TXT/HTML و TEI XML.
- متن و passageهای versioned با شناسه و provenance پایدار.
- استخراج entity، relation و claim همراه evidence.
- بازیابی Vector-only، Graph-only و Hybrid.
- پاسخ با citation قابل بررسی و graph path قابل توضیح.
- نمایش جداگانه روایت های متعارض.
- benchmark تکرارپذیر برای کیفیت، latency و cost.
- API، رابط کاربری، graph visualization و case study پورتفولیو.

## 3. اصول معماری که نباید شکسته شوند

1. **متن مرجع مستقل از Qdrant و Neo4j است.** هر دو سیستم باید به همان passage پایدار اشاره کنند.
2. **ادعا با حقیقت قطعی یکی نیست.** relation استخراج شده باید به صورت `Claim` همراه source و evidence نگهداری شود.
3. **تعارض حذف نمی شود.** دو claim ناسازگار می توانند همزمان وجود داشته باشند و جدا نمایش داده شوند.
4. **رابطه صریح با رابطه استنتاجی جداست.** مثلا `PARENT_OF` استخراج شده نباید با `DESCENDANT_OF` استنتاج شده مخلوط شود.
5. **شناسه منبع از manifest می آید.** parser نباید source ID جدید و کوتاه شده اختراع کند.
6. **خروجی LLM مستقیم وارد گراف نمی شود.** schema validation، evidence validation و امکان review لازم است.
7. **پردازش گران cache می شود.** نسخه model، prompt، schema و input hash باید کنار خروجی ذخیره شوند.
8. **هر پاسخ اصلی evidence دارد.** نبود شاهد باید به صورت نبود اطلاعات گزارش شود، نه با حدس مدل پر شود.
9. **حقوق منبع بخشی از معماری است.** انتشار raw data یا derived dataset بدون بررسی مجوز انجام نمی شود.
10. **Hybrid بهتر فرض نمی شود.** برتری آن باید در فاز ارزیابی اثبات یا رد شود.

## 4. معماری هدف

```text
PDF / TXT / HTML / TEI XML
              |
              v
       Parse + Normalize
              |
              v
  Source -> Document -> Passage
              |
       +------+-------------------+
       |                          |
       v                          v
Clean + Chunk + Embed      Entity / Claim Extraction
       |                          |
       v                          v
     Qdrant                Validate + Resolve
                                  |
                                  v
                                Neo4j
       |                          |
       +------------+-------------+
                    v
          Hybrid Query Planner
                    |
                    v
        Evidence + Graph Paths
                    |
                    v
          LLM Answer + Citations
                    |
                    v
            API / Web UI / Graph
```

### مدل مفهومی حداقلی

```text
Source
  source_id, title, author, translator, edition, language,
  format, license, source_url, sha256

Document
  document_id, source_id, parser_version, content_hash

Passage
  passage_id, document_id, text, reference,
  page, section, language, offsets

Entity
  entity_id, canonical_name, type, aliases

Claim
  claim_id, subject_id, predicate, object_id,
  passage_id, evidence_span, extraction_method,
  model_version, review_status
```

Entityهای آغازین می توانند `Deity`، `Hero`، `MythologicalBeing`، `Person`، `Place`، `Event`، `Work` و `Passage` باشند. relationهای اولیه شامل `PARENT_OF`، `SIBLING_OF` و `SPOUSE_OF` هستند. relationهای استنتاجی باید علامت جدا داشته باشند.

## 5. تصمیم فنی برای M1 با 8GB RAM

تصمیم طراحی فعلی برای MVP:

- parsing، cleaning و chunking محلی.
- embedding محلی با یک مدل کوچک Sentence Transformers.
- Qdrant و Neo4j محلی، اما نه لزوما همزمان با ingestion سنگین.
- Cloud LLM برای extraction ساختاریافته و answer generation.
- مدل محلی کوچک فقط به عنوان آزمایش مقایسه ای، نه dependency اصلی MVP.
- cache اجباری برای extraction و embedding تا هزینه و تکرار کاهش یابد.

مدل های Q4 حدود 1 تا 2 میلیارد پارامتر برای آزمایش سبک مناسب ترند؛ 3 تا 4 میلیارد قابل آزمایش ولی محدودترند؛ 7 تا 8 میلیارد روی این دستگاه ریسک swap و کندی محسوس دارند. این برآورد باید بعدا با benchmark واقعی همین لپ تاپ جایگزین شود.

بودجه API باید با token logging کنترل شود. عددهای 10 تا 20 دلار در PDF فقط سقف برنامه ریزی آزمایشی بودند، نه قیمت تضمین شده. قیمت مدل انتخابی باید در زمان اجرای فاز مربوطه دوباره بررسی شود.

## 6. نقشه راه فاز به فاز

### فاز 0 - راه اندازی پروژه

**هدف:** مخزن، محیط Python و کنترل کیفیت پایه.

**کارها:**

- 0.1 ساخت repository، README، `.gitignore`، انتخاب license و commit اولیه.
- 0.2 تثبیت Python 3.12 و `uv`.
- 0.3 ساخت پوشه های data، src، tests، docs، scripts و notebooks.
- 0.4 تنظیم `.env.example` و جلوگیری از commit secrets.
- 0.5 راه اندازی Ruff، pytest و CI.

**معیار خروج:** clone و نصب تکرارپذیر؛ secret در Git نباشد؛ lint/test محلی و CI سبز؛ license کد مشخص باشد.

**وضعیت فعلی:** عمدتا انجام شده، اما `LICENSE` وجود ندارد، README وضعیت قدیمی دارد و CI برای تغییرات commit نشده فعلی اجرا نشده است. پس فاز 0 کاملا بسته نیست.

### فاز 1 - گردآوری منابع

**هدف:** داده های معتبر، نسخه بندی شده و قابل ردیابی.

**کارها:**

- 1.1 انتخاب edition و translation برای Theogony، Bibliotheca/Epitome و متن baseline.
- 1.2 نگهداری فایل اصلی و ثبت author/translator/language/source/license/date/SHA-256.
- 1.3 ساخت و validation کردن `data/sources.json`.
- 1.4 کنترل encoding، XML، page/section، text layer، completeness و OCR need.
- 1.5 تثبیت دامنه MVP و پرسش های هدف.

**معیار خروج:** هیچ فایل بدون provenance وارد pipeline نشود؛ hashها صحیح باشند؛ وضعیت مجوز و محدودیت انتشار روشن باشد؛ quality report و MVP scope review شده باشند.

**وضعیت فعلی:** gate توسعه محلی فاز 1 در 2026-10-31 بسته شد. هر شش منبع URL دقیق، acquisition basis، upstream revision/fingerprint، SHA-256، license status و redistribution status دارند و validator محلی آن ها را کنترل می کند. مسائل حقوقی حل نشده با محدودیت صریح باقی مانده اند؛ بنابراین gate انتشار عمومی هنوز بسته است. completeness و مقایسه editionها در taskهای ingestion/quality ادامه می یابد.

### فاز 2 - استخراج اسناد

**هدف:** تبدیل PDF، XML و TXT به schema مشترک و قابل تست.

**کارها:**

- 2.0 تثبیت schema و قرارداد canonical ID پیش از گسترش parserها.
- 2.1 PDF parser صفحه به صفحه با page number و گزارش صفحه بدون متن.
- 2.2 TEI XML parser با حفظ ساختار، reference و noteهای جدا.
- 2.3 TXT parser با encoding و مرز فصل/اثر.
- 2.4 validation خروجی مشترک `Source` / `Document` / `Passage`.
- 2.5 تست فایل خراب، متن خالی، Unicode، duplicate و parser errors.

**معیار خروج:** هر سه parser خروجی schema-versioned می دهند؛ همه passageها به source canonical برمی گردند؛ تست ها و نمونه review دستی سبزند.

**وضعیت فعلی:** فاز 2 در 2026-10-31 و checkpoint `542a781` بسته شد. parserهای XML، PDF و TXT، validation مشترک Task 2.4 و error matrix/sample review Task 2.5 تکمیل شده اند. noteهای TEI از body جدا و با parent locator پایدار به Passageهای `section="footnotes"` تبدیل می شوند. audit deterministic زنجیره raw hash -> Source -> Document -> Passage را برای 6 منبع، 6 سند و 2665 passage شامل 1695 XML، 851 PDF و 119 TXT، بدون duplicate یا empty text تأیید می کند و 49 تست gate فاز 2 سبز است. quality filtering در Task 3.1 تکمیل شده؛ offsets/ranges دقیق تر، metadata کامل note و serialization مستقل Document همچنان باز هستند.

### فاز 3 - پردازش متن

**هدف:** پاکسازی و chunkهای citation-safe.

**کارها:**

- 3.1 پاکسازی header/footer و line break بدون از دست دادن reference.
- 3.2 مقایسه fixed-size، recursive و section-aware chunking.
- 3.3 افزودن chunk ID، passage ID، page، section، language و offset.
- 3.4 گزارش length، duplicate، sentence cuts و mixed sections.

**معیار خروج:** هر chunk به passage اصلی برگردد و روش انتخابی با نمونه های قبل/بعد و مقایسه ثبت شود.

**وضعیت فعلی:** Task 3.1 در working tree تکمیل و محلی تأیید شده است. خروجی ingestion کامل حفظ می شود و یک نمای پاک شده جدا برای دو PDF ساخته می شود: 851 passage ورودی به 374 passage شامل 229 body و 145 footnote کاهش یافته است. تمام 525 تصمیم صفحه و 477 passage حذف شده با دلیل در گزارش deterministic ثبت می شوند و reference/page/passage ID رکوردهای نگه داشته شده تغییر نمی کند. Task 3.1 در commit `572978d` ثبت شد. Task 3.2 روی شاخه `task/3.2-chunking` تکمیل شد: سه روش با بودجه 160 کلمه روی 2188 passage مقایسه و section-aware انتخاب شد (صفر mixed note/body و cross-group، cut rate 0.212). کارهای 3.3 و 3.4 بخش عمده شان در 3.2 پیاده شده اند (spans/offset و گزارش کیفیت)؛ 3.3 خروجی رسمی را تثبیت می کند. جزئیات در `docs/chunking_comparison.md`.

### فاز 4 - Vector RAG

**هدف:** بازیابی معنایی و پاسخ مستند baseline.

**کارها:**

- 4.1 انتخاب و benchmark مدل embedding کوچک روی M1/8GB.
- 4.2 batch embedding با model/version/dimensions و cache.
- 4.3 راه اندازی Qdrant و collection با distance metric مستند.
- 4.4 indexing همراه metadata و duplicate/count checks.
- 4.5 top-k semantic search روی سوال های نمونه.
- 4.6 Cloud LLM answer فقط از context بازیابی شده.
- 4.7 citation به chunk، passage، page/section و source.
- 4.8 pilot حداقل 20 سوال و error log دستی.

**معیار خروج:** پاسخ های baseline با citation قابل بررسی و گزارش خطا/هزینه/زمان.

**وضعیت فعلی:** شروع نشده است.

### فاز 5 - استخراج دانش

**هدف:** entity و claim ساختاریافته با evidence.

**کارها:**

- 5.1 تعریف entity types با مثال.
- 5.2 تعریف relation types، جهت و تفاوت explicit/inferred.
- 5.3 JSON schema شامل subject، predicate، object، passage و evidence.
- 5.4 prompt با ممنوعیت حدس و الزام evidence.
- 5.5 pilot روی 10 passage و review دستی.
- 5.6 entity resolution برای aliasهایی مانند Heracles/Hercules.
- 5.7 validation type/relation/duplicate/evidence span.
- 5.8 provenance و حفظ claimهای متعارض.
- 5.9 ذخیره میانی همراه model/prompt/schema version.

**معیار خروج:** claim بدون شاهد معتبر پذیرفته نشود و pilot قابل بازتولید باشد.

**وضعیت فعلی:** شروع نشده است.

### فاز 6 - Knowledge Graph

**هدف:** گراف مستند و idempotent در Neo4j.

**کارها:**

- 6.1 راه اندازی Neo4j و اتصال امن Python.
- 6.2 schema به شکل `Entity -> Claim -> Entity` و `Claim -> Passage -> Source`.
- 6.3 constraints یکتا برای Entity، Claim و Passage.
- 6.4 import با count reconciliation و بدون duplicate.
- 6.5 queryهای Cypher کنترل شده.
- 6.6 traversal چندگامی و اجداد مشترک با محدودیت عمق.
- 6.7 Graph QA برای orphan، duplicate، claim بی منبع و relation نامعتبر.

**معیار خروج:** هر path قابل توضیح و منبع دار باشد و import مجدد داده تکراری نسازد.

**وضعیت فعلی:** شروع نشده است.

### فاز 7 - Hybrid RAG

**هدف:** ترکیب evidence متنی و graph path.

**کارها:**

- 7.1 تشخیص relational، narrative و hybrid question.
- 7.2 entity linking با alias support.
- 7.3 graph retrieval با Cypher template کنترل شده، نه Cypher آزاد.
- 7.4 vector retrieval از Qdrant.
- 7.5 context fusion و deduplication با محدودیت طول.
- 7.6 answer generation evidence-only.
- 7.7 نمایش جداگانه conflicting claims.
- 7.8 response schema شامل Answer، Sources، Entities، Relationships و Conflicts.

**معیار خروج:** API نتیجه ترکیبی منبع دار می دهد و نبود evidence را صریح اعلام می کند.

**وضعیت فعلی:** شروع نشده است.

### فاز 8 - ارزیابی

**هدف:** مقایسه منصفانه Vector، Graph و Hybrid.

**کارها:**

- 8.1 حداقل 50 سوال ساده، چندگامی، متعارض و بی پاسخ.
- 8.2 ground truth و evidence با review انسانی، مستقل از خروجی مدل.
- 8.3 اجرای سه baseline روی داده و تنظیمات یکسان.
- 8.4 Recall@K، answer correctness، citation accuracy، relation precision/recall، latency و cost.
- 8.5 error analysis برای parsing، retrieval، linking، extraction، reasoning و citation.
- 8.6 مقایسه local model و Cloud API روی 100 passage ثابت.

**معیار خروج:** نتایج، تنظیمات، هزینه و خطاها قابل بازتولید باشند؛ نتیجه Hybrid از قبل تعیین نشده باشد.

**وضعیت فعلی:** شروع نشده است.

### فاز 9 - محصول و پورتفولیو

**هدف:** دموی قابل استفاده، مستندات و case study.

**کارها:**

- 9.1 FastAPI برای `/ask`، `/entities/{id}`، `/relations`، `/sources/{id}` و `/health`.
- 9.2 رابط پرسش، پاسخ، منابع و entities.
- 9.3 graph UI با Cytoscape.js و امکان باز کردن evidence.
- 9.4 handling قابل فهم برای timeout، no-answer و database error.
- 9.5 deployment آزمایشی کم هزینه یا راهنمای اجرای محلی.
- 9.6 README کامل برای معماری، داده، مجوز، نصب، نتایج و محدودیت ها.
- 9.7 case study با مسئله، فرضیه، تصمیم، آزمایش و نتایج واقعی.

**معیار خروج:** شخص ثالث بتواند پروژه را اجرا و شواهد پاسخ را بررسی کند.

**وضعیت فعلی:** شروع نشده است.

## 7. ترتیب عملی از وضعیت امروز

فازهای 1 و 2 برای توسعه محلی تکمیل شده اند. ترتیب بعدی:

1. review و merge شاخه `task/3.2-chunking` (Task 3.2) به `main`.
2. Task 3.3: تثبیت خروجی chunk روش section-aware.

نقطه دقیق اجرا و معیار پذیرش همیشه در `PROJECT_STATUS.md` نگهداری می شود.

## 8. workflow عملی با Codex یا Claude Code

### اصل دسترسی

عامل کدنویسی باید مستقیما این repository را باز کند:

```text
/Users/sajjad/MyProjects/mythosgraph
```

پوشه زیر مخزن اصلی نیست و نباید مبنای توسعه باشد:

```text
/Users/sajjad/Documents/ChatGPT/Mythosgraph
```

آن پوشه در ممیزی فقط `data/sources.json` داشت و با repository پیاده سازی شده متفاوت بود.

### شروع هر جلسه

عامل باید پیش از پیشنهاد تغییر این ترتیب را انجام دهد:

```bash
pwd
git status --short --branch
git log -5 --oneline
sed -n '1,260p' PROJECT_STATUS.md
sed -n '1,320p' PROJECT_ROADMAP.md
```

سپس فقط فایل های مرتبط با task فعال را بخواند. تاریخچه chat جایگزین وضعیت Git و این دو سند نیست.

### قرارداد یک task

هر درخواست توسعه باید این پنج بخش را داشته باشد:

1. **Task ID:** مانند `2.0 - Canonical IDs and passage schema`.
2. **هدف:** یک خروجی مشخص، نه چند فاز همزمان.
3. **فایل های مجاز:** فهرست فایل هایی که عامل می تواند تغییر دهد.
4. **معیار پذیرش:** test، count، schema validation یا review قابل مشاهده.
5. **خارج از محدوده:** کاری که در همین task نباید انجام شود.

عامل پیش از edit باید وضعیت فعلی را با شواهد خلاصه کند. اگر working tree از قبل dirty است، تغییرات کاربر را حفظ کند و فایل نامرتبط را دست نزند.

### چرخه اجرای task

1. **Inspect:** وضعیت Git، فایل های مرتبط و dependencyها.
2. **Plan:** حداکثر چند گام کوچک مطابق Task ID.
3. **Implement:** تغییر محدود و ریشه ای؛ بدون refactor نامرتبط.
4. **Validate:** ابتدا تست هدفمند، بعد format/lint و تست عمومی مرتبط.
5. **Compare:** برای ingestion، count، duplicate، empty text و hash خروجی قبل/بعد ثبت شود.
6. **Review:** `git diff --check` و diff فایل های تغییرکرده.
7. **Record:** `PROJECT_STATUS.md` در همان change با نتیجه واقعی به روز شود.
8. **Stop:** تا معیار پذیرش و review کاربر، task بعدی شروع نشود.

فرمان های پایه فعلی:

```bash
uv run ruff format --check .
uv run ruff check .
uv run pytest -v
```

اجرای ingestion فقط وقتی task مرتبط است:

```bash
uv run python scripts/ingest_tei.py
uv run python scripts/ingest_pdf.py
uv run python scripts/clean_pdf.py
uv run python scripts/ingest_txt.py
uv run python scripts/validate_ingestion.py
uv run python scripts/review_ingestion_samples.py
```

### guardrailهای repository

- بدون درخواست صریح، commit، push، حذف فایل یا reset انجام نشود.
- `.env` هرگز خوانده، چاپ یا commit نشود؛ فقط `.env.example` مستند شود.
- فایل های `data/raw/` تغییر یا جایگزین نشوند مگر task منبع صریحا اجازه دهد.
- `data/processed/` source of truth نیست؛ خروجی قابل بازتولید است و hash/count آن ثبت می شود.
- source ID فقط از manifest؛ alias کوتاه در parser ممنوع.
- schema یا relation جدید بدون سند، test و migration note اضافه نشود.
- LLM output بدون validator و evidence وارد Neo4j نشود.
- license status «مقدماتی» به «تأییدشده» تبدیل نشود مگر مدرک ثبت شود.
- یک agent در هر working tree؛ اجرای همزمان Codex و Claude Code روی یک checkout ممنوع.
- برای کار موازی از Git worktree/branch جدا استفاده شود و write setها هم پوشانی نداشته باشند.
- raw source، secret و ignored data برای جبران خطای Git به زور add نشوند.
- تغییر تولیدشده توسط عامل باید با diff review شود؛ سبز بودن test به تنهایی کافی نیست.

### جابه جایی میان Codex و Claude Code

هر دو ابزار می توانند پروژه را پیش ببرند، به شرط اینکه source of truth مشترک داشته باشند:

- repository واقعی و Git.
- `PROJECT_STATUS.md` برای وضعیت جاری و نقطه ادامه.
- `PROJECT_ROADMAP.md` برای جهت، فازها و قواعد.
- issue/task ID برای محدوده جلسه.
- test output و diff برای پذیرش.

اگر ابزار عوض شد، عامل جدید ابتدا status/roadmap و Git را می خواند و task قبلی را دوباره حدس نمی زند. اگر task قبلی نیمه کاره است، همان task را تکمیل یا صریحا rollback/abandon می کند؛ task تازه روی آن سوار نمی شود.

### prompt پیشنهادی برای شروع یک جلسه کدنویسی

```text
Repository: /Users/sajjad/MyProjects/mythosgraph

ابتدا pwd، git status، PROJECT_STATUS.md و PROJECT_ROADMAP.md را بخوان.
تغییرات موجود متعلق به کاربرند؛ آن ها را حذف یا overwrite نکن.

Task ID: <شماره و نام task>
Goal: <یک نتیجه مشخص>
Allowed files: <فهرست>
Acceptance criteria: <تست/خروجی قابل اندازه گیری>
Out of scope: <موارد ممنوع در این session>

قبل از edit وضعیت واقعی را خلاصه کن. فقط همین task را انجام بده.
در پایان تست های مرتبط، ruff و git diff --check را اجرا کن و PROJECT_STATUS.md
را با نتایج واقعی و نقطه دقیق ادامه به روز کن. commit یا push نکن مگر صریحا خواسته شود.
```

## 9. تعریف Done برای کل پروژه

MVP زمانی Done است که:

- PDF، XML و TXT با provenance و schema واحد ingest شوند.
- هر answer claim به passage قابل بازیابی وصل باشد.
- مسیرهای چندگامی از گراف واقعی و منبع دار پشتیبانی شوند.
- اختلاف روایت ها به صورت چند claim مستقل نمایش داده شود.
- Vector-only، Graph-only و Hybrid روی benchmark یکسان مقایسه شوند.
- کیفیت citation، relation، latency و cost گزارش تکرارپذیر داشته باشد.
- کد، setup، مجوز داده، محدودیت ها و نمونه ها مستند باشند.
- کاربر بتواند از UI سوال بپرسد و evidence/graph path را باز کند.

تا آن زمان هر خروجی باید با نام فاز و سطح اطمینان درست معرفی شود؛ «دموی کار می کند» معادل «سیستم ارزیابی شده است» نیست.
