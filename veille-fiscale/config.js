/* =====================================================================
   Air Digital Vision — Veille Fiscalité · Comptabilité · Audit
   Fichier de configuration éditable (aucun code à toucher ailleurs).
   - ADV_SPONSORS : encarts sponsorisés (fil, colonne, bandeau outils)
   - ADV_SOLUTIONS : catalogue des outils de veille open source & payants
   - ADV_OFFRES : offres Air Digital Vision
   ===================================================================== */

window.ADV_CONTACT = "contact@airdigitalvision.org";
/* Formulaire d'inscription Brevo (liste « Veille fiscale », double confirmation) */
window.ADV_BREVO_FORM_URL = "https://d412e3ac.sibforms.com/serve/MUIFALVQ0l4buXrBaKZMvK1_I1SqsEj1ZV_Jj9P2re_82-cWaF1ujWr6jla_EBgfZLQ0J0Q3PFvB1XDPv3msokZpiMdtx6YLqCGdx3kM_XB0pv1UC6Vd4-Qb_0-zRngR3fPQItYHEgJH2rYifZC_LQdmEYh7j9cWBk0n5-sqS-6W_ZWDe9H3v_bsYbw_mVASQ32T2BmrnnEhNP6rLQ==";
window.ADV_SITE = "https://airdigitalvision.org";
window.ADV_UTM = "utm_source=veille-audit&utm_medium=site&utm_campaign=";

/* Emplacements : "fil" (inséré entre les articles), "colonne" (barre latérale),
   "outils" (carte mise en avant dans le comparatif).
   Chaque encart reste étiqueté « Sponsorisé » ou « Partenaire » (obligation
   d'identification de la publicité — art. 20 LCEN). */
window.ADV_SPONSORS = [
  {
    emplacement: "fil",
    etiquette: "Sponsorisé · Air Digital Vision",
    titre: "Une veille IA réglée sur vos clients, pas sur tout le monde",
    texte: "Nous filtrons les publications selon vos dossiers (TVA, IS, CAC, durabilité) et vous envoyons seulement ce qui change quelque chose.",
    cta: "Voir l'offre Veille IA",
    lien: "mailto:contact@airdigitalvision.org?subject=Offre%20Veille%20IA",
    campagne: "veille-ia-fil"
  },
  {
    emplacement: "fil",
    etiquette: "Sponsorisé · Air Digital Vision",
    titre: "Votre équipe passe combien d'heures par semaine à chercher l'info ?",
    texte: "Audit gratuit de 30 minutes : on cartographie vos sources et on chiffre le temps récupérable.",
    cta: "Réserver l'audit",
    lien: "mailto:contact@airdigitalvision.org?subject=Audit%20veille%2030%20min",
    campagne: "audit-fil"
  },
  {
    emplacement: "fil",
    annonceur: "DMC Technologies",
    etiquette: "Sponsorisé · DMC Technologies",
    titre: "Votre site web refait, rapide et sans frais d'hébergement",
    texte: "DMC Technologies conçoit des sites modernes, hébergés sur GitHub Pages ou Vercel, et accompagne votre transformation digitale depuis plus de 10 ans.",
    cta: "Découvrir DMC Technologies",
    lien: "https://dmc-technologies.fr",
    campagne: "dmc-site-fil"
  },
  {
    emplacement: "colonne",
    annonceur: "DMC Technologies",
    etiquette: "Partenaire · DMC Technologies",
    titre: "Conseil IT & transformation digitale",
    texte: "Plus de 10 ans d'expérience auprès de grands comptes, en France et en Afrique centrale et de l'Ouest.",
    cta: "dmc-technologies.fr",
    lien: "https://dmc-technologies.fr",
    campagne: "dmc-colonne"
  },
  {
    emplacement: "bandeau",
    annonceur: "Air Digital Vision",
    etiquette: "Espace partenaire",
    titre: "Air Digital Vision",
    sousTitre: "Veille IA · Automatisation · Formation",
    texte: "La veille, l'automatisation et la formation IA pensées pour les TPE, cabinets et institutions, avec des outils souverains.",
    cta: "Parler à un expert",
    lien: "mailto:contact@airdigitalvision.org?subject=Contact%20depuis%20la%20veille",
    campagne: "adv-bandeau",
    style: "nuit"
  },
  {
    emplacement: "bandeau",
    annonceur: "DMC Technologies",
    etiquette: "Espace partenaire",
    titre: "DMC Technologies",
    sousTitre: "Conseil IT · Sites web · Transformation digitale",
    texte: "Création de sites web, migration vers le cloud et conseil en transformation digitale, en France et en Afrique.",
    cta: "Visiter dmc-technologies.fr",
    lien: "https://dmc-technologies.fr",
    campagne: "dmc-bandeau",
    style: "clair"
  },
  {
    emplacement: "colonne",
    etiquette: "Partenaire",
    titre: "Formation IA & sécurité pour cabinets",
    texte: "Une demi-journée pour utiliser l'IA sans exposer les données de vos clients.",
    cta: "Programme et dates",
    lien: "mailto:contact@airdigitalvision.org?subject=Formation%20IA%20cabinet",
    campagne: "formation-colonne"
  },
  {
    emplacement: "outils",
    etiquette: "Partenaire · Mise en place",
    titre: "Vous voulez la pile open source sans la maintenir ?",
    texte: "Air Digital Vision installe FreshRSS, changedetection.io et n8n sur un hébergement souverain, et vous forme à les utiliser.",
    cta: "Demander un devis",
    lien: "mailto:contact@airdigitalvision.org?subject=Mise%20en%20place%20veille%20open%20source",
    campagne: "integration-outils"
  }
];

/* Besoins couverts (filtres du comparatif) */
window.ADV_BESOINS = {
  agreger: "Agréger les sources",
  surveiller: "Surveiller des pages",
  automatiser: "Automatiser & alerter",
  ia: "Résumer avec l'IA",
  juridique: "Veille juridique pro",
  archiver: "Archiver & partager",
  social: "Presse & réseaux"
};

/* type : "open" (open source) ou "payant" */
window.ADV_SOLUTIONS = [
  // ---------- Open source ----------
  { nom: "FreshRSS", type: "open", modele: "Gratuit · auto-hébergé", licence: "AGPL-3.0",
    besoins: ["agreger"], url: "https://freshrss.org",
    pitch: "Lecteur de flux RSS multi-utilisateurs, filtres, étiquettes et API pour applis mobiles.",
    ideal: "Centraliser Légifrance, BOFiP, ANC et H2A pour toute l'équipe." },
  { nom: "Miniflux", type: "open", modele: "Gratuit · auto-hébergé", licence: "Apache-2.0",
    besoins: ["agreger"], url: "https://miniflux.app",
    pitch: "Lecteur RSS minimaliste et très léger, règles de filtrage par mots-clés.",
    ideal: "Un poste ou un petit cabinet qui veut aller à l'essentiel." },
  { nom: "RSS-Bridge", type: "open", modele: "Gratuit · auto-hébergé", licence: "Unlicense",
    besoins: ["agreger", "social"], url: "https://github.com/RSS-Bridge/rss-bridge",
    pitch: "Génère des flux RSS pour des sites qui n'en proposent pas.",
    ideal: "Suivre une page d'actualités d'un ordre professionnel sans flux." },
  { nom: "changedetection.io", type: "open", modele: "Gratuit · auto-hébergé (offre hébergée payante)", licence: "Apache-2.0",
    besoins: ["surveiller", "automatiser"], url: "https://changedetection.io",
    pitch: "Alerte dès qu'une page web change : barème, formulaire, FAQ officielle.",
    ideal: "Surveiller une page impots.gouv.fr ou une notice qui évolue sans prévenir." },
  { nom: "n8n", type: "open", modele: "Gratuit en auto-hébergé (licence fair-code)", licence: "Sustainable Use",
    besoins: ["automatiser", "ia"], url: "https://n8n.io",
    pitch: "Automatisations visuelles : flux → tri → résumé IA → e-mail, Teams ou Slack.",
    ideal: "Envoyer à chaque associé uniquement les alertes de son périmètre." },
  { nom: "Huginn", type: "open", modele: "Gratuit · auto-hébergé", licence: "MIT",
    besoins: ["automatiser", "surveiller"], url: "https://github.com/huginn/huginn",
    pitch: "Agents qui lisent le web, détectent des événements et déclenchent des actions.",
    ideal: "Profils techniques qui veulent des scénarios de veille sur mesure." },
  { nom: "Ollama", type: "open", modele: "Gratuit · exécution locale", licence: "MIT",
    besoins: ["ia"], url: "https://ollama.com",
    pitch: "Fait tourner des modèles d'IA sur vos propres machines pour résumer les textes.",
    ideal: "Résumer des publications sans envoyer de données hors du cabinet." },
  { nom: "Wallabag", type: "open", modele: "Gratuit · auto-hébergé", licence: "MIT",
    besoins: ["archiver"], url: "https://wallabag.org",
    pitch: "Sauvegarde les articles pour les relire plus tard, même si la page disparaît.",
    ideal: "Garder une trace datée d'une doctrine au moment où vous l'avez appliquée." },

  // ---------- Payants ----------
  { nom: "Feedly", type: "payant", modele: "Freemium · abonnement", licence: "Propriétaire",
    besoins: ["agreger", "ia"], url: "https://feedly.com",
    pitch: "Lecteur de flux en ligne avec tri et résumés assistés par IA dans les offres payantes.",
    ideal: "Démarrer en 10 minutes sans rien installer." },
  { nom: "Inoreader", type: "payant", modele: "Freemium · abonnement", licence: "Propriétaire",
    besoins: ["agreger", "automatiser", "archiver"], url: "https://www.inoreader.com",
    pitch: "Lecteur RSS avec règles automatiques, recherche plein texte et surveillance de pages.",
    ideal: "Un indépendant qui veut des règles sans serveur à gérer." },
  { nom: "Visualping", type: "payant", modele: "Freemium · abonnement", licence: "Propriétaire",
    besoins: ["surveiller"], url: "https://visualping.io",
    pitch: "Surveillance visuelle de pages web avec alertes par e-mail.",
    ideal: "Suivre quelques pages critiques, zéro configuration technique." },
  { nom: "Make", type: "payant", modele: "Freemium · abonnement", licence: "Propriétaire",
    besoins: ["automatiser", "ia"], url: "https://www.make.com",
    pitch: "Automatisations en glisser-déposer, nombreux connecteurs (Outlook, Teams, Notion…).",
    ideal: "Automatiser la diffusion sans héberger n8n." },
  { nom: "Doctrine", type: "payant", modele: "Abonnement", licence: "Propriétaire",
    besoins: ["juridique", "ia"], url: "https://www.doctrine.fr",
    pitch: "Plateforme d'information juridique : jurisprudence, textes, alertes et recherche IA.",
    ideal: "Suivre le contentieux fiscal et la jurisprudence en détail." },
  { nom: "Lefebvre Dalloz (Navis)", type: "payant", modele: "Abonnement · sur devis", licence: "Propriétaire",
    besoins: ["juridique"], url: "https://www.lefebvre-dalloz.fr",
    pitch: "Fonds documentaire fiscal, comptable et social commenté par des experts.",
    ideal: "Les cabinets qui veulent l'analyse doctrinale, pas seulement le texte brut." },
  { nom: "Mention", type: "payant", modele: "Abonnement", licence: "Propriétaire",
    besoins: ["social"], url: "https://mention.com",
    pitch: "Écoute du web et des réseaux sociaux sur vos mots-clés.",
    ideal: "Suivre l'e-réputation du cabinet ou d'un client." },
  { nom: "Digimind", type: "payant", modele: "Sur devis", licence: "Propriétaire",
    besoins: ["social", "agreger"], url: "https://www.digimind.com",
    pitch: "Suite de veille stratégique et concurrentielle pour grandes organisations.",
    ideal: "Directions financières et institutions avec une cellule de veille." }
];

window.ADV_OFFRES = [
  { num: "01", titre: "Transformation digitale",
    question: "Vos outils se parlent-ils vraiment ?",
    etapes: ["Audit de vos systèmes d'information", "Automatisation des tâches répétitives", "Mise en place et suivi"],
    sujet: "Transformation digitale" },
  { num: "02", titre: "Veille IA",
    question: "Combien d'alertes lisez-vous pour rien ?",
    etapes: ["Choix des sources et des sujets", "Tri et résumé par IA souveraine", "Diffusion ciblée à chaque équipe"],
    sujet: "Veille IA" },
  { num: "03", titre: "Formation & sensibilisation",
    question: "Votre équipe utilise-t-elle l'IA sans risque ?",
    etapes: ["IA et systèmes d'information", "Sécurité IT au quotidien", "Éducation financière"],
    sujet: "Formation" }
];
