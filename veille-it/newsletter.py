#!/usr/bin/env python3
"""
Newsletter Veille IT — Air Digital Vision
Lit data.json, récupère les abonnés dans Brevo et envoie à chacun un email personnalisé
(thèmes choisis, niveau d'importance, fréquence, parc informatique).

Variables d'environnement (secrets GitHub) :
  BREVO_API_KEY             clé API Brevo (obligatoire pour envoyer)
  BREVO_LISTE_ID            numéro de la liste des abonnés dans Brevo
  EXPEDITEUR_EMAIL          adresse d'envoi validée dans Brevo (ex. contact@airdigitalvision.org)
  EXPEDITEUR_NOM            nom affiché (par défaut « Veille IT · Air Digital Vision »)
  SITE_URL                  adresse de la page de veille (ex. https://airdigitalvision.org/veille-it)
  BREVO_DESINSCRIPTION_URL  adresse du formulaire de désinscription Brevo
  MAX_ENVOIS                plafond d'envois par exécution (290 par défaut, plan gratuit : 300/jour)

Essai sans rien envoyer :  python newsletter.py --essai
→ écrit des exemples d'emails dans le dossier apercu-emails/
"""
import html
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.brevo.com/v3"
CLE = os.environ.get("BREVO_API_KEY", "")
LISTE = os.environ.get("BREVO_LISTE_ID", "")
EXP_EMAIL = os.environ.get("EXPEDITEUR_EMAIL") or "contact@airdigitalvision.org"
EXP_NOM = os.environ.get("EXPEDITEUR_NOM", "Veille IT · Air Digital Vision")
SITE = (os.environ.get("SITE_URL") or "https://airdigitalvision.org/veille-it").rstrip("/")
DESINSCRIPTION = os.environ.get("BREVO_DESINSCRIPTION_URL", "")
MAX_ENVOIS = int(os.environ.get("MAX_ENVOIS", "290"))
MAX_ARTICLES = 15
MAX_US_PARC = 5        # failles NVD / CISA affichées si le parc est concerné
MAX_US_AUTRES = 3      # alertes CISA affichées sinon
ETAT = "newsletter-etat.json"
NIVEAUX = {"critique": ("Critique", "#C62F2F", "#FDECEC"), "important": ("Important", "#B4610A", "#FFF3E2")}
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


# ---------------------------------------------------------------- Brevo
def appel(methode, chemin, corps=None):
    req = urllib.request.Request(API + chemin, method=methode,
                                 data=json.dumps(corps).encode() if corps is not None else None,
                                 headers={"api-key": CLE, "accept": "application/json", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        contenu = r.read()
        return json.loads(contenu) if contenu else {}


def abonnes():
    sortie, decalage = [], 0
    while True:
        page = appel("GET", f"/contacts/lists/{LISTE}/contacts?limit=500&offset={decalage}")
        contacts = page.get("contacts") or []
        sortie += [c for c in contacts if not c.get("emailBlacklisted")]
        decalage += len(contacts)
        if not contacts or decalage >= page.get("count", 0):
            return sortie


# ---------------------------------------------------------------- Sélection
def liste_attr(valeur):
    return [x.strip() for x in str(valeur or "").split(",") if x.strip()]


# Sources d'alertes de sécurité : les seules qui déclenchent le signalement « votre parc »
ALERTES = ("CERT-FR — Alertes", "CERT-FR — Avis", "CISA — Vulnérabilités exploitées", "CISA — Alertes", "NVD")


def selection(elements, attributs, maintenant, vus=None):
    """vus : {id: date de première collecte}. Quotidien = nouveautés de ce matin ; hebdo = 7 derniers jours."""
    themes = liste_attr(attributs.get("THEMES")) or ["securite", "vulnerabilites", "lois", "donnees"]
    parc = liste_attr(attributs.get("PARC"))
    importants = str(attributs.get("NIVEAU") or "importants").lower() != "tout"
    hebdo = str(attributs.get("FREQUENCE") or "").lower().startswith("hebdo")
    if hebdo and maintenant.weekday() != 0:          # envoi hebdomadaire le lundi
        return None, hebdo
    choix = []
    for e in elements:
        if not e.get("date"):
            continue
        publie = datetime.fromisoformat(e["date"])
        if vus is None:                              # aperçu : on se fie à la date de publication
            nouveau = publie >= maintenant - timedelta(days=7 if hebdo else 2)
        elif hebdo:
            nouveau = e["id"] in vus and datetime.fromisoformat(vus[e["id"]]) > maintenant - timedelta(days=6, hours=12)
        else:
            nouveau = e["id"] not in vus
        if not nouveau or publie < maintenant - timedelta(days=10):
            continue
        source = e.get("source", "")
        concerne = [p for p in parc if p in (e.get("produits") or [])] if source.startswith(ALERTES) else []
        if concerne:
            choix.append((e, concerne))
            continue
        if source.startswith("NVD"):                 # très nombreuses : uniquement si le parc est concerné
            continue
        if not set(e.get("themes") or [e.get("theme")]) & set(themes):
            continue
        if importants and e.get("niveau") == "info":
            continue
        choix.append((e, []))
    rang = {"critique": 0, "important": 1}
    # parc d'abord, puis sources en français, puis critique > important > info, puis les plus récents
    choix.sort(key=lambda x: x[0].get("date") or "", reverse=True)
    choix.sort(key=lambda x: (0 if x[1] else 1, 0 if langue(x[0]) == "fr" else 1, rang.get(x[0].get("niveau"), 2)))
    # Les bases américaines publient des dizaines de failles par semaine : on ne garde que les premières
    garde, compte = [], {"parc": 0, "autres": 0}
    for e, concerne in choix:
        if e.get("source", "").startswith(("NVD", "CISA")):
            cle = "parc" if concerne else "autres"
            compte[cle] += 1
            if compte[cle] > (MAX_US_PARC if concerne else MAX_US_AUTRES):
                continue
        garde.append((e, concerne))
    return garde, hebdo


def langue(e):
    """Le CEPD publie parfois en anglais dans son flux français (adresse terminée par _en)."""
    return "en" if e.get("lien", "").endswith("_en") else e.get("langue", "fr")


def titre_lisible(e, concerne):
    """Pour les failles, on annonce le produit touché plutôt qu'un simple numéro CVE."""
    if not e.get("cve"):
        return e.get("titre", "")
    produit = e.get("produit") or ""
    if e.get("kev"):
        mots = produit.split()                       # « Acronis Acronis Backup » → « Acronis Backup »
        produit = " ".join(m for k, m in enumerate(mots) if k == 0 or m.lower() != mots[k - 1].lower())
        return f"{produit or 'Produit non précisé'} : faille exploitée par des attaquants ({e['cve']})"
    note = f", gravité {str(e['cvss']).replace('.', ',')}/10" if e.get("cvss") else ""
    faille = f"aille {'critique' if e.get('niveau') == 'critique' else 'importante'}"
    if produit:                                      # éditeur et produit donnés par la base NVD
        return f"{produit.title()} : f{faille} ({e['cve']}{note})"
    lien = f" en lien avec {', '.join(concerne)}" if concerne else ""   # simple mention dans la description
    return f"F{faille}{lien} ({e['cve']}{note})"


# ---------------------------------------------------------------- Email
def e_(t):
    return html.escape(str(t or ""), quote=True)


def date_fr(d):
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"


def gabarit(choix, noms_themes, hebdo, maintenant, total, email):
    critiques = sum(1 for e, _ in choix if e.get("niveau") == "critique")
    parc = sum(1 for _, c in choix if c)
    periode = "cette semaine" if hebdo else "depuis le dernier envoi"
    sujet = f"Veille IT · {date_fr(maintenant)}"
    if critiques:
        sujet = f"{critiques} alerte{'s' if critiques > 1 else ''} critique{'s' if critiques > 1 else ''} · " + sujet
    elif parc:
        sujet = "Votre parc est concerné · " + sujet

    lignes = []
    for e, concerne in choix[:MAX_ARTICLES]:
        badges = ""
        if concerne:
            badges += f'<span style="display:inline-block;font-family:Arial,sans-serif;background:#0B84C9;color:#fff;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;border-radius:10px;padding:2px 8px;margin-right:4px">{e_(", ".join(concerne))}</span>'
        if e.get("kev"):
            badges += '<span style="display:inline-block;font-family:Arial,sans-serif;background:#C62F2F;color:#fff;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;border-radius:10px;padding:2px 8px;margin-right:4px">Exploitée</span>'
        elif e.get("niveau") in NIVEAUX:
            n, c, f = NIVEAUX[e["niveau"]]
            badges += f'<span style="display:inline-block;font-family:Arial,sans-serif;background:{f};color:{c};font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;border-radius:10px;padding:2px 8px;margin-right:4px">{n}</span>'
        theme = noms_themes.get(e.get("theme"), "")
        badges += f'<span style="display:inline-block;font-family:Arial,sans-serif;color:#575962;font-size:11px;letter-spacing:.06em;text-transform:uppercase">{e_(theme)}</span>'
        titre = titre_lisible(e, concerne)
        resume = e.get("resume") or ""
        if len(resume) > 220:
            resume = resume[:220].rsplit(" ", 1)[0] + "…"
        lignes.append(f'''
        <tr><td style="padding:18px 0;border-bottom:1px solid #E3E6EF">
          <div style="margin-bottom:6px">{badges}</div>
          <a href="{e_(e.get("lien"))}" style="font-family:Arial,sans-serif;font-size:17px;line-height:1.35;font-weight:700;color:#000D3A;text-decoration:none">{e_(titre)}</a>
          <p style="margin:6px 0 0;font-family:Arial,sans-serif;font-size:14px;line-height:1.5;color:#575962">{e_(resume)}</p>
          <p style="margin:6px 0 0;font-family:Arial,sans-serif;font-size:12px;color:#8A8C94">{e_(e.get("source"))}{" · en anglais" if langue(e) == "en" else ""}</p>
        </td></tr>''')
    reste = len(choix) - MAX_ARTICLES
    lien_reste = f'<p style="margin:20px 0 0;font-family:Arial,sans-serif;font-size:14px;color:#575962">Et {reste} autre{"s" if reste > 1 else ""} publication{"s" if reste > 1 else ""} sur la page de veille.</p>' if reste > 0 else ""
    desinscr = DESINSCRIPTION or f"mailto:{EXP_EMAIL}?subject=D%C3%A9sinscription%20Veille%20IT"

    corps = f'''<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e_(sujet)}</title></head>
<body style="margin:0;padding:0;background:#F3F5FA">
<div style="display:none;max-height:0;overflow:hidden">{len(choix)} publication{"s" if len(choix) > 1 else ""} {periode} pour vos thèmes.</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F3F5FA"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#FFFFFF;border-radius:14px;overflow:hidden">
  <tr><td style="background:#010C1F;padding:26px 28px">
    <img src="{SITE}/assets/logo-nuit.png" alt="Air Digital Vision" width="132" style="display:block;border:0;height:auto">
    <p style="margin:22px 0 4px;font-family:Arial,sans-serif;font-size:12px;letter-spacing:.15em;text-transform:uppercase;color:#25BBFD">Veille IT · {e_(date_fr(maintenant))}</p>
    <p style="margin:0;font-family:Arial,sans-serif;font-size:24px;line-height:1.25;font-weight:700;color:#FFFFFF">{len(choix)} publication{"s" if len(choix) > 1 else ""} {periode} pour vous</p>
    <p style="margin:8px 0 0;font-family:Arial,sans-serif;font-size:14px;color:rgba(255,255,255,.75)">{critiques} critique{"s" if critiques > 1 else ""}{f" · {parc} concernant votre parc" if parc else ""}</p>
  </td></tr>
  <tr><td style="height:4px;background:linear-gradient(90deg,#25BBFD,#0259F5,#6D2FF7);background-color:#0259F5"></td></tr>
  <tr><td style="padding:8px 28px 28px">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0">{"".join(lignes)}</table>
    {lien_reste}
    <p style="margin:20px 0 0;font-family:Arial,sans-serif;font-size:14px;line-height:1.5;color:#575962">Cet email ne retient que les principales failles. Consultez la page de veille pour la liste complète.</p>
    <p style="margin:24px 0 0"><a href="{SITE}/" style="display:inline-block;background:#0259F5;color:#FFFFFF;font-family:Arial,sans-serif;font-size:15px;font-weight:600;text-decoration:none;border-radius:8px;padding:12px 22px">Ouvrir la veille complète</a></p>
  </td></tr>
  <tr><td style="background:#FBFBFB;border-top:1px solid #E3E6EF;padding:18px 28px;font-family:Arial,sans-serif;font-size:12px;line-height:1.6;color:#575962">
    Vous recevez cet email car vous êtes inscrit·e à la Veille IT d'Air Digital Vision. Les contenus appartiennent à leurs éditeurs.<br>
    <a href="{SITE}/#newsletter" style="color:#0259F5">Modifier mes thèmes</a> · <a href="{e_(desinscr)}" style="color:#0259F5">Me désinscrire de toutes vos newsletters</a> · <a href="https://airdigitalvision.org/confidentialite.html" style="color:#0259F5">Confidentialité</a><br>
    Air Digital Vision, La Rampe, 22 rue Pierre Grange, 94120 Fontenay-sous-Bois<br>
    <span style="letter-spacing:.15em">APPRENDRE. MAÎTRISER. ÉVOLUER.</span>
  </td></tr>
</table></td></tr></table></body></html>'''
    texte = f"{sujet}\n\n" + "\n\n".join(f"- {titre_lisible(e, c)}\n  {e.get('lien')}" for e, c in choix[:MAX_ARTICLES]) + \
            f"\n\nVeille complète : {SITE}/\nSe désinscrire : {desinscr}\n"
    return sujet, corps, texte, desinscr


# ---------------------------------------------------------------- Programme
def enregistrer_etat(vus):
    with open(ETAT, "w", encoding="utf-8") as f:
        json.dump(vus, f, indent=0, sort_keys=True)


def main():
    essai = "--essai" in sys.argv
    with open("data.json", encoding="utf-8") as f:
        data = json.load(f)
    elements = data.get("elements") or []
    noms = {t["id"]: t["nom"] for t in data.get("themes") or []}
    maintenant = datetime.now(timezone.utc)

    if essai:
        exemples = [
            {"email": "dirigeant@exemple.fr", "attributes": {"THEMES": "securite,lois,donnees,ia", "NIVEAU": "importants", "FREQUENCE": "quotidienne"}},
            {"email": "dsi@exemple.fr", "attributes": {"THEMES": "securite,vulnerabilites,cloud", "NIVEAU": "tout", "FREQUENCE": "quotidienne", "PARC": "Fortinet,Microsoft,Cisco,WordPress"}},
        ]
        os.makedirs("apercu-emails", exist_ok=True)
        for c in exemples:
            choix, hebdo = selection(elements, c["attributes"], maintenant)
            if not choix:
                print(f"{c['email']} : rien à envoyer")
                continue
            sujet, corps, _, _ = gabarit(choix, noms, hebdo, maintenant, len(choix), c["email"])
            chemin = f"apercu-emails/{c['email'].split('@')[0]}.html"
            open(chemin, "w", encoding="utf-8").write(corps)
            print(f"{c['email']} : « {sujet} » ({len(choix)} publications) → {chemin}")
        return

    # Mémoire des publications déjà traitées : rien n'est oublié, rien n'est envoyé deux fois
    try:
        with open(ETAT, encoding="utf-8") as f:
            vus = json.load(f)
    except FileNotFoundError:
        ancien = (maintenant - timedelta(days=30)).isoformat()
        enregistrer_etat({e["id"]: ancien for e in elements})
        print("Premier lancement : état créé, aucun envoi.")
        return

    if not CLE or not LISTE:
        print("BREVO_API_KEY ou BREVO_LISTE_ID manquant : newsletter non envoyée.")
        return

    matin = maintenant.isoformat()
    apres = {**vus, **{e["id"]: matin for e in elements if e["id"] not in vus}}
    contacts = abonnes()
    print(f"{len(contacts)} abonné(s) actif(s)")
    envoyes = sautes = erreurs = 0
    for c in contacts:
        if envoyes >= MAX_ENVOIS:
            print(f"Plafond de {MAX_ENVOIS} envois atteint : les autres abonnés recevront l'email demain.")
            break
        choix, hebdo = selection(elements, c.get("attributes") or {}, maintenant,
                                 apres if str((c.get("attributes") or {}).get("FREQUENCE") or "").lower().startswith("hebdo") else vus)
        if not choix:
            sautes += 1
            continue
        sujet, corps, texte, desinscr = gabarit(choix, noms, hebdo, maintenant, len(choix), c["email"])
        entetes = {"List-Unsubscribe": f"<{desinscr}>"} if desinscr.startswith("http") else {}
        try:
            appel("POST", "/smtp/email", {
                "sender": {"name": EXP_NOM, "email": EXP_EMAIL},
                "to": [{"email": c["email"]}],
                "subject": sujet, "htmlContent": corps, "textContent": texte,
                "headers": entetes, "tags": ["veille-it"],
            })
            envoyes += 1
        except Exception as ex:
            erreurs += 1
            print(f"  ✗ envoi refusé ({ex})")
        time.sleep(0.15)
    print(f"✓ {envoyes} email(s) envoyé(s), {sautes} abonné(s) sans nouveauté, {erreurs} erreur(s)")
    if erreurs and not envoyes:
        sys.exit("Aucun email accepté par Brevo : les nouveautés seront renvoyées au prochain lancement.")
    recents = {e["id"] for e in elements}
    limite = (maintenant - timedelta(days=60)).isoformat()
    enregistrer_etat({k: v for k, v in apres.items() if k in recents or v > limite})


if __name__ == "__main__":
    main()
