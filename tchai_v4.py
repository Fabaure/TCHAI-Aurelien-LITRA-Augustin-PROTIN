from flask import Flask, request, jsonify
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.exceptions import InvalidSignature
import json
import os
import hashlib

app = Flask(__name__)

# Chemins absolus vers les fichiers de données à la racine du projet TP
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")
FICHIER_CLES = os.path.join(BASE_DIR, "cles_publiques.json")


def charger_transactions():
    """Charge les transactions depuis le fichier s'il existe."""
    if os.path.exists(FICHIER_DONNEES):
        with open(FICHIER_DONNEES, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def sauvegarder_transactions(liste_tx):
    """Sauvegarde la liste actuelle des transactions dans le fichier."""
    with open(FICHIER_DONNEES, "w", encoding="utf-8") as f:
        json.dump(liste_tx, f, indent=4)


def charger_cles_publiques():
    """Charge l'annuaire {nom: cle_publique_hex} depuis le fichier s'il existe."""
    if os.path.exists(FICHIER_CLES):
        with open(FICHIER_CLES, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def sauvegarder_cles_publiques(cles):
    """Sauvegarde l'annuaire des clés publiques dans le fichier."""
    with open(FICHIER_CLES, "w", encoding="utf-8") as f:
        json.dump(cles, f, indent=4)


def construire_message_signature(P1, P2, t, a):
    """Construit le message canonique signé par l'expéditeur P1."""
    return f"{P1}|{P2}|{t}|{a}".encode("utf-8")


def charger_cle_publique_ecdsa(cle_publique_hex):
    """Reconstruit un objet clé publique ECDSA (SECP256K1) depuis sa représentation hexadécimale."""
    return ec.EllipticCurvePublicKey.from_encoded_point(
        ec.SECP256K1(),
        bytes.fromhex(cle_publique_hex)
    )


def verifier_signature(cle_publique_hex, P1, P2, t, a, signature_hex):
    """Vérifie qu'une signature ECDSA (SECP256K1 + SHA-256) est valide pour (P1, P2, t, a)."""
    if not cle_publique_hex or not signature_hex:
        return False
    try:
        cle_publique = charger_cle_publique_ecdsa(cle_publique_hex)
        message = construire_message_signature(P1, P2, t, a)
        cle_publique.verify(
            bytes.fromhex(signature_hex),
            message,
            ec.ECDSA(hashes.SHA256())
        )
        return True
    except (InvalidSignature, ValueError):
        return False


def hash_transaction(P1, P2, t, a, signature, prev_hash="0"):
    """Génère un hash SHA-256 chaîné scellant la transaction, sa signature et le hash précédent."""
    chaine = f"{P1}|{P2}|{t}|{a}|{signature}|{prev_hash}"
    return hashlib.sha256(chaine.encode("utf-8")).hexdigest()


# ============================================================
# TCHAÎ v4 — Tchaî cryptographique (Exercice 13)
# Structure d'une transaction : (P1, P2, t, a, signature, h)
# - Authenticité : signature ECDSA (courbe SECP256K1 + SHA-256) par P1
# - Intégrité    : chaînage SHA-256 h_{i+1} = SHA-256(P1, P2, t, a, sig, h_i)
# ============================================================


# Enregistrement de la clé publique d'un utilisateur (la clé privée reste côté client)
@app.route('/utilisateurs', methods=['POST'])
def register_user():
    data = request.get_json() or {}
    nom = data.get("nom")
    cle_publique = data.get("cle_publique")

    if not nom or not cle_publique:
        return jsonify({"erreur": "Champs 'nom' et 'cle_publique' requis."}), 400

    # Validation du format de la clé publique SECP256K1
    try:
        charger_cle_publique_ecdsa(cle_publique)
    except ValueError:
        return jsonify({"erreur": "Format de cle publique ECDSA SECP256K1 invalide."}), 400

    cles = charger_cles_publiques()
    if nom in cles:
        return jsonify({"erreur": f"L'utilisateur '{nom}' possede deja une cle publique enregistree."}), 409

    cles[nom] = cle_publique
    sauvegarder_cles_publiques(cles)
    return jsonify({"message": f"Cle publique enregistree pour {nom}.", "nom": nom}), 201


# Lister les utilisateurs et leurs clés publiques
@app.route('/utilisateurs', methods=['GET'])
def get_users():
    return jsonify(charger_cles_publiques()), 200


# (A1) Enregistrer une transaction signée par P1
@app.route('/transactions', methods=['POST'])
def add_transaction():
    data = request.get_json() or {}

    p1 = data.get("P1")
    p2 = data.get("P2")
    timestamp = data.get("t")
    montant = data.get("a")
    signature = data.get("signature")

    if p1 is None or p2 is None or timestamp is None or montant is None or not signature:
        return jsonify({
            "erreur": "Champs requis : 'P1', 'P2', 't', 'a' et 'signature'."
        }), 400

    cles = charger_cles_publiques()
    cle_publique_p1 = cles.get(p1)
    if not cle_publique_p1:
        return jsonify({
            "erreur": f"Expediteur '{p1}' inconnu : enregistrez d'abord sa cle publique via POST /utilisateurs."
        }), 403

    # Vérification de l'authenticité de l'expéditeur P1
    if not verifier_signature(cle_publique_p1, p1, p2, timestamp, montant, signature):
        return jsonify({
            "erreur": f"Signature cryptographique invalide pour l'expediteur '{p1}'."
        }), 403

    transactions = charger_transactions()

    # Protection contre le rejeu exact d'une même transaction signée
    if any(tx.get("signature") == signature for tx in transactions):
        return jsonify({"erreur": "Transaction deja enregistree (rejeu detecte)."}), 409

    prev_hash = transactions[-1]["h"] if len(transactions) > 0 else "0"
    h = hash_transaction(p1, p2, timestamp, montant, signature, prev_hash)

    transaction = {
        "P1": p1,
        "P2": p2,
        "t": timestamp,
        "a": montant,
        "signature": signature,
        "h": h
    }

    transactions.append(transaction)
    sauvegarder_transactions(transactions)

    return jsonify({"message": "Transaction signee enregistree", "transaction": transaction}), 201


# (A2) Afficher toutes les transactions dans l'ordre chronologique
@app.route('/transactions', methods=['GET'])
def get_all_transactions():
    transactions = charger_transactions()
    transactions_triees = sorted(transactions, key=lambda tx: tx["t"])
    return jsonify(transactions_triees), 200


# (A3) Afficher les transactions liées à une personne dans l'ordre chronologique
@app.route('/transactions/<personne>', methods=['GET'])
def get_person_transactions(personne):
    transactions = charger_transactions()
    person_txs = [tx for tx in transactions if tx["P1"] == personne or tx["P2"] == personne]
    person_txs = sorted(person_txs, key=lambda tx: tx["t"])
    return jsonify(person_txs), 200


# (A4) Afficher le solde du compte d'une personne
@app.route('/solde/<personne>', methods=['GET'])
def get_balance(personne):
    transactions = charger_transactions()
    solde = 0
    for tx in transactions:
        if tx["P2"] == personne:
            solde += tx["a"]
        elif tx["P1"] == personne:
            solde -= tx["a"]

    return jsonify({"personne": personne, "solde": solde}), 200


# (A5) Vérifier l'intégrité (chaîne de hashs) ET l'authenticité (signatures ECDSA)
@app.route('/integrite', methods=['GET'])
def verifier_integrite():
    transactions = charger_transactions()
    cles = charger_cles_publiques()

    for i, tx in enumerate(transactions):
        prev_hash = transactions[i - 1]["h"] if i > 0 else "0"

        # 1. Vérification du chaînage de hash (protection contre modification / suppression)
        hash_calcule = hash_transaction(
            tx["P1"], tx["P2"], tx["t"], tx["a"], tx.get("signature", ""), prev_hash
        )
        if hash_calcule != tx.get("h"):
            return jsonify({
                "statut": "ALERTE : Donnees corrompues !",
                "message": f"La transaction a l'index {i} a ete modifiee ou la chaine de hashs est rompue.",
                "transaction_fautive": tx
            }), 400

        # 2. Vérification de la signature asymétrique de P1 (protection contre ajout frauduleux / usurpation)
        cle_publique_p1 = cles.get(tx["P1"])
        if not verifier_signature(cle_publique_p1, tx["P1"], tx["P2"], tx["t"], tx["a"], tx.get("signature")):
            return jsonify({
                "statut": "ALERTE : Signature invalide !",
                "message": f"Authenticite non verifiee pour l'expediteur '{tx['P1']}' a l'index {i}.",
                "transaction_fautive": tx
            }), 400

    return jsonify({
        "statut": "OK",
        "message": "Integrite et authenticite verifiees : hashs chaines et signatures ECDSA valides."
    }), 200


if __name__ == '__main__':
    app.run(debug=True, port=5000)
