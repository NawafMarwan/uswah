# خريطة الكود — موقع مركز أسوة

دليل مختصر لمن يريد تعديل الموقع: أين يوجد كل شيء، وما الذي يُولَّد آليًّا، وبأي ترتيب يُبنى.
الموقع ثابت (HTML/CSS/JS)، ويُنشر على GitHub Pages من الفرع `main`، ونطاقه `uswah.sa`.

## 1) القاعدة الذهبية: عدّل المصدر لا الناتج

| تريد تعديل… | عدّل هذا الملف | ثم شغّل | الملف الناتج (لا تعدّله يدويًّا) |
|---|---|---|---|
| الصفحة الرئيسية، لوحة الأثر، خطة النشر، دورة الحياة، بطاقة المبادرة | `_src/uswah.html` | سير العمل يشفّرها (`protect.py`) | `assets/enc/uswah.bin` |
| صفحة المشاريع النوعية | `data/projects.json` | `python3 scripts/build_projects.py` | الجزء بين `<!--PROJECTS:START-->` و `<!--PROJECTS:END-->` في `_src/uswah.html` |
| أحداث خريطة السيرة وأماكنها | `data/sira/*.json` | `python3 scripts/build_sira.py` | `_src/sira-map.html` ← `assets/enc/sira-map.bin` |
| تصميم خريطة السيرة وسلوكها | `scripts/sira_template.html` | `python3 scripts/build_sira.py` | `_src/sira-map.html` |
| دروس الأكاديمية وأسئلتها | `data/academy.json` | `python3 scripts/build_academy.py` (يحتاج `pip install segno`) | `academy/index.html` و `uswah-academy.html` |
| تصميم الأكاديمية وسلوكها | `scripts/academy_template.html` | `python3 scripts/build_academy.py` | `academy/index.html` |
| حدود الجزيرة في خريطة الأكاديمية | `data/geo/arabia.json` | `python3 scripts/build_academy.py` | `academy/index.html` |
| خطة نشر المحتوى (المستقلة) | `_src/content_plan.html` (التصميم) و `data/plan.json` (البيانات) | سير العمل | `assets/enc/content_plan.bin` |
| نموذج اقتراح مبادرة (عام) | `initiatives/index.html` مباشرة | لا شيء | — |
| استقبال المقترحات في جدول Google | `scripts/initiatives_apps_script.gs` | يُلصق في Apps Script ويُعاد نشره يدويًّا | — |

## 2) صفحات الدخول (المغلفات)

هذه الملفات **مولَّدة** من `scripts/protect.py`، وكلها صفحة دخول واحدة تفتح ملفًا مشفّرًا:
`index.html`، `uswah.html`، `stats/`، `plan/`، `projects/`، `lifecycle/`، `initiative-card/`، `content_plan.html`، `sira-map.html`.

- إن عدّلت شكل صفحة الدخول ففي `protect.py` (الثابت `WRAPPER`)، ثم شغّل:
  `python3 scripts/protect.py --wrappers-only` (يعيد كتابة المغلفات فقط، دون تشفير ودون أسرار).
- **لا تشغّل التشفير الكامل محليًّا.** كلمات المرور في أسرار GitHub فقط
  (`SITE_USER` و `SITE_PASSWORD` و `SITE_USER2` و `SITE_PASSWORD2`)، ولا تُكتب في أي ملف.

## 3) التحديث اليومي التلقائي (`.github/workflows/update-stats.yml`)

يعمل يوميًّا، أو يدويًّا من تبويب Actions، بهذا الترتيب:

1. `fetch_stats.py`: يجلب أرقام المنصات إلى `data/stats.json`، ثم يضمّنها مع `data/plan.json` في كتلة `seed` داخل الصفحات المصدر.
2. `make_report.py`: يولّد تقرير PDF الشهري في `reports/` إن حان موعده.
3. `protect.py`: يشفّر الصفحات المصدر إلى `assets/enc/*.bin` بالأسرار. إن غابت الأسرار يتخطى الخطوة وتبقى الملفات السابقة.
4. رفع التغييرات إلى `main`، ثم ينشرها GitHub Pages.

## 4) ترتيب البناء اليدوي بعد التعديل

```
python3 scripts/build_projects.py      # إن تغيّر data/projects.json
python3 scripts/build_sira.py          # إن تغيّرت بيانات/قالب الخريطة (يحدّث أيضًا أعداد بطاقة الخريطة في _src/uswah.html)
python3 scripts/build_academy.py       # إن تغيّرت الأكاديمية
python3 scripts/protect.py --wrappers-only   # فقط إن تغيّر WRAPPER في protect.py
```

بعدها يشغَّل سير العمل ليشفّر الصفحات وينشرها.

## 5) تحذيرات مهمة

- **العلامات النائبة في القوالب** هي الكلمات المحاطة بشرطتين سفليتين من الجهتين، مثل علامة البيانات وعلامة الشعار. يستبدلها البناء بمحتوى ضخم. لا تكتب اسم علامة منها داخل تعليق في قالب، وإلا حُقن المحتوى في التعليق.
- **بيانات السيرة علمية:** لا يُضاف حدث إلا بمصدرين على الأقل من المكتبة الشاملة، ولكل مصدر نص منقول بحروفه ورقم صفحة. `build_sira.py` يرفض البناء إن نقص ذلك.
- **السمة الفاتحة والداكنة** محفوظة في المفتاح `uswah.theme` في متصفح الزائر، وهو مشترك بين كل الصفحات.
- **سكربت القائمة المنسدلة** للشاشات الضيقة مكرر عمدًا في عدة صفحات، لأن كل صفحة ملف مستقل. إن عدّلته فعدّله في كل نسخه.
- **حقل `website` المخفي** في نموذج المبادرات فخّ للروبوتات، فلا تحذفه.

## 6) ملفات أخرى

- `scripts/vendor/`: مكتبة Leaflet للخرائط، تُضمَّن داخل الصفحات.
- `assets/brand/` و `assets/fonts/` و `assets/designs/`: الشعار والخطوط والتصاميم.
- `docs/academy_*.md`: أفكار وخطط تطوير الأكاديمية، وهي وثائق لا تؤثر في الموقع.
