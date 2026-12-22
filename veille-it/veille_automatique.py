#!/usr/bin/env python3
"""
Veille IT — Air Digital Vision
Collecte chaque jour les publications de sources officielles (CERT-FR, ANSSI,
Cybermalveillance.gouv.fr, CISA, NVD, CEPD, Commission européenne, Vie publique…),
les classe par thème et par niveau d'importance, et écrit data.json.

Aucune dépendance externe : Python 3.10+ suffit.
Variable d'environnement facultative : NVD_API_KEY (accélère la récupération des CVE).
"""
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

# ---------------------------------------------------------------- Réglages
PERIODE_JOURS = 21            # historique conservé
MAX_PAR_SOURCE = 60           # articles lus par flux
CVSS_MINIMUM = 7.0            # on ne garde que les CVE de gravité élevée ou critique
MAX_CVE = 400
FICHIER_SORTIE = "data.json"
USER_AGENT = "VeilleIT-AirDigitalVision/1.0 (+https://airdigitalvision.org)"
NVD_API_KEY = os.environ.get("NVD_API_KEY")

# ---------------------------------------------------------------- Thèmes
THEMES = [
    {"id": "securite",        "nom": "Cybersécurité",               "icone": "bouclier"},
    {"id": "vulnerabilites",  "nom": "Vulnérabilités",              "icone": "alerte"},
    {"id": "lois",            "nom": "Lois et réglementation",      "icone": "balance"},
    {"id": "donnees",         "nom": "Données personnelles",        "icone": "cadenas"},
    {"id": "ia",              "nom": "Intelligence artificielle",   "icone": "ia"},
    {"id": "cloud",           "nom": "Cloud et souveraineté",       "icone": "cloud"},
    {"id": "transformation",  "nom": "Numérique et service public", "icone": "immeuble"},
    {"id": "dev",             "nom": "Développement et open source","icone": "code"},
]

# ---------------------------------------------------------------- Sources
# niveau : niveau d'importance par défaut des publications de la source
# filtre_tech : ne garder que les publications qui parlent de numérique
SOURCES = [
    # Cybersécurité — France
    {"nom": "CERT-FR — Alertes", "url": "https://www.cert.ssi.gouv.fr/alerte/feed/", "theme": "securite", "pays": "FR", "langue": "fr", "niveau": "critique"},
    {"nom": "CERT-FR — Avis de sécurité", "url": "https://www.cert.ssi.gouv.fr/avis/feed/", "theme": "securite", "pays": "FR", "langue": "fr", "niveau": "important"},
    {"nom": "CERT-FR — Bulletins d'actualité", "url": "https://www.cert.ssi.gouv.fr/actualite/feed/", "theme": "securite", "pays": "FR", "langue": "fr"},
    {"nom": "CERT-FR — Menaces et incidents", "url": "https://www.cert.ssi.gouv.fr/cti/feed/", "theme": "securite", "pays": "FR", "langue": "fr", "niveau": "important"},
    {"nom": "ANSSI", "url": "https://cyber.gouv.fr/actualites/rss/", "theme": "securite", "pays": "FR", "langue": "fr"},
    {"nom": "ANSSI (EN)", "url": "https://cyber.gouv.fr/en/news/rss/", "theme": "securite", "pays": "FR", "langue": "en"},
    {"nom": "Cybermalveillance.gouv.fr", "url": "https://www.cybermalveillance.gouv.fr/feed/atom-flux-actualites", "theme": "securite", "pays": "FR", "langue": "fr"},
    {"nom": "Cybermalveillance.gouv.fr — Bonnes pratiques", "url": "https://www.cybermalveillance.gouv.fr/feed/atom-flux-bonnes-pratiques", "theme": "securite", "pays": "FR", "langue": "fr"},
    # Cybersécurité — Europe et international
    {"nom": "ENISA", "url": "https://www.enisa.europa.eu/media/news-items/news-wires/RSS", "theme": "securite", "pays": "UE", "langue": "en"},
    {"nom": "CISA — Alertes et avis", "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml", "theme": "securite", "pays": "US", "langue": "en", "niveau": "important"},
    {"nom": "NIST — Cybersécurité", "url": "https://www.nist.gov/news-events/cybersecurity/rss.xml", "theme": "securite", "pays": "US", "langue": "en"},
    # Lois, réglementation et données personnelles
    {"nom": "CEPD (Comité européen de la protection des données)", "url": "https://www.edpb.europa.eu/feed/news_fr", "theme": "donnees", "pays": "UE", "langue": "fr"},
    {"nom": "Commission européenne — Stratégie numérique", "url": "https://digital-strategy.ec.europa.eu/en/rss.xml", "theme": "lois", "pays": "UE", "langue": "en"},
    {"nom": "Vie publique — Lois", "url": "https://www.vie-publique.fr/lois-feeds.xml", "theme": "lois", "pays": "FR", "langue": "fr", "filtre_tech": True},
    {"nom": "Vie publique — Actualités", "url": "https://www.vie-publique.fr/actualites-feeds.xml", "theme": "transformation", "pays": "FR", "langue": "fr", "filtre_tech": True},
    # Intelligence artificielle (blogs officiels des éditeurs)
    {"nom": "OpenAI", "url": "https://openai.com/news/rss.xml", "theme": "ia", "pays": "US", "langue": "en"},
    {"nom": "Google AI", "url": "https://blog.google/technology/ai/rss/", "theme": "ia", "pays": "US", "langue": "en"},
    {"nom": "Hugging Face", "url": "https://huggingface.co/blog/feed.xml", "theme": "ia", "pays": "FR", "langue": "en"},
    # Cloud et infrastructure
    {"nom": "Cloudflare", "url": "https://blog.cloudflare.com/rss/", "theme": "cloud", "pays": "US", "langue": "en"},
    {"nom": "Kubernetes", "url": "https://kubernetes.io/feed.xml", "theme": "cloud", "pays": "INT", "langue": "en"},
    {"nom": "Google Cloud", "url": "https://cloud.google.com/feeds/blog.xml", "theme": "cloud", "pays": "US", "langue": "en"},
    # Développement et open source
    {"nom": "GitHub", "url": "https://github.blog/feed/", "theme": "dev", "pays": "US", "langue": "en"},
    {"nom": "Mozilla Hacks", "url": "https://hacks.mozilla.org/feed/", "theme": "dev", "pays": "INT", "langue": "en"},
    {"nom": "Docker", "url": "https://www.docker.com/feed/", "theme": "dev", "pays": "US", "langue": "en"},
    # Partenaire
    {"nom": "DMC Technologies", "url": "https://dmc-technologies.fr/feed/", "theme": "transformation", "pays": "FR", "langue": "fr"},
]

NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"

# ---------------------------------------------------------------- Mots-clés
def _norm(txt):
    txt = unicodedata.normalize("NFKD", txt or "").encode("ascii", "ignore").decode()
    return " " + re.sub(r"\s+", " ", txt.lower()) + " "

MOTS_CLES = {
    "lois": [r"\bloi\b", r"\bdecret", r"\bordonnance\b", r"\breglement\b", r"\bdirective\b", r"\bnis ?2\b",
             r"\bai act\b", r"\bdora\b", r"cyber resilience act", r"\bdata act\b", r"\bdsa\b", r"\bdma\b",
             r"\beidas\b", r"conformite", r"compliance", r"\bregulation", r"regulatory", r"legislat",
             r"\bsanction", r"\bamende", r"\bfined\b", r"\bfines?\b(?!-)(?= (of|against|for)\b)", r"mise en demeure", r"\bcjue\b", r"cour de justice",
             r"consultation publique", r"public consultation", r"facturation electronique", r"\blpm\b",
             r"entree en vigueur", r"entre en vigueur", r"code of practice", r"omnibus", r"\bguidelines\b",
             r"lignes directrices"],
    "donnees": [r"donnees personnelles", r"personal data", r"protection des donnees", r"data protection",
                r"vie privee", r"\bprivacy\b", r"\bcookies?\b", r"consentement", r"\brgpd\b", r"\bgdpr\b",
                r"\bcnil\b", r"\bcepd\b", r"\bedpb\b", r"\bdpo\b", r"violation de donnees", r"data breach",
                r"fuite de donnees", r"anonymis", r"pseudonymis"],
    "ia": [r"\bia\b", r"\bai[- ](act|model|system|agent|safety|governance|tool|research)", r"\bgen ?ai\b", r"intelligence artificielle", r"artificial intelligence", r"\bllms?\b",
           r"modele de langage", r"language model", r"machine learning", r"apprentissage automatique",
           r"generative", r"generatif", r"\bchatgpt\b", r"\bgpt-?\d", r"\bgemini\b", r"\bmistral\b", r"deepfake",
           r"agentic", r"\bai agents?\b", r"agents? (ia|conversationnels?)"],
    "cloud": [r"\bcloud\b", r"souverainet", r"sovereign", r"secnumcloud", r"hebergement", r"\bhosting\b",
              r"data ?center", r"centre de donnees", r"kubernetes", r"conteneur", r"\bgaia-x\b"],
    "securite": [r"\bcyber", r"securite", r"\bsecurity\b", r"rancongiciel", r"ransomware", r"phishing",
                 r"hameconnage", r"malware", r"logiciel malveillant", r"\battaque", r"\battack", r"incident",
                 r"\bmenace", r"\bthreat", r"\bpatch", r"correctif", r"zero-?day", r"\bapt\d*\b", r"intrusion"],
    "vulnerabilites": [r"\bcve-\d{4}-\d+", r"vulnerabilit", r"\bexploit"],
}
MOTS_CLES = {t: [re.compile(p) for p in ps] for t, ps in MOTS_CLES.items()}

# Éditeurs et produits détectés dans les titres et résumés (filtre « Mon parc informatique »)
PRODUITS = {
    "Microsoft": r"microsoft|\bwindows (server|1[01]|kernel|defender|update)\b|\b(in|for|dans) (the )?windows\b.{0,80}(allows an (un)?authorized|permet)|\bexchange (server|online)\b|sharepoint|\boffice ?365\b|\bm365\b|\boutlook\b|\bazure\b",
    "Apple": r"\bapple\b|(?<!cisco )\bios \d|\bipados\b|\bmacos\b|\bsafari\b|\biphone",
    "Google / Android": r"\bgoogle\b|\bandroid\b|\bchrome\b|\bchromium\b",
    "Linux": r"\blinux\b|ubuntu|debian|red ?hat|\brhel\b|kernel",
    "Cisco": r"\bcisco\b",
    "Fortinet": r"fortinet|fortios|fortigate|forti\w+",
    "Palo Alto": r"palo ?alto|pan-?os|globalprotect",
    "Ivanti": r"\bivanti\b",
    "Citrix": r"citrix|netscaler",
    "VMware": r"vmware|vsphere|\besxi\b|vcenter",
    "SonicWall": r"sonicwall",
    "Juniper": r"juniper|junos",
    "Stormshield": r"stormshield",
    "WordPress": r"wordpress",
    "Apache": r"\bapache\b|tomcat|struts",
    "Oracle": r"\boracle\b|weblogic",
    "SAP": r"\bsap\b",
    "Atlassian": r"atlassian|confluence|\bjira\b",
    "Mozilla Firefox": r"firefox|thunderbird|mozilla",
    "OpenSSL / OpenSSH": r"openssl|openssh",
    "Synology / QNAP": r"synology|\bqnap\b",
    "Zimbra": r"zimbra",
    "Veeam": r"\bveeam\b",
    "GitLab / GitHub": r"gitlab|github",
    "Docker / Kubernetes": r"docker|kubernetes",
    "Cloudflare": r"cloudflare",
    "OVHcloud": r"\bovh",
    "OpenAI": r"openai|chatgpt",
}
PRODUITS_RE = {nom: re.compile(motif) for nom, motif in PRODUITS.items()}


def produits_cites(texte):
    t = _norm(texte)
    return [nom for nom, motif in PRODUITS_RE.items() if motif.search(t)]


# Pour les sources généralistes (Vie publique) : il faut parler de numérique
MOTS_TECH = re.compile(r"numerique|\bcyber|donnees|internet|\bia\b|intelligence artificielle|plateforme|en ligne|"
                       r"informatique|telecom|reseaux sociaux|\bcloud\b|electronique|crypto|blockchain|"
                       r"\brgpd\b|\bcnil\b|\barcom\b|\barcep\b|algorithm|logiciel|souverainete|dematerialis")

MOTS_IMPORTANT = re.compile(r"entree en vigueur|entre en vigueur|obligation|applicable|\bsanction|\bamende|"
                            r"\bfined\b|exploit|activement|actively|urgent|critique|critical|zero-?day")


def themes_par_mots_cles(texte):
    t = _norm(texte)
    return [theme for theme, motifs in MOTS_CLES.items() if any(m.search(t) for m in motifs)]


# ---------------------------------------------------------------- Utilitaires
def nettoyer(texte, limite=320):
    if not texte:
        return ""
    texte = re.sub(r"<[^>]+>", " ", str(texte))
    texte = html.unescape(texte)
    texte = " ".join(texte.split())
    if len(texte) > limite:
        texte = texte[:limite].rsplit(" ", 1)[0] + "…"
    return texte


def lire_date(valeur):
    if not valeur:
        return None
    valeur = valeur.strip()
    try:
        dt = parsedate_to_datetime(valeur)
    except Exception:
        dt = None
    if dt is None:
        try:
            dt = datetime.fromisoformat(valeur.replace("Z", "+00:00"))
        except Exception:
            m = re.match(r"(\d{4}-\d{2}-\d{2})", valeur)
            dt = datetime.fromisoformat(m.group(1)) if m else None
    if dt and dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc) if dt else None


def telecharger(url, timeout=40, essais=3, en_tetes=None):
    h = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    h.update(en_tetes or {})
    for i in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.read()
        except Exception as e:
            if i == essais - 1:
                raise
            print(f"    nouvel essai ({e})")
            time.sleep(2 * (i + 1))


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _enfant(el, *noms):
    for c in el:
        if _local(c.tag) in noms:
            return c
    return None


def _texte(el, *noms):
    c = _enfant(el, *noms)
    return (c.text or "").strip() if c is not None and c.text else ""


def analyser_flux(contenu):
    """Lit un flux RSS 2.0, RSS 1.0 (RDF) ou Atom. Renvoie une liste de dicts."""
    racine = ET.fromstring(contenu)
    entrees = []
    for el in racine.iter():
        nom = _local(el.tag)
        if nom == "item":            # RSS 2.0 / RDF
            lien = _texte(el, "link")
            if not lien:
                g = _enfant(el, "guid")
                lien = (g.text or "").strip() if g is not None and g.text and g.text.startswith("http") else ""
            entrees.append({
                "titre": _texte(el, "title"),
                "lien": lien,
                "resume": _texte(el, "description", "summary", "encoded"),
                "date": _texte(el, "pubdate", "date", "published", "updated"),
            })
        elif nom == "entry":         # Atom
            lien = ""
            for c in el:
                if _local(c.tag) == "link" and c.get("rel", "alternate") == "alternate":
                    lien = c.get("href", "")
                    break
            entrees.append({
                "titre": "".join(_enfant(el, "title").itertext()).strip() if _enfant(el, "title") is not None else "",
                "lien": lien,
                "resume": "".join(_enfant(el, "summary", "content").itertext()) if _enfant(el, "summary", "content") is not None else "",
                "date": _texte(el, "published", "updated"),
            })
    return entrees


def identifiant(lien, titre):
    return hashlib.sha1((lien or titre).encode("utf-8")).hexdigest()[:12]


def element(source, titre, lien, resume, dt, themes, niveau, **extra):
    principal = themes[0]
    vus = []
    for t in themes:
        if t not in vus:
            vus.append(t)
    e = {
        "id": identifiant(lien, titre),
        "titre": titre,
        "lien": lien,
        "resume": resume,
        "source": source["nom"],
        "pays": source.get("pays", ""),
        "langue": source.get("langue", "fr"),
        "date": dt.isoformat() if dt else None,
        "theme": principal,
        "themes": vus,
        "niveau": niveau,
    }
    e.update(extra)
    e["produits"] = produits_cites(f"{titre} {resume} {extra.get('produit', '')}")
    return e


# ---------------------------------------------------------------- Collecte RSS
def collecter_flux(limite_date):
    elements, etat = [], []
    for s in SOURCES:
        print(f"• {s['nom']}")
        try:
            entrees = analyser_flux(telecharger(s["url"]))[:MAX_PAR_SOURCE]
            n = 0
            for x in entrees:
                titre = " ".join(html.unescape(x["titre"]).split())
                if not titre or not x["lien"]:
                    continue
                dt = lire_date(x["date"])
                if dt and dt < limite_date:
                    continue
                resume = nettoyer(x["resume"])
                texte = f"{titre} {resume}"
                if s.get("filtre_tech") and not MOTS_TECH.search(_norm(texte)):
                    continue
                themes = [s["theme"]] + themes_par_mots_cles(texte)
                # « sécurité » est trop général pour être ajouté aux articles déjà classés ailleurs
                if s["theme"] not in ("securite", "vulnerabilites"):
                    themes = [t for t in themes if t not in ("securite",)] or [s["theme"]]
                niveau = s.get("niveau", "info")
                if niveau == "info" and MOTS_IMPORTANT.search(_norm(texte)) and \
                        any(t in themes for t in ("lois", "donnees", "securite", "vulnerabilites")):
                    niveau = "important"
                elements.append(element(s, titre, x["lien"], resume, dt, themes, niveau))
                n += 1
            etat.append({"nom": s["nom"], "url": s["url"], "theme": s["theme"], "ok": True, "nombre": n})
            print(f"    ✓ {n}")
        except Exception as e:
            etat.append({"nom": s["nom"], "url": s["url"], "theme": s["theme"], "ok": False, "nombre": 0})
            print(f"    ✗ {e}")
    return elements, etat


# ---------------------------------------------------------------- Vulnérabilités
def score_cvss(metrics):
    for cle in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        vals = metrics.get(cle) or []
        if vals:
            m = next((v for v in vals if v.get("type") == "Primary"), vals[0])
            d = m.get("cvssData") or {}
            return d.get("baseScore"), (d.get("baseSeverity") or m.get("baseSeverity") or "").upper()
    return None, ""


def collecter_kev(limite_date):
    src = {"nom": "CISA — Vulnérabilités exploitées (KEV)", "pays": "US", "langue": "en"}
    try:
        data = json.loads(telecharger(KEV_URL, timeout=60))
    except Exception as e:
        print("✗ KEV :", e)
        return [], {}, {"nom": src["nom"], "url": KEV_URL, "theme": "vulnerabilites", "ok": False, "nombre": 0}
    tous, recents = {}, []
    for v in data.get("vulnerabilities", []):
        cid = v.get("cveID")
        tous[cid] = v
        dt = lire_date(v.get("dateAdded"))
        if dt and dt >= limite_date:
            titre = f"{cid} — {v.get('vulnerabilityName', '').strip()}"
            resume = nettoyer(f"{v.get('shortDescription', '')} Action requise : {v.get('requiredAction', '')}")
            recents.append(element(src, titre, f"https://nvd.nist.gov/vuln/detail/{cid}", resume, dt,
                                   ["vulnerabilites", "securite"], "critique", cve=cid, kev=True,
                                   produit=f"{v.get('vendorProject', '')} {v.get('product', '')}".strip(),
                                   rancongiciel=v.get("knownRansomwareCampaignUse") == "Known"))
    print(f"✓ KEV : {len(recents)} ajoutée(s) sur la période")
    return recents, tous, {"nom": src["nom"], "url": KEV_URL, "theme": "vulnerabilites", "ok": True, "nombre": len(recents)}


def collecter_nvd(debut, fin, kev):
    src = {"nom": "NVD / NIST", "pays": "US", "langue": "en"}
    en_tetes = {"apiKey": NVD_API_KEY} if NVD_API_KEY else {}
    sortie, index, ok = [], 0, True
    while True:
        params = {"pubStartDate": debut.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                  "pubEndDate": fin.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                  "resultsPerPage": 2000, "startIndex": index}
        try:
            data = json.loads(telecharger(NVD_URL + "?" + urllib.parse.urlencode(params), timeout=90, essais=4, en_tetes=en_tetes))
        except Exception as e:
            print("✗ NVD :", e)
            ok = False
            break
        vulns = data.get("vulnerabilities") or []
        total = data.get("totalResults", 0)
        for w in vulns:
            c = w.get("cve") or {}
            cid = c.get("id")
            if not cid or c.get("vulnStatus") == "Rejected":
                continue
            score, gravite = score_cvss(c.get("metrics") or {})
            if score is None or score < CVSS_MINIMUM:
                continue
            descs = c.get("descriptions") or []
            desc = next((d.get("value", "") for d in descs if d.get("lang") == "en"), "")
            niveau = "critique" if score >= 9 or cid in kev else "important"
            produit = ""
            for conf in c.get("configurations") or []:
                for noeud in conf.get("nodes") or []:
                    for m in noeud.get("cpeMatch") or []:
                        morceaux = (m.get("criteria") or "").split(":")
                        if len(morceaux) > 4 and m.get("vulnerable"):
                            produit = f"{morceaux[3]} {morceaux[4]}".replace("_", " ")
                            break
                    if produit: break
                if produit: break
            sortie.append(element(src, cid, f"https://nvd.nist.gov/vuln/detail/{cid}", nettoyer(desc, 260),
                                  lire_date(c.get("published")), ["vulnerabilites"], niveau,
                                  cve=cid, cvss=score, gravite=gravite, kev=cid in kev,
                                  **({"produit": produit} if produit else {})))
        print(f"✓ NVD : {index + len(vulns)} / {total} lues")
        if not vulns or index + len(vulns) >= total:
            break
        index += len(vulns)
        time.sleep(1 if NVD_API_KEY else 6)
    sortie.sort(key=lambda x: (x["cvss"] or 0, x["date"] or ""), reverse=True)
    sortie = sortie[:MAX_CVE]
    return sortie, {"nom": src["nom"], "url": "https://nvd.nist.gov/", "theme": "vulnerabilites", "ok": ok, "nombre": len(sortie)}


# ---------------------------------------------------------------- Programme principal
def main():
    maintenant = datetime.now(timezone.utc)
    limite = maintenant - timedelta(days=PERIODE_JOURS)

    actus, etat = collecter_flux(limite)
    kev_recents, kev_tous, etat_kev = collecter_kev(limite)
    cves, etat_nvd = collecter_nvd(limite, maintenant, kev_tous)
    etat += [etat_kev, etat_nvd]

    # Une CVE déjà signalée par la CISA (KEV) n'est pas répétée par la NVD
    deja = {e["cve"] for e in kev_recents}
    cves = [c for c in cves if c["cve"] not in deja]

    tous, vus = [], set()
    for e in actus + kev_recents + cves:
        cle = e["lien"].rstrip("/").lower()
        if cle in vus:
            continue
        vus.add(cle)
        tous.append(e)
    tous.sort(key=lambda x: x["date"] or "", reverse=True)

    if not tous:
        print("Aucune donnée récupérée : data.json n'est pas modifié.")
        sys.exit(1)

    sortie = {
        "genere_le": maintenant.isoformat(),
        "periode_jours": PERIODE_JOURS,
        "themes": THEMES,
        "produits": list(PRODUITS),
        "sources": etat,
        "elements": tous,
    }
    with open(FICHIER_SORTIE, "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=1)

    par_theme = {t["id"]: sum(1 for e in tous if t["id"] in e["themes"]) for t in THEMES}
    print(f"\n✓ {FICHIER_SORTIE} : {len(tous)} éléments, "
          f"{sum(1 for s in etat if s['ok'])}/{len(etat)} sources joignables")
    for t in THEMES:
        print(f"   {t['nom']:<32} {par_theme[t['id']]}")


if __name__ == "__main__":
    main()
