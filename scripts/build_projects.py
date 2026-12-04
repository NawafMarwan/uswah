#!/usr/bin/env python3
"""يولّد قسم «المشاريع النوعية» في _src/uswah.html من data/projects.json.

القسم محصور بين العلامتين <!--PROJECTS:START--> و<!--PROJECTS:END-->؛ يُستبدل ما بينهما
في كل تشغيل، فلا تعدّل ذلك الجزء يدويًا. عدّل data/projects.json ثم شغّل هذا السكربت.
بعده يلزم تشفير الصفحة الرئيسية (scripts/protect.py، يشغّله سير العمل تلقائيًا).
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "_src" / "uswah.html"
DATA = ROOT / "data" / "projects.json"
START, END = "<!--PROJECTS:START-->", "<!--PROJECTS:END-->"

# تهريب HTML لكل نص قادم من البيانات (يمنع كسر الصفحة أو حقن وسوم)
e = lambda s: html.escape(str(s), quote=True)

# أيقونة درع «مدعوم» (ذهبية في CSS عبر .sup-badge)
HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.8 4.6 5.7v5.6c0 4.5 3 8.2 7.4 9.9 4.4-1.700 7.400-5.400 7.400-9.900V5.700z"/><path d="m8.4 12 2.5 2.5 4.700-5"/></svg>'


def ar_count(n, one, two, few, many):
    """صيغة العدد بالعربية: مفرد / مثنى / جمع (3–10) / تمييز مفرد (11 فأكثر). مثال: هدفان، 5 أهداف، 12 هدفًا."""
    if n == 1:
        return one
    if n == 2:
        return two
    return f"{n} {few if 3 <= n <= 10 else many}"


def card(i, p):
    """بطاقة مشروع واحد (HTML): الرأس والهدف العام وملخص الأعداد، ثم «تفاصيل المشروع» قابلة للطي."""
    sup = p.get("supported")
    badge = (f'<span class="sup-badge" title="مشروع مدعوم" aria-label="مشروع مدعوم">{HEART}<small>مدعوم</small></span>'
             if sup else "")
    objs, phases, spins = p.get("objectives", []), p.get("phases", []), p.get("spinoffs", [])
    meta = [ar_count(len(objs), "هدف تفصيلي واحد", "هدفان تفصيليان", "أهداف تفصيلية", "هدفًا تفصيليًا")]
    if phases:
        meta.append(ar_count(len(phases), "مرحلة واحدة", "مرحلتان", "مراحل", "مرحلة"))
    if spins:
        meta.append(ar_count(len(spins), "مشروع منبثق واحد", "مشروعان منبثقان", "مشاريع منبثقة", "مشروعًا منبثقًا"))
    out = [f'<article class="proj{" sup" if sup else ""}" id="proj-{e(p["id"])}">']
    out.append(f'<header class="ph"><span class="pn num">{i}</span><h2>{e(p["title"])}</h2>{badge}</header>')
    out.append(f'<p class="pgoal"><b>الهدف العام</b>{e(p["goal"])}</p>')
    out.append('<div class="pmeta">' + "".join(f"<span>{e(m)}</span>" for m in meta) + "</div>")
    body = [f'<section class="pb"><h3>التعريف بالمشروع</h3><p>{e(p["definition"])}</p></section>']
    body.append('<section class="pb"><h3>الأهداف التفصيلية</h3><ol class="pobj">'
                + "".join(f"<li>{e(o)}</li>" for o in objs) + "</ol></section>")
    if phases:
        body.append('<section class="pb"><h3>المراحل</h3><ol class="pphases">' + "".join(
            f'<li><b>{e(ph["title"])}</b><ul>' + "".join(f"<li>{e(x)}</li>" for x in ph["items"]) + "</ul></li>"
            for ph in phases) + "</ol></section>")
    if spins:
        body.append('<section class="pb"><h3>المشاريع المنبثقة</h3><div class="pspin">'
                    + "".join(f"<span>{e(s)}</span>" for s in spins) + "</div></section>")
    tech, admin = p.get("tech_needs", []), p.get("admin_needs", [])
    if tech or admin:
        def needs(title, items, cls):
            return (f'<section class="pb pneeds {cls}"><h3>{title}</h3><ul class="pneed">'
                    + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul></section>")
        body.append('<div class="pneeds-wrap">'
                    + (needs("الاحتياجات الفنية", tech, "tech") if tech else "")
                    + (needs("الاحتياجات الإدارية", admin, "admin") if admin else "") + "</div>")
    out.append('<details class="pd"><summary><span>تفاصيل المشروع</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary><div class="pbody">'
               + "".join(body) + "</div></details>")
    out.append("</article>")
    return "".join(out)


def build():
    """يولّد القسم كاملًا ويستبدله بين العلامتين؛ وإن لم توجدا (أول تشغيل) يُدرج قبل قسم الخطة."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    cards = "\n".join(card(i + 1, p) for i, p in enumerate(data["projects"]))
    sup_n = sum(1 for p in data["projects"] if p.get("supported"))
    main = f'''{START}
<main id="projects" data-page="projects" hidden>
  <div class="wrap">
    <div class="dash-head">
      <div>
        <h1>المشاريع النوعية</h1>
        <p>مبادرات نوعية يسعى المركز إلى تنفيذها في الفترة المقبلة بإذن الله</p>
      </div>
      <span class="sup-badge legend" title="مشروع مدعوم">{HEART}<small>مشروع مدعوم · {sup_n} من {len(data["projects"])}</small></span>
    </div>
    <div class="proj-grid">
{cards}
    </div>
  </div>
</main>
{END}'''
    page = PAGE.read_text(encoding="utf-8")
    if START in page:
        page = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: main, page, flags=re.S)
    else:
        anchor = '<main id="plan" data-page="plan" hidden>'
        assert anchor in page
        page = page.replace(anchor, main + "\n\n" + anchor, 1)
    PAGE.write_text(page, encoding="utf-8")
    print(f"projects: {len(data['projects'])} ({sup_n} مدعومان)")


if __name__ == "__main__":
    build()
