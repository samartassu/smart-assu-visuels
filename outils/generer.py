#!/usr/bin/env python3
"""Génère les visuels SMART-ASSU (post 1080x1080, story 1080x1920) à partir d'un fichier JSON.

Usage : python3 outils/generer.py semaine.json DOSSIER_SORTIE

Le JSON est une liste d'objets :
{
  "fichier": "2026-12-21-post-auto-resilie.jpg",   # .jpg pour les posts (TikTok refuse le PNG), .png pour les stories
  "format": "post" | "story",
  "etiquette": "Assurance auto",           # petite pastille au-dessus du titre
  "titre": "Résilié par votre assureur ?",  # 2 à 6 mots
  "sous_titre": "Nous vous trouvons ...",   # une phrase courte (facultatif)
  "puces": ["Résiliés", "Malussés", "VTC"], # facultatif, 2 à 3 mots-clés
  "icone": "car",                           # nom d'un fichier de outils/icones (sans .svg)
  "cta": "Devis gratuit en 5 minutes",      # facultatif
  "accent": "orange"                        # orange | vert | bleu | rose | violet (facultatif)
}
Nécessite Google Chrome (ou Chromium) en mode headless.
"""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
MARINE = "#29296B"
ACCENTS = {
    "orange": ("#F7941D", "#FDEBD6", "#C46A00"),
    "vert": ("#22A06B", "#DDF3E8", "#16774E"),
    "bleu": ("#2F80ED", "#DCEAFD", "#1F5FB8"),
    "rose": ("#E5577A", "#FBE1E8", "#B53459"),
    "violet": ("#7B61FF", "#E9E4FF", "#5640C9"),
}
CTA = "#F7941D"


def icone_svg(nom, couleur):
    chemin = os.path.join(ICI, "icones", nom + ".svg")
    if not os.path.exists(chemin):
        chemin = os.path.join(ICI, "icones", "shield-check.svg")
    svg = open(chemin, encoding="utf-8").read()
    svg = svg.replace('width="24"', 'width="100%"').replace('height="24"', 'height="100%"')
    svg = svg.replace('stroke-width="2"', 'stroke-width="1.6"')
    return svg.replace("currentColor", couleur)


def page(v):
    story = v.get("format") == "story"
    w, h = (1080, 1920) if story else (1080, 1080)
    acc, acc_clair, acc_fonce = ACCENTS.get(v.get("accent", "orange"), ACCENTS["orange"])
    e = lambda k: html.escape(v.get(k, "") or "")
    puces = v.get("puces") or []
    puces_html = (
        '<div class="puces">' + ' <span class="pt">•</span> '.join(html.escape(p) for p in puces) + "</div>"
        if puces else ""
    )
    cta = f'<div class="cta">{e("cta")}</div>' if v.get("cta") else ""
    sous = f'<div class="sous">{e("sous_titre")}</div>' if v.get("sous_titre") else ""
    poli = "file://" + os.path.join(ICI, "polices")
    logo = "file://" + os.path.join(ICI, "logo.png")
    ic = icone_svg(v.get("icone", "shield-check"), MARINE)
    badge = icone_svg("shield-check", acc)
    if story:
        geo = dict(logo_top=230, logo_w=190, contenu_top=520, titre=118, sous=40, illu_top=1040, illu=380,
                   bas="bottom:220px;", cta_w="100%", cta_fs=52, cta_h=140)
    else:
        geo = dict(logo_top=56, logo_w=150, contenu_top=250, titre=84, sous=30, illu_top=470, illu=300,
                   bas="bottom:150px;", cta_w="auto", cta_fs=36, cta_h=106)
    illu_left = (w - geo["illu"]) // 2 if story else w - geo["illu"] - 70
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:P;font-weight:500;src:url({poli}/poppins-latin-500-normal.woff2)}}
@font-face{{font-family:P;font-weight:600;src:url({poli}/poppins-latin-600-normal.woff2)}}
@font-face{{font-family:P;font-weight:700;src:url({poli}/poppins-latin-700-normal.woff2)}}
@font-face{{font-family:P;font-weight:800;src:url({poli}/poppins-latin-800-normal.woff2)}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{w}px;height:{h}px;overflow:hidden}}
body{{background:#F9F6F1;font-family:P,sans-serif;position:relative;color:{MARINE}}}
.rond1{{position:absolute;right:-{w*0.42:.0f}px;top:-{w*0.42:.0f}px;width:{w*0.9:.0f}px;height:{w*0.9:.0f}px;border-radius:50%;background:{acc_clair}}}
.rond2{{position:absolute;left:-{w*0.3:.0f}px;bottom:-{w*0.3:.0f}px;width:{w*0.66:.0f}px;height:{w*0.66:.0f}px;border-radius:50%;background:#E2EBFA}}
.logo{{position:absolute;left:{80 if story else 64}px;top:{geo['logo_top']}px;width:{geo['logo_w']}px}}
.contenu{{position:absolute;left:{80 if story else 72}px;top:{geo['contenu_top']}px;width:{w-160 if story else 560}px}}
.etiq{{display:inline-block;background:{acc_clair};color:{acc_fonce};font-weight:500;font-size:{36 if story else 28}px;padding:{14 if story else 12}px {38 if story else 32}px;border-radius:60px;margin-bottom:{22 if story else 18}px}}
.titre{{font-weight:700;font-size:{geo['titre']}px;line-height:1.08;letter-spacing:-1px}}
.sous{{font-weight:500;font-size:{geo['sous']}px;line-height:1.45;color:#45457E;margin-top:{26 if story else 22}px}}
.illu{{position:absolute;left:{illu_left}px;top:{geo['illu_top']}px;width:{geo['illu']}px;height:{geo['illu']}px;border-radius:50%;background:#FFFFFF;box-shadow:0 20px 60px rgba(41,41,107,.10);display:flex;align-items:center;justify-content:center}}
.illu .ic{{width:58%;height:58%}}
.badge{{position:absolute;right:-6%;top:-6%;width:36%;height:36%;background:#fff;border-radius:50%;padding:5%;box-shadow:0 8px 24px rgba(0,0,0,.08)}}
.bas{{position:absolute;left:{80 if story else 72}px;right:{80 if story else 72}px;{geo['bas']}}}
.puces{{font-weight:500;font-size:{42 if story else 30}px;margin-bottom:{36 if story else 24}px}}
.pt{{color:{acc};padding:0 10px}}
.cta{{display:inline-flex;align-items:center;justify-content:center;width:{geo['cta_w']};height:{geo['cta_h']}px;padding:0 54px;background:{CTA};color:#fff;font-weight:700;font-size:{geo['cta_fs']}px;border-radius:80px;white-space:nowrap;box-shadow:0 14px 30px rgba(247,148,29,.30)}}
.pied{{position:absolute;left:{80 if story else 76}px;bottom:{90 if story else 56}px;font-weight:500;font-size:{32 if story else 26}px;color:#45457E}}
</style></head><body>
<div class="rond1"></div><div class="rond2"></div>
<img class="logo" src="{logo}">
<div class="contenu"><div class="etiq">{e('etiquette')}</div><div class="titre">{e('titre')}</div>{sous}</div>
<div class="illu"><div class="ic">{ic}</div><div class="badge">{badge}</div></div>
<div class="bas">{puces_html}{cta}</div>
<div class="pied">smart-assu.fr · Courtier en assurance</div>
</body></html>""", w, h


def chrome():
    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(c):
            return shutil.which(c)
    sys.exit("Chrome/Chromium introuvable")


def main():
    visuels = json.load(open(sys.argv[1], encoding="utf-8"))
    sortie = os.path.abspath(sys.argv[2])
    os.makedirs(sortie, exist_ok=True)
    exe = chrome()
    with tempfile.TemporaryDirectory() as tmp:
        for v in visuels:
            doc, w, h = page(v)
            f = os.path.join(tmp, "p.html")
            open(f, "w", encoding="utf-8").write(doc)
            dest = os.path.join(sortie, v["fichier"])
            jpeg = dest.lower().endswith((".jpg", ".jpeg"))
            capture = os.path.join(tmp, "capture.png") if jpeg else dest
            subprocess.run([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            "--allow-file-access-from-files", "--virtual-time-budget=3000",
                            f"--window-size={w},{h}", f"--screenshot={capture}", "file://" + f],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
            if jpeg:  # TikTok refuse le PNG : les posts sont enregistrés en JPEG
                from PIL import Image
                Image.open(capture).convert("RGB").save(dest, quality=92)
            print("ok", dest)


if __name__ == "__main__":
    main()
