
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


# Déterminer le chemin de la base de données
BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "sama_ker.db"


def obtenir_connexion():
    """Créer une connexion à la base de données SQLite."""
    connexion = sqlite3.connect(DB_PATH)
    return connexion


def creer_tables():
    """Créer les tables nécessaires au projet."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    # Table du catalogue immobilier
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS biens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_bien TEXT NOT NULL,
            quartier TEXT NOT NULL,
            adresse TEXT NOT NULL,
            loyer INTEGER NOT NULL,
            nombre_pieces INTEGER,
            disponible INTEGER NOT NULL DEFAULT 1
        )
    """)

    # Table de répartition automatique des conseillers
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS repartition_conseillers (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            prochain_conseiller INTEGER NOT NULL
            CHECK (prochain_conseiller BETWEEN 1 AND 3)
        )
    """)

    # Initialiser la répartition uniquement si elle n'existe pas
    curseur.execute("""
        INSERT OR IGNORE INTO repartition_conseillers (
            id,
            prochain_conseiller
        )
        VALUES (1, 1)
    """)


    # Table de suivi des emails reçus
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS emails_suivis (
            id_message TEXT PRIMARY KEY,
            thread_id TEXT NOT NULL,
            statut TEXT NOT NULL DEFAULT 'en_cours',
            date_traitement DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Tables du pipeline complet (conversations, validations, traces)
    connexion.executescript(SCHEMA_PIPELINE)

    connexion.commit()
    connexion.close()


def ajouter_bien(type_bien, quartier, adresse, loyer, nombre_pieces, disponible=1):
    """Ajouter un bien immobilier dans le catalogue."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        INSERT INTO biens (
            type_bien,
            quartier,
            adresse,
            loyer,
            nombre_pieces,
            disponible
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        type_bien,
        quartier,
        adresse,
        loyer,
        nombre_pieces,
        disponible
    ))

    connexion.commit()
    connexion.close()


def obtenir_tous_les_biens():
    """Récupérer tous les biens immobiliers du catalogue."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        SELECT *
        FROM biens
    """)

    biens = curseur.fetchall()
    connexion.close()

    return biens


def rechercher_biens(
    type_bien=None,
    quartier=None,
    loyer_max=None,
    nombre_pieces=None,
    disponible=1
):
    """Rechercher des biens immobiliers selon plusieurs critères."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    conditions = []
    valeurs = []

    if type_bien is not None:
        conditions.append("LOWER(type_bien) = LOWER(?)")
        valeurs.append(type_bien)

    if quartier is not None:
        conditions.append("quartier LIKE ?")
        valeurs.append(f"%{quartier}%")

    if loyer_max is not None:
        conditions.append("loyer <= ?")
        valeurs.append(loyer_max)

    if nombre_pieces is not None:
        conditions.append("nombre_pieces = ?")
        valeurs.append(nombre_pieces)

    if disponible is not None:
        conditions.append("disponible = ?")
        valeurs.append(disponible)

    requete = "SELECT * FROM biens"

    if conditions:
        requete += " WHERE " + " AND ".join(conditions)

    curseur.execute(requete, valeurs)

    biens = curseur.fetchall()
    connexion.close()

    return biens


def modifier_bien(
    id_bien,
    type_bien=None,
    quartier=None,
    adresse=None,
    loyer=None,
    nombre_pieces=None,
    disponible=None
):
    """Modifier les informations d'un bien immobilier."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    modifications = []
    valeurs = []

    if type_bien is not None:
        modifications.append("type_bien = ?")
        valeurs.append(type_bien)

    if quartier is not None:
        modifications.append("quartier = ?")
        valeurs.append(quartier)

    if adresse is not None:
        modifications.append("adresse = ?")
        valeurs.append(adresse)

    if loyer is not None:
        modifications.append("loyer = ?")
        valeurs.append(loyer)

    if nombre_pieces is not None:
        modifications.append("nombre_pieces = ?")
        valeurs.append(nombre_pieces)

    if disponible is not None:
        modifications.append("disponible = ?")
        valeurs.append(disponible)

    if not modifications:
        connexion.close()
        return False

    requete = "UPDATE biens SET " + ", ".join(modifications)
    requete += " WHERE id = ?"

    valeurs.append(id_bien)

    curseur.execute(requete, valeurs)

    connexion.commit()

    resultat = curseur.rowcount > 0

    connexion.close()

    return resultat


def supprimer_bien(id_bien):
    """Supprimer un bien immobilier du catalogue."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        DELETE FROM biens
        WHERE id = ?
    """, (id_bien,))

    connexion.commit()

    resultat = curseur.rowcount > 0

    connexion.close()

    return resultat


def obtenir_bien_par_id(id_bien):
    """Récupérer un bien immobilier à partir de son identifiant."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        SELECT *
        FROM biens
        WHERE id = ?
    """, (id_bien,))

    bien = curseur.fetchone()
    connexion.close()

    return bien


def attribuer_prochain_conseiller():
    """
    Attribuer automatiquement le prochain conseiller.

    La répartition suit l'ordre 1, 2, 3, puis recommence.
    """

    connexion = obtenir_connexion()

    try:
        # Empêcher deux traitements simultanés de lire
        # le même numéro de conseiller.
        connexion.execute("BEGIN IMMEDIATE")

        curseur = connexion.cursor()

        curseur.execute("""
            SELECT prochain_conseiller
            FROM repartition_conseillers
            WHERE id = 1
        """)

        resultat = curseur.fetchone()

        if resultat is None:
            raise RuntimeError(
                "La table de répartition n'est pas initialisée. "
                "Exécute d'abord creer_tables()."
            )

        numero_conseiller = resultat[0]

        prochain = (numero_conseiller % 3) + 1

        curseur.execute("""
            UPDATE repartition_conseillers
            SET prochain_conseiller = ?
            WHERE id = 1
        """, (prochain,))

        connexion.commit()

        return numero_conseiller

    except Exception:
        connexion.rollback()
        raise

    finally:
        connexion.close()



def revendiquer_email(id_message, thread_id):
    """
    Réserver un email pour éviter de le traiter deux fois.
    Retourne True si l'email peut être traité.
    """

    connexion = obtenir_connexion()

    try:
        connexion.execute("BEGIN IMMEDIATE")

        curseur = connexion.cursor()

        curseur.execute("""
            INSERT OR IGNORE INTO emails_suivis (
                id_message,
                thread_id,
                statut
            )
            VALUES (?, ?, 'en_cours')
        """, (id_message, thread_id))

        if curseur.rowcount == 0:
            # Autoriser une nouvelle tentative si le précédent
            # traitement s'est terminé en erreur.
            curseur.execute("""
                UPDATE emails_suivis
                SET statut = 'en_cours',
                    date_traitement = CURRENT_TIMESTAMP
                WHERE id_message = ?
                AND statut = 'erreur'
            """, (id_message,))

        autorise = curseur.rowcount > 0

        connexion.commit()

        return autorise

    except Exception:
        connexion.rollback()
        raise

    finally:
        connexion.close()


def terminer_traitement_email(id_message):
    """Marquer un email comme traité."""

    connexion = obtenir_connexion()

    try:
        curseur = connexion.cursor()

        curseur.execute("""
            UPDATE emails_suivis
            SET statut = 'traite'
            WHERE id_message = ?
        """, (id_message,))

        connexion.commit()

        return curseur.rowcount > 0

    finally:
        connexion.close()


def marquer_email_en_erreur(id_message):
    """Marquer un email dont le traitement a échoué."""

    connexion = obtenir_connexion()

    try:
        curseur = connexion.cursor()

        curseur.execute("""
            UPDATE emails_suivis
            SET statut = 'erreur'
            WHERE id_message = ?
        """, (id_message,))

        connexion.commit()

        return curseur.rowcount > 0

    finally:
        connexion.close()




def obtenir_messages_suivis():
    """Récupérer les identifiants, conversations et statuts des messages suivis."""

    connexion = obtenir_connexion()

    try:
        curseur = connexion.cursor()

        curseur.execute("""
            SELECT id_message, thread_id, statut
            FROM emails_suivis
        """)

        messages = curseur.fetchall()

        return [
            {
                "id_message": message[0],
                "thread_id": message[1],
                "statut": message[2]
            }
            for message in messages
        ]

    finally:
        connexion.close()


# ---------------------------------------------------------------------------
# PIPELINE COMPLET (exercice 5)
#
# Quatre tables complètent le suivi des emails :
# - conversations : état de chaque fil Gmail d'un message à l'autre ;
# - validations : file des actions qui attendent l'accord d'un conseiller ;
# - reservations_visites : verrou qui empêche deux visites sur le même créneau ;
# - traces : journal de chaque étape du traitement.
# ---------------------------------------------------------------------------

SCHEMA_PIPELINE = """
    CREATE TABLE IF NOT EXISTS conversations (
        thread_id TEXT PRIMARY KEY,
        etat TEXT NOT NULL,
        expediteur TEXT,
        nom_client TEXT,
        sujet TEXT,
        numero_conseiller INTEGER,
        criteres TEXT,
        biens TEXT,
        creneaux TEXT,
        derniere_demande TEXT,
        visite TEXT,
        cree_le TEXT NOT NULL,
        maj_le TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS validations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id TEXT,
        id_message TEXT,
        type_action TEXT NOT NULL,
        titre TEXT NOT NULL,
        contenu TEXT,
        id_brouillon TEXT,
        donnees TEXT,
        statut TEXT NOT NULL DEFAULT 'en_attente',
        resultat TEXT,
        cree_le TEXT NOT NULL,
        decide_le TEXT
    );

    CREATE TABLE IF NOT EXISTS reservations_visites (
        numero_conseiller INTEGER NOT NULL,
        debut TEXT NOT NULL,
        thread_id TEXT,
        event_id TEXT,
        cree_le TEXT NOT NULL,
        PRIMARY KEY (numero_conseiller, debut)
    );

    CREATE TABLE IF NOT EXISTS traces (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id TEXT,
        id_message TEXT,
        etape TEXT NOT NULL,
        statut TEXT NOT NULL,
        details TEXT,
        duree_ms INTEGER,
        horodatage TEXT NOT NULL
    );
"""

CHAMPS_JSON_CONVERSATION = (
    "criteres", "biens", "creneaux", "derniere_demande", "visite"
)

ETATS_CONVERSATION = {
    "reponse_a_valider": "Réponse à valider",
    "proposition_envoyee": "Créneaux proposés",
    "confirmation_a_valider": "Visite à valider",
    "visite_confirmee": "Visite confirmée",
    "precision_demandee": "Précision demandée",
    "repondu": "Répondu",
    "transfert_a_valider": "Transfert à valider",
    "transmise_conseiller": "Transmise à un conseiller",
    "refusee": "Refusée par un conseiller",
}


def _maintenant():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connexion_pipeline():
    """Ouvrir une connexion en s'assurant que les tables existent."""

    connexion = obtenir_connexion()
    connexion.row_factory = sqlite3.Row
    connexion.executescript(SCHEMA_PIPELINE)
    return connexion


def _decoder(ligne, champs_json):
    if ligne is None:
        return None

    resultat = dict(ligne)

    for champ in champs_json:
        if resultat.get(champ):
            resultat[champ] = json.loads(resultat[champ])

    return resultat


# --- Conversations ---------------------------------------------------------

def obtenir_conversation(thread_id):
    """Retourner l'état enregistré d'un fil Gmail, ou None."""

    if not thread_id:
        return None

    connexion = _connexion_pipeline()

    try:
        ligne = connexion.execute(
            "SELECT * FROM conversations WHERE thread_id = ?",
            (thread_id,)
        ).fetchone()

        return _decoder(ligne, CHAMPS_JSON_CONVERSATION)

    finally:
        connexion.close()


def enregistrer_conversation(thread_id, **champs):
    """Créer ou mettre à jour l'état d'un fil Gmail."""

    if not thread_id:
        return

    if "etat" in champs and champs["etat"] not in ETATS_CONVERSATION:
        raise ValueError(f"État de conversation inconnu : {champs['etat']}")

    colonnes_autorisees = {
        "etat", "expediteur", "nom_client", "sujet", "numero_conseiller",
        *CHAMPS_JSON_CONVERSATION
    }

    inconnues = set(champs) - colonnes_autorisees

    if inconnues:
        raise ValueError(f"Champs inconnus : {sorted(inconnues)}")

    valeurs = {
        cle: (
            json.dumps(valeur, ensure_ascii=False)
            if cle in CHAMPS_JSON_CONVERSATION and valeur is not None
            else valeur
        )
        for cle, valeur in champs.items()
    }

    maintenant = _maintenant()
    connexion = _connexion_pipeline()

    try:
        existe = connexion.execute(
            "SELECT 1 FROM conversations WHERE thread_id = ?",
            (thread_id,)
        ).fetchone()

        if existe:
            if valeurs:
                affectations = ", ".join(f"{cle} = ?" for cle in valeurs)
                connexion.execute(
                    f"UPDATE conversations SET {affectations}, maj_le = ? "
                    "WHERE thread_id = ?",
                    (*valeurs.values(), maintenant, thread_id)
                )
        else:
            valeurs.setdefault("etat", "repondu")
            colonnes = ", ".join(valeurs)
            marques = ", ".join("?" for _ in valeurs)
            connexion.execute(
                f"INSERT INTO conversations (thread_id, {colonnes}, "
                f"cree_le, maj_le) VALUES (?, {marques}, ?, ?)",
                (thread_id, *valeurs.values(), maintenant, maintenant)
            )

        connexion.commit()

    finally:
        connexion.close()


def lister_conversations():
    """Toutes les conversations, de la plus récente à la plus ancienne."""

    connexion = _connexion_pipeline()

    try:
        lignes = connexion.execute(
            "SELECT * FROM conversations ORDER BY maj_le DESC"
        ).fetchall()

        return [_decoder(ligne, CHAMPS_JSON_CONVERSATION) for ligne in lignes]

    finally:
        connexion.close()


# --- File de validation ----------------------------------------------------

def ajouter_validation(
    type_action,
    titre,
    thread_id=None,
    id_message=None,
    contenu=None,
    id_brouillon=None,
    donnees=None
):
    """Placer une action dans la file d'attente des conseillers."""

    if type_action not in {
        "reponse_client", "transfert_conseiller", "creation_visite"
    }:
        raise ValueError(f"Type d'action inconnu : {type_action}")

    connexion = _connexion_pipeline()

    try:
        curseur = connexion.execute(
            """
            INSERT INTO validations (
                thread_id, id_message, type_action, titre, contenu,
                id_brouillon, donnees, statut, cree_le
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'en_attente', ?)
            """,
            (
                thread_id, id_message, type_action, titre, contenu,
                id_brouillon,
                json.dumps(donnees or {}, ensure_ascii=False),
                _maintenant()
            )
        )

        connexion.commit()
        return curseur.lastrowid

    finally:
        connexion.close()


def obtenir_validation(id_validation):
    connexion = _connexion_pipeline()

    try:
        ligne = connexion.execute(
            "SELECT * FROM validations WHERE id = ?",
            (id_validation,)
        ).fetchone()

        return _decoder(ligne, ("donnees",))

    finally:
        connexion.close()


def lister_validations(statut=None):
    """Lister les validations, éventuellement filtrées par statut."""

    connexion = _connexion_pipeline()

    try:
        if statut:
            lignes = connexion.execute(
                "SELECT * FROM validations WHERE statut = ? "
                "ORDER BY id DESC",
                (statut,)
            ).fetchall()
        else:
            lignes = connexion.execute(
                "SELECT * FROM validations ORDER BY id DESC"
            ).fetchall()

        return [_decoder(ligne, ("donnees",)) for ligne in lignes]

    finally:
        connexion.close()


def cloturer_validation(id_validation, statut, resultat=None, contenu=None):
    """
    Enregistrer la décision d'un conseiller.

    La mise à jour n'a lieu que si l'action est encore en attente :
    une même validation ne peut donc pas être exécutée deux fois.
    """

    if statut not in {"approuvee", "refusee", "erreur"}:
        raise ValueError(f"Statut de validation inconnu : {statut}")

    connexion = _connexion_pipeline()

    try:
        curseur = connexion.execute(
            """
            UPDATE validations
            SET statut = ?, resultat = ?,
                contenu = COALESCE(?, contenu), decide_le = ?
            WHERE id = ? AND statut IN ('en_attente', 'en_cours')
            """,
            (statut, resultat, contenu, _maintenant(), id_validation)
        )

        connexion.commit()
        return curseur.rowcount > 0

    finally:
        connexion.close()


def verrouiller_validation(id_validation):
    """
    Passer une validation de « en_attente » à « en_cours ».

    Retourne False si un autre conseiller l'a déjà prise en charge.
    """

    connexion = _connexion_pipeline()

    try:
        curseur = connexion.execute(
            "UPDATE validations SET statut = 'en_cours' "
            "WHERE id = ? AND statut = 'en_attente'",
            (id_validation,)
        )

        connexion.commit()
        return curseur.rowcount > 0

    finally:
        connexion.close()


def remettre_en_attente(id_validation, message=None):
    """Rendre une validation à nouveau disponible après une panne technique."""

    connexion = _connexion_pipeline()

    try:
        connexion.execute(
            "UPDATE validations SET statut = 'en_attente', resultat = ? "
            "WHERE id = ? AND statut = 'en_cours'",
            (message, id_validation)
        )
        connexion.commit()

    finally:
        connexion.close()


def annuler_validations_en_attente(thread_id, type_action=None):
    """Retirer de la file les actions devenues obsolètes pour un fil."""

    connexion = _connexion_pipeline()

    try:
        requete = (
            "UPDATE validations SET statut = 'refusee', "
            "resultat = 'Remplacée par une demande plus récente.', "
            "decide_le = ? WHERE thread_id = ? AND statut = 'en_attente'"
        )
        parametres = [_maintenant(), thread_id]

        if type_action:
            requete += " AND type_action = ?"
            parametres.append(type_action)

        curseur = connexion.execute(requete, parametres)
        connexion.commit()
        return curseur.rowcount

    finally:
        connexion.close()


# --- Verrou anti-doublon des visites ---------------------------------------

def reserver_creneau(numero_conseiller, debut, thread_id=None):
    """
    Réserver localement un créneau avant de l'écrire dans l'agenda.

    La clé primaire (conseiller, début) garantit qu'un même créneau
    ne peut être réservé qu'une seule fois, même si deux validations
    sont approuvées en même temps.
    """

    connexion = _connexion_pipeline()

    try:
        connexion.execute(
            "INSERT INTO reservations_visites "
            "(numero_conseiller, debut, thread_id, cree_le) "
            "VALUES (?, ?, ?, ?)",
            (numero_conseiller, debut, thread_id, _maintenant())
        )
        connexion.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connexion.close()


def obtenir_reservation(numero_conseiller, debut):
    connexion = _connexion_pipeline()

    try:
        ligne = connexion.execute(
            "SELECT * FROM reservations_visites "
            "WHERE numero_conseiller = ? AND debut = ?",
            (numero_conseiller, debut)
        ).fetchone()

        return dict(ligne) if ligne else None

    finally:
        connexion.close()


def confirmer_reservation_creneau(numero_conseiller, debut, event_id):
    connexion = _connexion_pipeline()

    try:
        connexion.execute(
            "UPDATE reservations_visites SET event_id = ? "
            "WHERE numero_conseiller = ? AND debut = ?",
            (event_id, numero_conseiller, debut)
        )
        connexion.commit()

    finally:
        connexion.close()


def liberer_creneau(numero_conseiller, debut):
    connexion = _connexion_pipeline()

    try:
        connexion.execute(
            "DELETE FROM reservations_visites "
            "WHERE numero_conseiller = ? AND debut = ?",
            (numero_conseiller, debut)
        )
        connexion.commit()

    finally:
        connexion.close()


# --- Traces ----------------------------------------------------------------

def enregistrer_trace(
    etape,
    statut="ok",
    details=None,
    thread_id=None,
    id_message=None,
    duree_ms=None
):
    """Consigner une étape du pipeline dans le journal."""

    connexion = _connexion_pipeline()

    try:
        connexion.execute(
            """
            INSERT INTO traces (
                thread_id, id_message, etape, statut,
                details, duree_ms, horodatage
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                thread_id, id_message, etape, statut,
                json.dumps(details, ensure_ascii=False, default=str)
                if details is not None else None,
                duree_ms, _maintenant()
            )
        )
        connexion.commit()

    finally:
        connexion.close()


def lister_traces(thread_id=None, limite=500):
    connexion = _connexion_pipeline()

    try:
        if thread_id:
            lignes = connexion.execute(
                "SELECT * FROM traces WHERE thread_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (thread_id, limite)
            ).fetchall()
        else:
            lignes = connexion.execute(
                "SELECT * FROM traces ORDER BY id DESC LIMIT ?",
                (limite,)
            ).fetchall()

        return [_decoder(ligne, ("details",)) for ligne in lignes]

    finally:
        connexion.close()


def statistiques_pipeline():
    """Chiffres clés affichés par le tableau de bord."""

    connexion = _connexion_pipeline()

    try:
        def compter(requete, parametres=()):
            return connexion.execute(requete, parametres).fetchone()[0]

        par_etat = {
            ligne["etat"]: ligne["total"]
            for ligne in connexion.execute(
                "SELECT etat, COUNT(*) AS total FROM conversations "
                "GROUP BY etat"
            ).fetchall()
        }

        try:
            emails_traites = compter(
                "SELECT COUNT(*) FROM emails_suivis WHERE statut = 'traite'"
            )
            emails_erreur = compter(
                "SELECT COUNT(*) FROM emails_suivis WHERE statut = 'erreur'"
            )
        except sqlite3.OperationalError:
            emails_traites = emails_erreur = 0

        try:
            biens_disponibles = compter(
                "SELECT COUNT(*) FROM biens WHERE disponible = 1"
            )
            biens_total = compter("SELECT COUNT(*) FROM biens")
        except sqlite3.OperationalError:
            biens_disponibles = biens_total = 0

        return {
            "validations_en_attente": compter(
                "SELECT COUNT(*) FROM validations WHERE statut = 'en_attente'"
            ),
            "validations_approuvees": compter(
                "SELECT COUNT(*) FROM validations WHERE statut = 'approuvee'"
            ),
            "visites_confirmees": par_etat.get("visite_confirmee", 0),
            "conversations": sum(par_etat.values()),
            "conversations_par_etat": par_etat,
            "emails_traites": emails_traites,
            "emails_erreur": emails_erreur,
            "biens_disponibles": biens_disponibles,
            "biens_total": biens_total,
        }

    finally:
        connexion.close()
