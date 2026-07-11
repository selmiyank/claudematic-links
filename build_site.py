#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_site.py — GÖREV 2
data/affiliate_links.json → GitHub Pages statik sitesi (docs/ klasörü).

Kullanım (repo: claudematic-links köküne kopyala):
    python build_site.py            # sadece üret
    python build_site.py --push     # üret + git commit + push (Pages yayına girer)
    python build_site.py --watch    # affiliate_links.json değişince otomatik üret+push

Repo kurulumu (bir kere):
    gh repo create claudematic-links --public
    GitHub → Settings → Pages → Source: main branch /docs klasörü
"""
import argparse
import hashlib
import io
import json
import subprocess
import sys
import time
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

BURASI = Path(__file__).parent
DATA = BURASI / "data" / "affiliate_links.json"
DOCS = BURASI / "docs"

# ---------------------------------------------------------------- kanal kimlikleri
KANALLAR = {
    "FLYNX": {"lang": "en", "renk": "#CF142B", "renk2": "#8F0E1E",
              "nis": "AI & Freelance", "slogan": "Work smarter with AI"},
    "KRYNX": {"lang": "no", "renk": "#003087", "renk2": "#BA0C2F",
              "nis": "Skatt & Frilans", "slogan": "Smartere økonomi for frilansere"},
    "VYNOX": {"lang": "fr", "renk": "#002395", "renk2": "#ED2939",
              "nis": "Finances personnelles", "slogan": "Maîtrisez vos finances"},
    "ZYLUX": {"lang": "sv", "renk": "#006AA7", "renk2": "#FECC02",
              "nis": "FIRE & Investeringar", "slogan": "Din väg till ekonomisk frihet"},
    "PRYZM": {"lang": "nl", "renk": "#FF4F00", "renk2": "#21468B",
              "nis": "Hypotheek & ZZP", "slogan": "Slimmer met je geld"},
}

# Kanal başına, kendi dilinde arayüz metinleri + YASAL affiliate disclosure.
METIN = {
    "en": {
        "back": "All channels", "links_h": "Recommended tools & resources",
        "yt": "Watch on YouTube",
        "disclosure_h": "Affiliate disclosure",
        "disclosure": "Some links on this page are affiliate links. If you make a "
                      "qualifying purchase through them, we may earn a commission at "
                      "no extra cost to you. We only recommend products we believe "
                      "are genuinely useful.",
    },
    "no": {
        "back": "Alle kanaler", "links_h": "Anbefalte verktøy og ressurser",
        "yt": "Se på YouTube",
        "disclosure_h": "Affiliate-erklæring",
        "disclosure": "Noen av lenkene på denne siden er affiliate-lenker. Hvis du "
                      "kjøper noe via dem, kan vi motta en provisjon uten ekstra "
                      "kostnad for deg. Vi anbefaler kun produkter vi mener er "
                      "genuint nyttige.",
    },
    "fr": {
        "back": "Toutes les chaînes", "links_h": "Outils et ressources recommandés",
        "yt": "Voir sur YouTube",
        "disclosure_h": "Divulgation d'affiliation",
        "disclosure": "Certains liens de cette page sont des liens d'affiliation. "
                      "Si vous effectuez un achat via ces liens, nous pouvons "
                      "percevoir une commission, sans coût supplémentaire pour vous. "
                      "Nous ne recommandons que des produits que nous jugeons "
                      "réellement utiles.",
    },
    "sv": {
        "back": "Alla kanaler", "links_h": "Rekommenderade verktyg och resurser",
        "yt": "Titta på YouTube",
        "disclosure_h": "Affiliate-information",
        "disclosure": "Vissa länkar på den här sidan är affiliatelänkar. Om du gör "
                      "ett köp via dem kan vi få en provision utan extra kostnad "
                      "för dig. Vi rekommenderar endast produkter som vi anser vara "
                      "genuint användbara.",
    },
    "nl": {
        "back": "Alle kanalen", "links_h": "Aanbevolen tools en bronnen",
        "yt": "Bekijk op YouTube",
        "disclosure_h": "Affiliate-vermelding",
        "disclosure": "Sommige links op deze pagina zijn affiliate-links. Als je via "
                      "deze links iets koopt, kunnen wij een commissie ontvangen "
                      "zonder extra kosten voor jou. We bevelen alleen producten aan "
                      "die we echt nuttig vinden.",
    },
}

CSS = """
:root{--ink:#0E1116;--paper:#F6F5F1;--soft:#6B7280;--card:#FFFFFF;
--radius:14px;font-size:16px}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',system-ui,sans-serif;background:var(--paper);
color:var(--ink);line-height:1.6}
.band{display:flex;height:8px}.band span{flex:1}
.wrap{max-width:960px;margin:0 auto;padding:0 20px}
header.site{padding:56px 0 40px}
h1{font-family:'Archivo Black',sans-serif;font-size:clamp(2rem,6vw,3.4rem);
letter-spacing:-.02em;line-height:1.05}
.sub{color:var(--soft);margin-top:12px;max-width:52ch}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));
gap:18px;padding:8px 0 64px}
.kart{display:block;background:var(--card);border-radius:var(--radius);
padding:26px 24px 22px;text-decoration:none;color:var(--ink);
border-top:6px solid var(--k);box-shadow:0 1px 3px rgba(14,17,22,.08);
transition:transform .15s ease,box-shadow .15s ease}
.kart:hover{transform:translateY(-3px);box-shadow:0 8px 24px rgba(14,17,22,.12)}
.kart:focus-visible{outline:3px solid var(--k);outline-offset:3px}
.kart .ad{font-family:'Archivo Black',sans-serif;font-size:1.5rem;color:var(--k)}
.kart .nis{font-size:.85rem;text-transform:uppercase;letter-spacing:.08em;
color:var(--soft);margin-top:4px}
.kart .slogan{margin-top:12px;font-size:.95rem}
.geri{display:inline-block;margin:28px 0 0;color:var(--soft);
text-decoration:none;font-size:.9rem}
.geri:hover{color:var(--ink)}
.kanal-hero{padding:40px 0 28px;border-bottom:1px solid #E5E3DC}
.kanal-hero h1{color:var(--k)}
.linkler{padding:32px 0 24px}
.linkler h2{font-family:'Archivo Black',sans-serif;font-size:1.15rem;
margin-bottom:18px}
.link-kart{display:block;background:var(--card);border-radius:var(--radius);
padding:18px 20px;margin-bottom:12px;text-decoration:none;color:var(--ink);
border-left:5px solid var(--k);box-shadow:0 1px 3px rgba(14,17,22,.07);
transition:transform .12s ease}
.link-kart:hover{transform:translateX(4px)}
.link-kart:focus-visible{outline:3px solid var(--k);outline-offset:2px}
.link-kart .t{font-weight:700}
.link-kart .d{color:var(--soft);font-size:.92rem;margin-top:2px}
.disclosure{background:#EDEBE4;border-radius:var(--radius);padding:18px 20px;
font-size:.85rem;color:#4B5563;margin:8px 0 56px}
.disclosure b{display:block;margin-bottom:4px;color:var(--ink)}
footer{padding:24px 0 40px;color:var(--soft);font-size:.8rem}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

HEAD = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;700&display=swap" rel="stylesheet">
<style>{css}</style></head><body>"""


def bant() -> str:
    ic = "".join(
        f'<span style="background:{k["renk"]}"></span>' for k in KANALLAR.values()
    )
    return f'<div class="band">{ic}</div>'


def index_html() -> str:
    kartlar = ""
    for ad, k in KANALLAR.items():
        kartlar += (
            f'<a class="kart" style="--k:{k["renk"]}" href="{ad.lower()}.html">'
            f'<div class="ad">{ad}</div><div class="nis">{k["nis"]} · '
            f'{k["lang"].upper()}</div><div class="slogan">{k["slogan"]}</div></a>'
        )
    return (
        HEAD.format(lang="en", title="CLAUDEMATIC Channels", css=CSS)
        + bant()
        + '<div class="wrap"><header class="site"><h1>Five channels.<br>'
          'Five languages.<br>One goal: your money, smarter.</h1>'
          '<p class="sub">Short, sharp videos on money, tax and freelancing — '
          'each channel in its own language. Pick yours.</p></header>'
        + f'<main class="grid">{kartlar}</main>'
        + '<footer>© CLAUDEMATIC · Affiliate disclosures on each channel page.'
          '</footer></div>'
        + bant() + "</body></html>"
    )


def kanal_html(ad: str, linkler: list[dict]) -> str:
    k = KANALLAR[ad]
    m = METIN[k["lang"]]
    link_html = ""
    for l in linkler:
        link_html += (
            f'<a class="link-kart" style="--k:{k["renk"]}" href="{l["url"]}" '
            f'rel="sponsored noopener" target="_blank">'
            f'<div class="t">{l.get("ad", l["url"])}</div>'
            f'<div class="d">{l.get("aciklama", "")}</div></a>'
        )
    yt = ""
    if k.get("youtube"):
        yt = (f'<p style="margin-top:14px"><a href="{k["youtube"]}" '
              f'style="color:{k["renk"]};font-weight:700">▶ {m["yt"]}</a></p>')
    return (
        HEAD.format(lang=k["lang"], title=f'{ad} — {k["nis"]}', css=CSS)
        + bant()
        + f'<div class="wrap" style="--k:{k["renk"]}">'
          f'<a class="geri" href="index.html">← {m["back"]}</a>'
          f'<header class="kanal-hero"><h1>{ad}</h1>'
          f'<p class="sub">{k["slogan"]} · {k["nis"]}</p>{yt}</header>'
          f'<main class="linkler"><h2>{m["links_h"]}</h2>{link_html}</main>'
          f'<div class="disclosure"><b>{m["disclosure_h"]}</b>{m["disclosure"]}'
          f'</div></div>'
        + bant() + "</body></html>"
    )


def uret() -> None:
    DOCS.mkdir(exist_ok=True)
    veri = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
    # YouTube linklerini varsa kanallara ekle
    for ad, kayit in veri.items():
        if ad in KANALLAR and isinstance(kayit, dict) and kayit.get("youtube"):
            KANALLAR[ad]["youtube"] = kayit["youtube"]
    (DOCS / "index.html").write_text(index_html(), encoding="utf-8")
    for ad in KANALLAR:
        kayit = veri.get(ad, {})
        linkler = kayit.get("linkler", []) if isinstance(kayit, dict) else kayit
        (DOCS / f"{ad.lower()}.html").write_text(
            kanal_html(ad, linkler), encoding="utf-8"
        )
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    print(f"✅ Site üretildi → {DOCS} (index + {len(KANALLAR)} kanal sayfası)")


def push() -> None:
    for cmd in (
        ["git", "add", "-A"],
        ["git", "commit", "-m", f"site: otomatik yeniden üretim {time.strftime('%Y-%m-%d %H:%M')}"],
        ["git", "push"],
    ):
        r = subprocess.run(cmd, cwd=BURASI, capture_output=True, text=True)
        if r.returncode != 0 and "nothing to commit" not in (r.stdout + r.stderr):
            print(f"⚠️ git hatası: {' '.join(cmd)}\n{r.stderr.strip()}")
            return
    print("🚀 Push tamam — GitHub Pages 1-2 dk içinde güncellenir.")


def izle() -> None:
    """affiliate_links.json değişince otomatik üret + push (GÖREV 2.5)."""
    print("👀 affiliate_links.json izleniyor (Ctrl+C ile çık)...")
    son = ""
    while True:
        try:
            h = hashlib.md5(DATA.read_bytes()).hexdigest() if DATA.exists() else ""
            if h and h != son:
                if son:  # ilk turda sadece kaydet
                    print("♻️ Değişiklik algılandı, site yeniden üretiliyor...")
                    uret()
                    push()
                son = h
        except Exception as e:
            print(f"izleme hatası: {e}")
        time.sleep(30)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args()
    if args.watch:
        uret()
        izle()
    else:
        uret()
        if args.push:
            push()
