"""
Veille Fiscalité · Comptabilité · Audit — Air Digital Vision
Récupère chaque matin les publications officielles, article par article
(jamais la page d'accueil d'un site), et met à jour data.json.

Règles :
- uniquement des liens vers une publication précise ;
- si une source ne répond pas, on garde ses derniers articles connus
  (au lieu d'afficher un lien générique) ;
- dédoublonnage par lien, tri du plus récent au plus ancien ;
- l'e-mail ne contient que les NOUVELLES publications depuis la veille.
"""
import os
import json
import re
import time
import urllib.request
from datetime import datetime, timedelta
from urllib.parse import urlparse

import feedparser
import resend

RESEND_API_KEY = os.environ.get("RESEND_API_KEY")
EMAIL_DESTINATAIRE = os.environ.get("EMAIL_DESTINATAIRE")
if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY

FICHIER = "data.json"
FENETRE_JOURS = 90          # on garde les publications des 90 derniers jours
MAX_PAR_SOURCE = 15

# Séries BOFiP suivies (IR, BNC, BIC, IS, TVA, CF, IF, ENR, RPPM, CVAE...)
BOFIP_SERIES = (
    "IR:BNC:BIC:IS:TVA:CF:IF:ENR:RPPM:PAT:TCA:TPS:RSA:INT:CVAE:REC:CTX:SJ:DJC:ANNX"
)

SOURCES = [
    {
        "source": "BOFiP-Impôts (DGFiP)",
        "categorie": "Fiscalité",
        "urls": [
            # Fil « Actualités » : ne signale que les évolutions doctrinales
            f"https://bofip.impots.gouv.fr/bofip/ext/rss.xml?actualites=1&series={BOFIP_SERIES}&maxR=25&maxJ=45",
            "https://bofip.impots.gouv.fr/bofip/ext/rss.xml?actualites=1&maxR=25&maxJ=45",
        ],
    },
    {
        "source": "Autorité des normes comptables (ANC)",
        "categorie": "Comptabilité",
        "urls": ["https://www.anc.gouv.fr/rss.xml"],
    },
    {
        "source": "Haute autorité de l'audit (H2A)",
        "categorie": "Audit",
        "urls": ["https://h2a-france.org/feed/"],
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ADV-Veille/1.0; +https://airdigitalvision.org)",
    "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8",
}


def nettoyer(texte, limite=260):
    if not texte:
        return ""
    t = re.sub(r"<[^>]+>", " ", texte)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    t = " ".join(t.split())
    return t[:limite].rsplit(" ", 1)[0] + "…" if len(t) > limite else t


def date_entree(entry):
    st = entry.get("published_parsed") or entry.get("updated_parsed")
    if st:
        return datetime(*st[:6])
    # BOFiP : la date figure dans la description (« publié le 21/12/2026 »)
    m = re.search(r"publié le (\d{2}/\d{2}/20\d{2})", entry.get("summary") or entry.get("description") or "")
    if m:
        return datetime.strptime(m.group(1), "%d/%m/%Y")
    # … ou dans l'identifiant (…-20261125)
    m = re.search(r"-(20\d{6})\b", entry.get("link", ""))
    if m:
        return datetime.strptime(m.group(1), "%Y%m%d")
    return None


def est_article(lien):
    """Refuse les liens qui pointent vers la racine d'un site."""
    try:
        p = urlparse(lien)
    except Exception:
        return False
    return p.scheme in ("http", "https") and p.path not in ("", "/")


def lire_flux(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return feedparser.parse(r.read())


def charger_existant():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else data.get("articles", [])
    except Exception:
        return []


anciens = charger_existant()
liens_connus = {a.get("lien") for a in anciens}
limite = datetime.now() - timedelta(days=FENETRE_JOURS)
articles = []

for src in SOURCES:
    trouves = []
    for url in src["urls"]:
        try:
            feed = lire_flux(url)
        except Exception as e:
            print(f"[{src['source']}] échec {url[:70]}… : {e}")
            continue
        for e in feed.entries:
            lien = (e.get("link") or "").strip()
            titre = nettoyer(e.get("title"), 300)
            if not titre or not est_article(lien):
                continue
            d = date_entree(e)
            if d and d < limite:
                continue
            resume = re.sub(r"\s*\(identifiant juridique [^)]*\)", "", e.get("summary") or e.get("description") or "")
            resume = nettoyer(resume)
            if resume.lower().strip(" .…") == titre.lower().strip(" .…"):
                resume = ""
            trouves.append({
                "source": src["source"],
                "categorie": src["categorie"],
                "titre": titre,
                "lien": lien,
                "date": d.strftime("%d/%m/%Y") if d else datetime.now().strftime("%d/%m/%Y"),
                "resume": resume,
            })
        if trouves:
            break  # le premier flux qui répond suffit
        time.sleep(1)

    if trouves:
        print(f"[{src['source']}] {len(trouves)} publication(s)")
        articles.extend(trouves[:MAX_PAR_SOURCE])
    else:
        # Source muette : on conserve ses derniers articles réels, jamais un lien générique
        gardes = [a for a in anciens if a.get("source") == src["source"] and est_article(a.get("lien", ""))]
        print(f"[{src['source']}] aucune réponse, {len(gardes)} article(s) conservé(s)")
        articles.extend(gardes)

# Dédoublonnage + tri
vus, uniques = set(), []
for a in articles:
    if a["lien"] in vus:
        continue
    vus.add(a["lien"])
    uniques.append(a)


def cle(a):
    try:
        return datetime.strptime(a["date"], "%d/%m/%Y")
    except Exception:
        return datetime.min


uniques.sort(key=cle, reverse=True)
nouveaux = [a for a in uniques if a["lien"] not in liens_connus]
for a in uniques:
    a.pop("impact_pratique", None)

print(f"Total : {len(uniques)} publication(s), dont {len(nouveaux)} nouvelle(s)")

with open(FICHIER, "w", encoding="utf-8") as f:
    json.dump(uniques, f, ensure_ascii=False, indent=2)

# E-mail : uniquement les nouveautés
if nouveaux and RESEND_API_KEY and EMAIL_DESTINATAIRE:
    jour = datetime.now().strftime("%d/%m/%Y")
    html = "<div style='font-family: Inter, Arial, sans-serif; color: #000D3A; background: #FBFBFB; padding: 16px;'>"
    html += "<p style='font-size: 11px; letter-spacing: 2px; color: #0259F5; margin: 0;'>AIR DIGITAL VISION · VEILLE</p>"
    html += f"<h2 style='margin: 4px 0;'>{len(nouveaux)} nouvelle(s) publication(s) — {jour}</h2>"
    html += "<div style='height: 2px; width: 56px; background: linear-gradient(45deg,#25BBFD,#0259F5,#6D2FF7); margin: 8px 0 16px;'></div>"
    for a in nouveaux:
        html += f"""
        <div style='margin-bottom: 12px; padding: 12px; background: #FFFFFF; border-left: 3px solid #0259F5; border-radius: 8px;'>
            <small style='color: #575962;'>{a['date']} — <strong>[{a['categorie']}]</strong> {a['source']}</small>
            <h3 style='margin: 4px 0; font-size: 16px;'><a href='{a['lien']}' style='color: #000D3A;'>{a['titre']}</a></h3>
            {f"<p style='font-size: 13px; color: #575962; margin: 0;'>{a['resume']}</p>" if a['resume'] else ''}
        </div>"""
    html += "<p style='font-size: 11px; letter-spacing: 2px; color: #575962; text-align: center; margin-top: 24px;'>APPRENDRE. MAÎTRISER. ÉVOLUER.</p></div>"
    try:
        resend.Emails.send({
            "from": "Air Digital Vision <onboarding@resend.dev>",
            "to": [EMAIL_DESTINATAIRE],
            "subject": f"Veille réglementaire : {len(nouveaux)} nouveauté(s) du {jour}",
            "html": html,
        })
        print("E-mail envoyé.")
    except Exception as e:
        print(f"Erreur envoi mail : {e}")
elif not nouveaux:
    print("Aucune nouveauté : pas d'e-mail aujourd'hui.")
