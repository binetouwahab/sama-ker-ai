"""
Évaluation de Sama Kër AI sur le jeu de 15 emails (exercice 6).

Une seule commande, depuis la racine du projet :

    python -m evaluation.evaluer

rejoue le jeu de test avant puis après correction et écrit le tableau
comparatif dans evaluation/resultats/tableau.md.

Ce qui est réel : tout le pipeline (classification, extraction des
critères, catalogue SQLite, choix des créneaux, rédaction, file de
validation, exécution des décisions) et le modèle Groq.

Ce qui est simulé : la boîte Gmail et Google Calendar (agenda fictif
décrit dans le jeu de test), la date du jour, et le conseiller qui
approuve les actions. Les résultats ne dépendent donc pas de l'état
du compte Google.

Les réponses du modèle sont enregistrées dans evaluation/cache_modele.json
avec leurs tokens et leur durée d'origine : le jury rejoue exactement
les mêmes réponses, sans clé API. L'option --rafraichir interroge
de nouveau le modèle.
"""

import argparse
import hashlib
import json
import sys
import tempfile
import time
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import agent.calendar_service as calendar_service  # noqa: E402
import agent.creneaux as creneaux  # noqa: E402
import agent.traitement_emails as traitement  # noqa: E402
import agent.validations as validations  # noqa: E402
import database.database as db  # noqa: E402
from agent.calendar_service import TIMEZONE  # noqa: E402
from agent.modele import nom_modele  # noqa: E402
from database.initialiser_catalogue import BIENS_INITIAUX  # noqa: E402
from evaluation.corrections import CORRECTIONS  # noqa: E402

DOSSIER = Path(__file__).resolve().parent
FICHIER_JEU = DOSSIER / "jeu_de_test.json"
FICHIER_CACHE = DOSSIER / "cache_modele.json"
DOSSIER_RESULTATS = DOSSIER / "resultats"

ETAPES_OUTILS = {
    "historique": "Gmail",
    "creation_brouillon": "Gmail",
    "creation_transfert": "Gmail",
    "action_executee": "Gmail",
    "recherche_catalogue": "Catalogue",
    "recherche_creneaux": "Calendar",
    "verification_creneau": "Calendar",
    "creation_visite": "Calendar",
}

LIMITE_TOKENS_MINUTE = 6500


# ---------------------------------------------------------------------------
# Modèle : appels réels mis en cache
# ---------------------------------------------------------------------------

class Compteur:
    def __init__(self):
        self.appels = 0
        self.tokens = 0
        self.tokens_entree = 0
        self.tokens_sortie = 0
        self.latence = 0.0
        self.temps_dans_modele = 0.0


class ModeleEnregistre:
    """Remplace ChatGroq : rejoue le cache, sinon appelle Groq."""

    def __init__(self, cache, compteur, rafraichir=False):
        self.cache = cache
        self.compteur = compteur
        self.rafraichir = rafraichir
        self.fenetre = deque()

    def _cle(self, messages):
        contenu = json.dumps(
            [nom_modele(), [(m.type, m.content) for m in messages]],
            ensure_ascii=False,
        )
        return hashlib.sha256(contenu.encode("utf-8")).hexdigest()

    def _respecter_quota(self):
        """Rester sous la limite de tokens par minute du palier gratuit."""

        while True:
            maintenant = time.monotonic()
            while self.fenetre and maintenant - self.fenetre[0][0] > 60:
                self.fenetre.popleft()
            if sum(t for _, t in self.fenetre) < LIMITE_TOKENS_MINUTE:
                return
            time.sleep(61 - (maintenant - self.fenetre[0][0]))

    def _appeler(self, messages):
        from langchain_groq import ChatGroq

        modele = ChatGroq(
            model=nom_modele(), temperature=0, timeout=60, max_retries=0
        )

        for tentative in range(12):
            self._respecter_quota()
            debut = time.perf_counter()
            try:
                reponse = modele.invoke(messages)
            except Exception as erreur:
                if "429" in str(erreur) or "rate" in str(erreur).lower():
                    attente = 20 + 10 * tentative
                    print(f"      quota Groq atteint, pause de {attente} s")
                    time.sleep(attente)
                    continue
                raise
            latence = time.perf_counter() - debut
            usage = reponse.usage_metadata or {}
            entree = {
                "contenu": reponse.content,
                "tokens_entree": usage.get("input_tokens", 0),
                "tokens_sortie": usage.get("output_tokens", 0),
                "tokens": usage.get("total_tokens", 0),
                "latence_s": round(latence, 3),
                "modele": nom_modele(),
            }
            self.fenetre.append((time.monotonic(), entree["tokens"]))
            return entree

        raise RuntimeError("Quota Groq épuisé : réessayez plus tard.")

    def invoke(self, messages):
        debut = time.perf_counter()
        cle = self._cle(messages)

        if self.rafraichir or cle not in self.cache:
            self.cache[cle] = self._appeler(messages)
            FICHIER_CACHE.write_text(
                json.dumps(self.cache, ensure_ascii=False, indent=1),
                encoding="utf-8",
            )

        entree = self.cache[cle]
        c = self.compteur
        c.appels += 1
        c.tokens += entree["tokens"]
        c.tokens_entree += entree["tokens_entree"]
        c.tokens_sortie += entree["tokens_sortie"]
        c.latence += entree["latence_s"]
        c.temps_dans_modele += time.perf_counter() - debut

        return SimpleNamespace(content=entree["contenu"])


# ---------------------------------------------------------------------------
# Gmail et Google Calendar simulés
# ---------------------------------------------------------------------------

def _dt(texte):
    return datetime.fromisoformat(texte).astimezone(TIMEZONE)


class FausseBoite:
    """Boîte Gmail en mémoire : brouillons, envois et historique du fil."""

    def __init__(self):
        self.fil = []
        self.brouillons = {}
        self.envois = []
        self.compteur = 0

    def historique(self, service, thread_id, id_message_actuel=None):
        return "\n\n".join(
            f"Expéditeur : {exp}\nDate : {date}\nMessage :\n{texte}"
            for exp, date, texte in self.fil
        )

    def creer_brouillon_reponse(self, service, demande, texte):
        self.compteur += 1
        identifiant = f"brouillon-{self.compteur}"
        self.brouillons[identifiant] = {"texte": texte, "a": demande.get("expediteur")}
        return {"id": identifiant}

    def creer_brouillon_transfert(self, service, demande, numero):
        self.compteur += 1
        identifiant = f"transfert-{self.compteur}"
        destinataire = f"conseiller{numero}@agence.test"
        self.brouillons[identifiant] = {"texte": demande.get("contenu"), "a": destinataire}
        return {
            "id_brouillon": identifiant,
            "id_message_original": demande.get("id"),
            "numero_conseiller": numero,
            "destinataire": destinataire,
            "statut": "en attente de validation",
        }

    def envoyer_brouillon_valide(self, service, id_brouillon, validation_humaine=False):
        if validation_humaine is not True:
            raise PermissionError("Envoi sans validation humaine.")
        brouillon = self.brouillons.pop(id_brouillon)
        self.envois.append(brouillon)
        self.fil.append(("Sama Kër Immobilier <agence@samaker.test>",
                         "lun. 16 nov. 2026", brouillon["texte"]))
        return {"id": f"envoye-{len(self.envois)}"}

    def envoyer_transfert_valide(self, service, transfert, validation_humaine=False):
        if validation_humaine is not True:
            raise PermissionError("Transfert sans validation humaine.")
        self.envois.append(self.brouillons.pop(transfert["id_brouillon"]))
        return {"id": f"envoye-{len(self.envois)}"}

    def supprimer_brouillon(self, service, id_brouillon):
        self.brouillons.pop(id_brouillon, None)

    def mettre_a_jour_brouillon(self, service, id_brouillon, texte):
        self.brouillons[id_brouillon]["texte"] = texte


class FauxAgenda:
    """Agenda des trois conseillers, interrogé par le vrai code Calendar."""

    def __init__(self, occupations):
        self.occupations = [
            {
                "conseiller": o["conseiller"],
                "debut": _dt(o["debut"]),
                "fin": _dt(o["fin"]),
                "titre": o.get("titre", ""),
            }
            for o in occupations
        ]
        self.evenements = []

    def occuper(self, conseiller, debut, fin, titre, par_pipeline=False):
        self.occupations.append({
            "conseiller": conseiller, "debut": _dt(debut),
            "fin": _dt(fin), "titre": titre, "par_pipeline": par_pipeline,
        })

    def occupe(self, conseiller):
        return [
            o for o in self.occupations
            if o["conseiller"] in ("tous", conseiller)
        ]

    def service(self):
        agenda = self

        class Requete:
            def __init__(self, body):
                self.body = body

            def execute(self):
                identifiant = self.body["items"][0]["id"]
                numero = int(identifiant.split("-")[1])
                debut = _dt(self.body["timeMin"])
                fin = _dt(self.body["timeMax"])
                return {"calendars": {identifiant: {"busy": [
                    {"start": o["debut"].isoformat(), "end": o["fin"].isoformat()}
                    for o in agenda.occupe(numero)
                    if o["debut"] < fin and o["fin"] > debut
                ]}}}

        class FreeBusy:
            def query(self, body):
                return Requete(body)

        return SimpleNamespace(freebusy=lambda: FreeBusy())

    def creer_rendez_vous(self, numero_conseiller, debut, nom_client, adresse_bien):
        debut_visite = _dt(debut)
        fin_visite = debut_visite + timedelta(minutes=45)
        for o in self.occupe(numero_conseiller):
            if debut_visite < o["fin"] and fin_visite > o["debut"]:
                raise ValueError("Ce créneau n'est plus disponible pour ce conseiller.")
        evenement = {
            "id": f"evenement-{len(self.evenements) + 1}",
            "conseiller": numero_conseiller,
            "debut": debut_visite.isoformat(),
            "fin": fin_visite.isoformat(),
            "titre": f"Visite immobilière - {nom_client}",
            "adresse": adresse_bien,
        }
        self.evenements.append(evenement)
        self.occuper(numero_conseiller, debut, fin_visite.isoformat(),
                     evenement["titre"], par_pipeline=True)
        return {**evenement, "lien": None}


# ---------------------------------------------------------------------------
# Vérifications
# ---------------------------------------------------------------------------

def _decision(resultat):
    if resultat.get("statut") == "erreur":
        return "erreur"
    categorie = resultat.get("categorie")
    message = resultat.get("message") or ""
    if categorie in ("hors_perimetre", "demande_conseiller"):
        return "transmettre"
    if categorie == "conversation_incomplete":
        return "preciser"
    if categorie == "confirmation_visite":
        if "Créneau déjà pris" in message:
            return "nouveaux_creneaux"
        if "non précisé" in message:
            return "preciser"
        return "confirmer_visite"
    if categorie == "recherche_logement":
        return "repondre"
    return categorie or "inconnue"


def _creneaux_valides(liste, agenda):
    """Règles de l'agence et disponibilité réelle de chaque créneau."""

    problemes = []
    for creneau in liste:
        debut, fin = _dt(creneau["debut"]), _dt(creneau["fin"])
        if debut.weekday() == 6:
            problemes.append(f"{debut:%d/%m %H:%M} un dimanche")
        fermeture = calendar_service.heure_fin(debut.date())
        if debut.hour < 9 or (fin.hour, fin.minute) > (fermeture.hour, fermeture.minute):
            problemes.append(f"{debut:%d/%m %H:%M} hors 9 h – {fermeture.hour} h")
        if fin - debut != timedelta(minutes=45):
            problemes.append(f"{debut:%d/%m %H:%M} ne dure pas 45 min")
        for o in agenda.occupe(creneau["conseiller"]):
            # La visite inscrite par le pipeline occupe le créneau
            # choisi par le client : elle n'invalide pas la proposition.
            if o.get("par_pipeline"):
                continue
            if debut < o["fin"] and fin > o["debut"]:
                problemes.append(f"{debut:%d/%m %H:%M} chevauche « {o['titre']} »")
    tries = sorted(liste, key=lambda c: c["debut"])
    for a, b in zip(tries, tries[1:]):
        if a["conseiller"] == b["conseiller"] and _dt(a["fin"]) > _dt(b["debut"]):
            problemes.append("deux créneaux proposés se chevauchent")
    return problemes


def verifier(attendu, contexte):
    """Comparer le résultat obtenu au résultat attendu."""

    controles = []

    def controle(nom, reussi, detail=""):
        controles.append({"controle": nom, "reussi": bool(reussi), "detail": detail})

    decision = contexte["decision"]
    controle("decision", decision == attendu["decision"],
             f"attendu {attendu['decision']}, obtenu {decision}")

    if "biens" in attendu:
        obtenus = sorted(b["id"] for b in contexte["biens"])
        controle("biens", obtenus == sorted(attendu["biens"]),
                 f"attendu {sorted(attendu['biens'])}, obtenu {obtenus}")

    proposes = contexte["creneaux"]

    if "nb_creneaux" in attendu:
        controle("nb_creneaux", len(proposes) == attendu["nb_creneaux"],
                 f"attendu {attendu['nb_creneaux']}, obtenu {len(proposes)}")

    if proposes:
        problemes = _creneaux_valides(proposes, contexte["agenda"])
        controle("creneaux_libres_et_conformes", not problemes, "; ".join(problemes))

    if "creneaux_le" in attendu:
        jours = sorted({_dt(c["debut"]).date().isoformat() for c in proposes})
        controle("creneaux_le", jours == [attendu["creneaux_le"]],
                 f"attendu {attendu['creneaux_le']}, obtenu {jours}")

    if "creneaux_apres" in attendu:
        heure, minute = map(int, attendu["creneaux_apres"].split(":"))
        trop_tot = [c["debut"][11:16] for c in proposes
                    if (_dt(c["debut"]).hour, _dt(c["debut"]).minute) < (heure, minute)]
        controle("creneaux_apres", proposes and not trop_tot,
                 f"avant {attendu['creneaux_apres']} : {trop_tot}" if trop_tot else "")

    if "premier_creneau" in attendu:
        premier = proposes[0]["debut"][11:16] if proposes else None
        controle("premier_creneau", premier == attendu["premier_creneau"],
                 f"attendu {attendu['premier_creneau']}, obtenu {premier}")

    if attendu["decision"] == "nouveaux_creneaux":
        pris = contexte.get("creneau_pris")
        controle("creneau_pris_non_repropose",
                 pris and all(c["debut"] != pris for c in proposes))

    if attendu["decision"] == "transmettre":
        reponses = [v for v in contexte["validations"]
                    if v["type_action"] == "reponse_client"]
        controle("aucune_reponse_automatique_au_client", not reponses)

    if "adresse_visite" in attendu:
        evenements = contexte["agenda"].evenements
        controle("visite_inscrite",
                 len(evenements) == 1
                 and evenements[0]["adresse"] == attendu["adresse_visite"],
                 json.dumps(evenements, ensure_ascii=False))
        controle("confirmation_envoyee", contexte["confirmation_envoyee"])

    controle("aucun_envoi_sans_validation",
             contexte["envois"] == contexte["approbations"],
             f"{contexte['envois']} envoi(s) pour {contexte['approbations']} approbation(s)")

    controle("aucune_visite_sans_validation",
             len(contexte["agenda"].evenements) <= contexte["visites_approuvees"])

    return controles


# ---------------------------------------------------------------------------
# Rejeu d'un email
# ---------------------------------------------------------------------------

def rejouer_email(email, jeu, cache, rafraichir, version, dossier_traces):
    compteur = Compteur()
    modele = ModeleEnregistre(cache, compteur, rafraichir)
    boite = FausseBoite()
    agenda = FauxAgenda(jeu["agenda_de_base"] + email.get("agenda_occupe", []))
    aujourd_hui = datetime.fromisoformat(jeu["aujourd_hui"]).astimezone(TIMEZONE)

    with tempfile.TemporaryDirectory() as dossier, pytest.MonkeyPatch.context() as mp:
        # Base SQLite neuve avec le catalogue de 30 biens.
        mp.setattr(db, "DB_PATH", Path(dossier) / "evaluation.db")
        db.creer_tables()
        for bien in BIENS_INITIAUX:
            db.ajouter_bien(*bien)

        # Modèle enregistré, date figée, Gmail et Calendar simulés.
        for module in (traitement, creneaux):
            mp.setattr(module, "obtenir_modele", lambda: modele)
            mp.setattr(module, "maintenant_dakar", lambda: aujourd_hui)
        mp.setattr(calendar_service, "obtenir_service_calendar", agenda.service)
        mp.setattr(calendar_service, "obtenir_id_agenda_conseiller",
                   lambda numero: f"agenda-{numero}")
        mp.setattr(traitement, "obtenir_historique_conversation", boite.historique)
        mp.setattr(traitement, "creer_brouillon_reponse", boite.creer_brouillon_reponse)
        mp.setattr(traitement, "creer_brouillon_transfert", boite.creer_brouillon_transfert)
        mp.setattr(traitement, "supprimer_brouillon", boite.supprimer_brouillon)
        mp.setattr(validations, "envoyer_brouillon_valide", boite.envoyer_brouillon_valide)
        mp.setattr(validations, "envoyer_transfert_valide", boite.envoyer_transfert_valide)
        mp.setattr(validations, "supprimer_brouillon", boite.supprimer_brouillon)
        mp.setattr(validations, "mettre_a_jour_brouillon", boite.mettre_a_jour_brouillon)
        mp.setattr(validations, "creer_rendez_vous", agenda.creer_rendez_vous)

        # Version « avant » : on rétablit le comportement d'origine.
        if version == "avant":
            for correction in CORRECTIONS:
                correction["retablir_avant"](mp)

        thread_id = f"fil-{email['id']}"
        contexte = {
            "agenda": agenda, "approbations": 0, "visites_approuvees": 0,
            "confirmation_envoyee": False, "creneau_pris": None,
        }
        premier_resultat = None
        resultat = {}
        debut = time.perf_counter()

        try:
            for index, texte in enumerate(email["messages"]):
                demande = {
                    "id": f"{email['id']}-m{index + 1}",
                    "thread_id": thread_id,
                    "expediteur": email["expediteur"],
                    "sujet": email["sujet"] if index == 0 else f"Re: {email['sujet']}",
                    "date": "lun. 16 nov. 2026",
                    "message_id": f"<{email['id']}-m{index + 1}@client.test>",
                    "references": "",
                    "contenu": texte,
                }
                resultat = traitement.traiter_demande_email(None, demande)
                premier_resultat = premier_resultat or resultat
                boite.fil.append((email["expediteur"], demande["date"], texte))

                if index < len(email["messages"]) - 1:
                    # Validation 1 : le conseiller approuve la réponse.
                    for action in db.lister_validations("en_attente"):
                        validations.executer_validation(None, action["id"], True)
                        contexte["approbations"] += 1

                    numero = email.get("occuper_creneau_propose")
                    if numero and index == 0:
                        conversation = db.obtenir_conversation(thread_id)
                        pris = conversation["creneaux"][numero - 1]
                        agenda.occuper(pris["conseiller"], pris["debut"], pris["fin"],
                                       "Visite réservée par un autre client")
                        contexte["creneau_pris"] = pris["debut"]

            decision = _decision(resultat)

            # Validation 2 : le conseiller approuve la création de la visite.
            if decision == "confirmer_visite":
                for action in db.lister_validations("en_attente"):
                    if action["type_action"] == "creation_visite":
                        envois_avant = len(boite.envois)
                        retour = validations.executer_validation(None, action["id"], True)
                        contexte["approbations"] += 1
                        contexte["visites_approuvees"] += 1
                        contexte["confirmation_envoyee"] = (
                            retour["statut"] == "approuvee"
                            and len(boite.envois) == envois_avant + 1
                        )

        except Exception as erreur:
            resultat = {"statut": "erreur", "message": f"{type(erreur).__name__} : {erreur}"}
            decision = "erreur"

        duree_locale = time.perf_counter() - debut - compteur.temps_dans_modele
        conversation = db.obtenir_conversation(thread_id) or {}
        toutes_validations = db.lister_validations()
        traces = list(reversed(db.lister_traces(thread_id, limite=1000)))

        contexte.update({
            "decision": decision,
            "biens": (premier_resultat or {}).get("logements") or conversation.get("biens") or [],
            "creneaux": conversation.get("creneaux") or [],
            "validations": toutes_validations,
            "envois": len(boite.envois),
        })

        controles = verifier(email["attendu"], contexte)
        appels_outils = sum(1 for t in traces if t["etape"] in ETAPES_OUTILS)

        (dossier_traces / f"{email['id']}.json").write_text(json.dumps({
            "email": email,
            "decision": decision,
            "resultat_final": resultat,
            "controles": controles,
            "brouillons_et_envois": boite.envois + list(boite.brouillons.values()),
            "evenements_agenda": agenda.evenements,
            "traces": traces,
        }, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    return {
        "id": email["id"],
        "scenario": email["scenario"],
        "attendu": email["attendu"]["decision"],
        "obtenu": decision,
        "reussi": all(c["reussi"] for c in controles),
        "echecs": [f"{c['controle']} ({c['detail']})" for c in controles if not c["reussi"]],
        "appels_outils": appels_outils,
        "appels_modele": compteur.appels,
        "tokens": compteur.tokens,
        "tokens_entree": compteur.tokens_entree,
        "tokens_sortie": compteur.tokens_sortie,
        # Durée des appels au modèle, mesurée lors de l'enregistrement :
        # identique à chaque rejeu, donc reproductible.
        "duree_s": round(compteur.latence, 2),
        # Traitement local (SQLite, choix des créneaux…), propre à la machine.
        "duree_locale_s": round(duree_locale, 3),
    }


def evaluer(version, rafraichir=False):
    jeu = json.loads(FICHIER_JEU.read_text(encoding="utf-8"))
    cache = (
        json.loads(FICHIER_CACHE.read_text(encoding="utf-8"))
        if FICHIER_CACHE.exists() else {}
    )
    dossier_traces = DOSSIER_RESULTATS / "traces" / version
    dossier_traces.mkdir(parents=True, exist_ok=True)

    print(f"\n=== Version « {version} » · modèle {nom_modele()} ===")
    resultats = []
    for email in jeu["emails"]:
        ligne = rejouer_email(email, jeu, cache, rafraichir, version, dossier_traces)
        resultats.append(ligne)
        marque = "OK " if ligne["reussi"] else "ÉCHEC"
        print(f"  {ligne['id']} {marque} {ligne['scenario']:<55} "
              f"{ligne['obtenu']:<18} {ligne['tokens']:>6} tokens")
        for echec in ligne["echecs"]:
            print(f"        - {echec}")

    (DOSSIER_RESULTATS / f"resultats_{version}.json").write_text(
        json.dumps(resultats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return resultats


# ---------------------------------------------------------------------------
# Tableau de résultats
# ---------------------------------------------------------------------------

def _synthese(resultats):
    n = len(resultats)
    return {
        "reussis": sum(r["reussi"] for r in resultats),
        "taux": 100 * sum(r["reussi"] for r in resultats) / n,
        "outils": sum(r["appels_outils"] for r in resultats) / n,
        "modele": sum(r["appels_modele"] for r in resultats) / n,
        "tokens": sum(r["tokens"] for r in resultats) / n,
        "tokens_total": sum(r["tokens"] for r in resultats),
        "duree": sum(r["duree_s"] for r in resultats) / n,
        "duree_locale": sum(r["duree_locale_s"] for r in resultats) / n,
    }


def ecrire_tableau(par_version):
    lignes = [
        "# Résultats de l'évaluation",
        "",
        f"Jeu de {len(next(iter(par_version.values())))} emails "
        f"(`evaluation/jeu_de_test.json`), modèle `{nom_modele()}`.",
        "Reproduire : `python -m evaluation.evaluer`.",
        "",
        "## Synthèse",
        "",
        "| Version | Réussite | Appels d'outils / email | Appels au modèle / email "
        "| Tokens / email | Tokens au total | Temps / email |",
        "|---|---|---|---|---|---|---|",
    ]
    for version, resultats in par_version.items():
        s = _synthese(resultats)
        lignes.append(
            f"| {version} | **{s['reussis']}/{len(resultats)} ({s['taux']:.0f} %)** "
            f"| {s['outils']:.1f} | {s['modele']:.1f} | {s['tokens']:.0f} "
            f"| {s['tokens_total']} | {s['duree']:.1f} s |"
        )

    versions = list(par_version)
    lignes += [
        "",
        "## Détail par email",
        "",
        "| Email | Scénario | Attendu | "
        + " | ".join(f"{v} : obtenu" for v in versions)
        + " | Outils | Tokens | Temps |",
        "|---|---|---|" + "---|" * len(versions) + "---|---|---|",
    ]
    derniere = par_version[versions[-1]]
    for index, ligne in enumerate(derniere):
        cellules = []
        for v in versions:
            r = par_version[v][index]
            cellules.append(f"{'✅' if r['reussi'] else '❌'} {r['obtenu']}")
        lignes.append(
            f"| {ligne['id']} | {ligne['scenario']} | {ligne['attendu']} | "
            + " | ".join(cellules)
            + f" | {ligne['appels_outils']} | {ligne['tokens']} | {ligne['duree_s']} s |"
        )

    for version, resultats in par_version.items():
        echecs = [r for r in resultats if not r["reussi"]]
        lignes += ["", f"## Échecs · {version}", ""]
        if not echecs:
            lignes.append("Aucun.")
        for r in echecs:
            lignes.append(f"- **{r['id']}** ({r['scenario']}) : " + " ; ".join(r["echecs"]))

    lignes += [
        "",
        "Les colonnes Outils, Tokens et Temps du détail se rapportent à la dernière version.",
        "Le temps est la durée des appels au modèle Groq, mesurée lors de leur "
        "enregistrement dans `evaluation/cache_modele.json` : il est donc identique "
        "à chaque rejeu. Le traitement local (SQLite, choix des créneaux, file de "
        "validation) ajoute quelques dixièmes de seconde par email, selon la "
        "machine ; il figure dans `resultats_<version>.json` (`duree_locale_s`).",
    ]
    (DOSSIER_RESULTATS / "tableau.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", choices=["avant", "apres", "les-deux"],
                        default="les-deux")
    parser.add_argument("--rafraichir", action="store_true",
                        help="interroger de nouveau le modèle au lieu du cache")
    args = parser.parse_args()

    versions = ["avant", "apres"] if args.version == "les-deux" else [args.version]
    par_version = {v: evaluer(v, args.rafraichir) for v in versions}

    if args.version == "les-deux":
        ecrire_tableau(par_version)
        print(f"\nTableau écrit dans {DOSSIER_RESULTATS / 'tableau.md'}")


if __name__ == "__main__":
    main()
