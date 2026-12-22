#!/usr/bin/env python3
"""
Newsletter Veille fiscale — Air Digital Vision

Envoie les nouvelles publications de data.json aux inscrits de la liste Brevo,
sous forme de campagne : Brevo gère lui-même la désinscription.

- newsletter-etat.json garde les publications déjà traitées : rien n'est envoyé deux fois ;
- pas de nouveauté = pas d'e-mail ;
- si l'envoi échoue, l'état n'est pas modifié : les nouveautés repartent le lendemain ;
- au tout premier lancement, l'état est créé sans rien envoyer.

Variables d'environnement : BREVO_API_KEY (secret GitHub), BREVO_LISTE_ID.
Aperçu sans envoi :  python newsletter.py --essai 10   (les 10 dernières publications)
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

API = "https://api.brevo.com/v3"
CLE = os.environ.get("BREVO_API_KEY", "")
LISTE = int(os.environ.get("BREVO_LISTE_ID") or 0)
EXPEDITEUR = {"name": "Air Digital Vision", "email": "contact@airdigitalvision.org"}
SITE = "https://airdigitalvision.org"
PAGE = SITE + "/veille-fiscale/"
ETAT = "newsletter-etat.json"
MAX_ARTICLES = 20
CATEGORIES = [("Fiscalité", "#0259F5"), ("Comptabilité", "#6D2FF7"), ("Audit", "#0B7FB5")]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
POLICE = "font-family:Arial,Helvetica,sans-serif;"


def appel(methode, chemin, corps=None):
    req = urllib.request.Request(
        API + chemin, method=methode,
        data=json.dumps(corps).encode() if corps is not None else None,
        headers={"api-key": CLE, "accept": "application/json", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            contenu = r.read()
            return json.loads(contenu) if contenu else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"Brevo a refusé {methode} {chemin} ({e.code}) : {e.read().decode(errors='replace')[:400]}")


def t(texte):
    """Échappe le HTML, et les accolades que Brevo prendrait pour des variables."""
    return html.escape(str(texte or ""), quote=True).replace("{", "&#123;").replace("}", "&#125;")


def s(n):
    return "s" if n > 1 else ""


def jour_fr(d):
    return f"{d.day}{'er' if d.day == 1 else ''} {MOIS[d.month - 1]}"


def sans_nom(a):
    """Décisions visant une personne : on ne diffuse pas son nom par e-mail, seulement le lien."""
    if re.search(r"\b(MM?\.|Mr|Mmes?|Monsieur|Messieurs|Madame|Mesdames)\s", a.get("titre", "")):
        return {**a, "titre": "Nouvelle décision individuelle de la H2A" if "H2A" in a.get("source", "")
                else "Nouvelle décision individuelle", "resume": ""}
    return a


def composer(articles, maintenant):
    articles = [sans_nom(a) for a in articles]
    n = len(articles)
    par_cat = [(c, coul, [a for a in articles if a.get("categorie") == c]) for c, coul in CATEGORIES]
    connues = {c for c, _ in CATEGORIES}
    autres = [a for a in articles if a.get("categorie") not in connues]
    if autres:
        par_cat.append(("Autres", "#575962", autres))
    par_cat = [x for x in par_cat if x[2]]
    sujet = f"Veille fiscale : {n} nouveauté{s(n)} · {jour_fr(maintenant)}"
    resume = " · ".join(f"{c} ({len(l)})" for c, _, l in par_cat)

    blocs, restants = "", MAX_ARTICLES
    for cat, coul, liste in par_cat:
        visibles, restants = liste[:restants], restants - len(liste[:restants])
        if not visibles:
            continue
        blocs += (f'<tr><td style="padding:28px 28px 0;{POLICE}font-size:13px;font-weight:700;letter-spacing:.08em;'
                  f'text-transform:uppercase;color:{coul};">{t(cat)}</td></tr>')
        for a in visibles:
            desc = (f'<div style="{POLICE}font-size:14px;line-height:1.5;color:#575962;padding-top:6px;">{t(a["resume"])}</div>'
                    if a.get("resume") else "")
            blocs += (f'<tr><td style="padding:14px 28px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
                      f'<tr><td style="border-left:3px solid {coul};padding:2px 0 2px 14px;">'
                      f'<a href="{t(a["lien"])}" style="{POLICE}font-size:16px;line-height:1.4;font-weight:700;color:#000D3A;text-decoration:none;">{t(a["titre"])}</a>'
                      f'{desc}<div style="{POLICE}font-size:13px;line-height:1.5;color:#575962;padding-top:6px;">{t(a["date"])} · {t(a["source"])}</div>'
                      f'</td></tr></table></td></tr>')
    if n > MAX_ARTICLES:
        r = n - MAX_ARTICLES
        blocs += (f'<tr><td style="padding:20px 28px 0;{POLICE}font-size:14px;color:#575962;">'
                  f'Et {r} autre{s(r)} publication{s(r)} sur la page de veille.</td></tr>')

    corps = f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{t(sujet)}</title></head>
<body style="margin:0;padding:0;background:#F3F5FA;">
<div style="display:none;max-height:0;overflow:hidden;">{t(resume)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#F3F5FA" style="background:#F3F5FA;"><tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" bgcolor="#FFFFFF" style="width:100%;max-width:600px;background:#FFFFFF;border-radius:14px;overflow:hidden;">
<tr><td bgcolor="#010C1F" style="background:#010C1F;padding:26px 28px;">
<img src="{SITE}/assets/logo-nuit.png" alt="Air Digital Vision" width="140" style="display:block;border:0;width:140px;height:auto;color:#FFFFFF;">
<div style="{POLICE}font-size:13px;color:#25BBFD;padding-top:22px;">{JOURS[maintenant.weekday()].capitalize()} {jour_fr(maintenant)} {maintenant.year}</div>
<div style="{POLICE}font-size:24px;line-height:1.3;font-weight:700;color:#FFFFFF;padding-top:4px;">{n} nouvelle{s(n)} publication{s(n)}</div>
<div style="{POLICE}font-size:14px;color:#C5CAD6;padding-top:6px;">{t(resume)}</div>
</td></tr>
<tr><td height="4" bgcolor="#0259F5" style="height:4px;line-height:4px;font-size:0;background-color:#0259F5;background-image:linear-gradient(90deg,#25BBFD,#0259F5,#6D2FF7);">&nbsp;</td></tr>
{blocs}
<tr><td style="padding:30px 28px 32px;"><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="#0259F5" style="background:#0259F5;border-radius:8px;"><a href="{PAGE}" style="display:inline-block;padding:13px 24px;{POLICE}font-size:15px;font-weight:700;color:#FFFFFF;text-decoration:none;">Voir toute la veille</a></td></tr></table></td></tr>
<tr><td bgcolor="#FBFBFB" style="background:#FBFBFB;border-top:1px solid #E6E8EE;padding:20px 28px;{POLICE}font-size:12px;line-height:1.7;color:#575962;">
Vous recevez cet e-mail car vous êtes inscrit à la veille fiscale d'Air Digital Vision. Les textes officiels font seuls foi.<br>
<a href="{{{{ unsubscribe }}}}" style="color:#0259F5;">Me désinscrire</a> · <a href="{SITE}/confidentialite.html" style="color:#0259F5;">Confidentialité</a> · <a href="mailto:{EXPEDITEUR["email"]}" style="color:#0259F5;">Nous écrire</a><br>
Air Digital Vision, La Rampe, 22 rue Pierre Grange, 94120 Fontenay-sous-Bois
</td></tr>
</table></td></tr></table></body></html>'''
    return sujet, resume, corps


def enregistrer_etat(liens):
    with open(ETAT, "w", encoding="utf-8") as f:
        json.dump({"deja_traites": sorted(liens)}, f, ensure_ascii=False, indent=1)


def main():
    maintenant = datetime.now(timezone.utc)
    with open("data.json", encoding="utf-8") as f:
        articles = json.load(f)

    if "--essai" in sys.argv:
        i = sys.argv.index("--essai") + 1
        nb = int(sys.argv[i]) if i < len(sys.argv) else 10
        sujet, resume, corps = composer(articles[:nb], maintenant)
        with open("apercu-email.html", "w", encoding="utf-8") as f:
            f.write(corps)
        print(sujet, "|", resume)
        return

    actuels = {a["lien"] for a in articles}
    try:
        with open(ETAT, encoding="utf-8") as f:
            traites = set(json.load(f)["deja_traites"])
    except FileNotFoundError:
        enregistrer_etat(actuels)
        print("Premier lancement : état créé, aucun envoi.")
        return

    if not CLE or not LISTE:
        print("BREVO_API_KEY ou BREVO_LISTE_ID absent : aucun envoi.")
        return
    nouveaux = [a for a in articles if a["lien"] not in traites]
    if not nouveaux:
        print("Aucune nouveauté : pas d'e-mail aujourd'hui.")
        return

    infos = appel("GET", f"/contacts/lists/{LISTE}")
    inscrits = infos.get("uniqueSubscribers", infos.get("totalSubscribers", 0))
    if inscrits:
        sujet, resume, corps = composer(nouveaux, maintenant)
        campagne = appel("POST", "/emailCampaigns", {
            "name": f"Veille fiscale {maintenant:%Y-%m-%d %H:%M}",
            "subject": sujet, "previewText": resume, "sender": EXPEDITEUR,
            "replyTo": EXPEDITEUR["email"], "htmlContent": corps,
            "recipients": {"listIds": [LISTE]}})
        appel("POST", f"/emailCampaigns/{campagne['id']}/sendNow")
        print(f"Envoyé : {len(nouveaux)} nouveauté(s) à {inscrits} inscrit(s).")
    else:
        print("Aucun inscrit : rien à envoyer.")
    # On garde l'historique : une publication qui revient dans le flux ne repart pas
    enregistrer_etat(traites | actuels)


if __name__ == "__main__":
    main()
