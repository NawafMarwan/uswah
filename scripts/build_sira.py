#!/usr/bin/env python3
"""Builds _src/sira-map.html (the interactive Sira map) from the verified research files.

  data/sira/manifest.json   which research files are published, and the coverage sentence
  data/sira/*.json          events documented from "المكتبة الشاملة" (one file per phase)
  data/sira/places.json     place registry (coordinates, quality) and region labels

Run after changing any of them, then scripts/protect.py (the Action does that) to encrypt the page.

بالعربية — ما هذا الملف؟
  يبني صفحة «خريطة السيرة النبوية التفاعلية» (_src/sira-map.html) من ملفات البحث الموثقة.
  المدخلات:
    - data/sira/manifest.json : أي ملفات الأحداث تُنشر وبأي ترتيب، وجملة التغطية، وقواعد النقل (moves).
    - data/sira/<المرحلة>.json : الأحداث الموثقة من المكتبة الشاملة (ملف لكل مرحلة).
    - data/sira/places*.json   : سجل الأماكن (الإحداثيات ودرجة دقتها) وأسماء الأقاليم.
    - data/sira/books.json و people.json (اختياريان): بطاقات الكتب وتعريفات الأعلام.
    - scripts/sira_template.html : قالب الصفحة (التصميم والسلوك).
    - scripts/vendor/leaflet.*   : مكتبة الخرائط Leaflet تُضمَّن داخل الصفحة (لا تحميل خارجي).
  المخرجات:
    - _src/sira-map.html : الصفحة كاملة (ملف مولَّد — لا تعدّله يدويًا).
    - يحدّث أيضًا أعداد بطاقة الخريطة في الصفحة الرئيسية _src/uswah.html.
  بعده: scripts/protect.py يشفّر الصفحة (يشغّله سير العمل في GitHub تلقائيًا بالأسرار).
  حماية علمية: يرفض البناء أي حدث بأقل من مصدرين، أو مصدر بلا نص منقول/صفحة، أو مكان غير معروف.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # جذر المستودع
D = ROOT / "data" / "sira"                       # مجلد بيانات السيرة
OUT = ROOT / "_src" / "sira-map.html"            # الصفحة الناتجة (قبل التشفير)


def load_places(man):
    """يجمع سجلات الأماكن من كل الملفات المذكورة في manifest (places_files).
    عند تكرار المفتاح يُعتمد أول ملف (setdefault)؛ الأقاليم من أول ملف فيه أقاليم؛ الأسماء البديلة (aliases) تُدمج.
    """
    places, regions, aliases = {}, [], {}
    for name in man.get("places_files", ["places.json"]):
        reg = json.loads((D / name).read_text(encoding="utf-8"))
        for k, v in reg["places"].items():
            places.setdefault(k, v)
        regions = regions or reg.get("regions", [])
        aliases.update(reg.get("aliases", {}))
    return places, regions, aliases


def main():
    # ---- 1) قراءة الأحداث المنشورة بترتيب manifest (ترتيب الملفات = الترتيب الزمني) ----
    man = json.loads((D / "manifest.json").read_text(encoding="utf-8"))
    places, regions, aliases = load_places(man)
    events = []
    for name in man["published"]:
        events += json.loads((D / name).read_text(encoding="utf-8"))["events"]

    # ---- 2) قواعد النقل: وضع أحداث بعد حدث معيّن لضبط التسلسل الزمني بين ملفات البحث (النص لا يتغير) ----
    # Chronological placement across research files: events are moved (text untouched) after a given event.
    for rule in man.get("moves", []):
        ids = rule["ids"]
        moved = [e for e in events if e["id"] in ids]
        events = [e for e in events if e["id"] not in ids]
        pos = next((i for i, e in enumerate(events) if e["id"] == rule["after"]), None)
        if pos is None:
            sys.exit(f"move: unknown anchor {rule['after']}")
        events[pos + 1:pos + 1] = sorted(moved, key=lambda e: ids.index(e["id"]))

    # ---- 3) أي الأماكن تُرسم نقطةً على الخريطة ----
    # Which places are drawn: only those with a point; several "area" places that share one centre
    # (stacked guesses) are not drawn at all. Their names stay in the event text.
    # q: درجة الدقة (exact دقيق / approx تقريبي / area منطقة / none بلا موضع). المنطقة المكررة في مركز واحد مع 3 فأكثر تُخفى
    # لأنها تخمينات متراكبة؛ ويبقى اسمها نصًّا في الحدث.
    centre = {}
    for k, v in places.items():
        if v.get("ll"):
            centre.setdefault(tuple(v["ll"]), []).append(k)
    def drawable(k):
        v = places.get(k)
        if not v or not v.get("ll") or v.get("q") == "none":
            return False
        if v.get("q") == "area" and len(centre[tuple(v["ll"])]) >= 3:
            return False
        return True

    # ---- 4) التحقق العلمي والتقني لكل حدث، وتنظيف الحقول الداخلية قبل النشر ----
    errors, unmapped = [], 0
    for e in events:
        if len(e.get("sources", [])) < 2:                       # شرط: مصدران على الأقل
            errors.append(f"{e['id']}: fewer than 2 sources")
        for s in e.get("sources", []):
            if not s.get("quote") or not s.get("page"):          # شرط: نص منقول + رقم صفحة لكل مصدر
                errors.append(f"{e['id']}: source without quote/page")
        names = e.get("place_names_ar") or {}
        ids = [aliases.get(p, p) for p in e.get("places", [])]
        rt = [aliases.get(p, p) for p in e.get("route", [])]
        for p in ids + rt:
            if p not in places:                                  # شرط: كل مكان معرَّف في السجل
                errors.append(f"{e['id']}: unknown place '{p}'")
        shown = [p for p in dict.fromkeys(ids) if drawable(p)]
        e["hidden_places"] = [places[p]["ar"] if p in places else p for p in dict.fromkeys(ids) if p in places and not drawable(p)]
        unmapped += len(e["hidden_places"])
        e["places"] = shown
        e["route"] = [p for p in rt if drawable(p)]
        e.pop("place_names_ar", None)    # حقل عمل للباحث، لا يُنشر
        e.pop("internal_notes", None)    # الأقوال المرجوحة والملاحظات الداخلية: لا تظهر في الواجهة
    if errors:
        sys.exit("\n".join(errors))      # فشل البناء عمدًا: لا يُنشر حدث غير موثق
    # ---- 5) تجميع البيانات المضمّنة في الصفحة (الأماكن المستعملة فقط، وحقول محددة) ----
    used = {p for e in events for p in list(e["places"]) + list(e["route"])}
    keep = ("ar", "kind", "ll", "q", "r", "minz", "modern", "bilady", "bilady_quote")
    data = {
        "events": events,
        "places": {k: {f: v[f] for f in keep if f in v} for k, v in places.items() if k in used},
        "regions": regions,
        "meta": {"coverage": man.get("coverage", ""), "count": len(events)},
    }
    # optional reference data: book cards and people definitions (data/sira/books.json, people.json)
    # بطاقات الكتب المستعملة فعلًا، وتعريفات الأعلام الظاهرين في الأحداث مع فهرس الأسماء البديلة → المفتاح.
    books, people, idx = {}, {}, {}
    if (D / "books.json").exists():
        books = json.loads((D / "books.json").read_text(encoding="utf-8"))
        used_books = {str(s["book_id"]) for e in events for s in e["sources"]}
        data["books"] = {k: v for k, v in books.items() if k in used_books}
    if (D / "people.json").exists():
        people = json.loads((D / "people.json").read_text(encoding="utf-8"))
        for key, v in people.items():
            for alias in [v.get("name", "")] + list(v.get("aliases", [])):
                if alias:
                    idx[alias] = key
        shown = {n for e in events for n in e.get("key_people", [])}
        keep_keys = {idx[n] for n in shown if n in idx}
        data["people"] = {k: v for k, v in people.items() if k in keep_keys}
        data["people_index"] = {n: idx[n] for n in sorted(shown) if n in idx}   # sorted: ثبات الناتج بين البناءات (المجموعة set ترتيبها عشوائي)
    # ---- 6) تركيب الصفحة: القالب + Leaflet + الشعار (من الصفحة الرئيسية) + البيانات ----
    tpl = (ROOT / "scripts" / "sira_template.html").read_text(encoding="utf-8")
    page = (ROOT / "_src" / "uswah.html").read_text(encoding="utf-8")
    logo = re.search(r'--logo:url\("(data:image/png;base64,[^"]+)"\)', page).group(1)   # الشعار مصدره الوحيد _src/uswah.html
    # "</" تُهرَّب حتى لا يُغلق نصٌّ في البيانات وسم <script> مبكرًا
    seed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (tpl.replace("__LEAFLET_CSS__", (ROOT / "scripts/vendor/leaflet.css").read_text(encoding="utf-8"))
               .replace("__LEAFLET_JS__", (ROOT / "scripts/vendor/leaflet.js").read_text(encoding="utf-8").replace("</script", "<\\/script"))
               .replace("__LOGO__", logo).replace("__SEED__", seed))
    OUT.write_text(html, encoding="utf-8")
    # ---- 7) مزامنة أعداد بطاقة الخريطة في الصفحة الرئيسية (الأحداث / الأعلام / الكتب) ----
    # keep the map card on the home page in step with the data (events / people / books)
    home = ROOT / "_src" / "uswah.html"
    if home.exists():
        h = home.read_text(encoding="utf-8")
        h2 = re.sub(r'(<b class="num" id="mapEvN">)\d+(</b>)', rf"\g<1>{len(data['events'])}\g<2>", h)
        h2 = re.sub(r'(<li><b class="num">)\d+(</b> علمًا معرَّفًا)', rf"\g<1>{len(data.get('people', {}))}\g<2>", h2)
        h2 = re.sub(r'(<li><b class="num">)\d+(</b> كتب سيرة)', rf"\g<1>{len(data.get('books', {}))}\g<2>", h2)
        if h2 != h:
            home.write_text(h2, encoding="utf-8")
    print(f"✓ {OUT.relative_to(ROOT)}: {len(events)} events, {len(data['places'])} places drawn, {unmapped} place mentions kept as text only, {len(html):,} bytes")


if __name__ == "__main__":
    main()
