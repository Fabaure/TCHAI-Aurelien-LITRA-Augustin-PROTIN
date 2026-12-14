from flask import Flask, request, jsonify
import time
import json
import os
import hashlib

app = Flask(__name__)

# Chemin absolu vers le fichier JSON à la racine du projet TP
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")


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


def hash_transaction(P1, P2, t, a, prev_hash="0"):
    """Génère un hash SHA-256 chaîné dépendant de la transaction et du hash précédent."""
    chaine = f"{P1}{P2}{t}{a}{prev_hash}"
    return hashlib.sha256(chaine.encode("UTF-8")).hexdigest()


# ============================================================
# TCHAÎ v3 (Exercices 9, 10 & 11)
# Structure d'une transaction : (P1, P2, t, a, h)
# h_{i+1} = SHA-256(P1, P2, t, a, h_i) — chaînage des hashs
# ============================================================

# (A1) Enregistrer une transaction
@app.route('/transactions', methods=['POST'])
def add_transaction():
    transactions = charger_transactions()
    data = request.get_json()

    # On génère le timestamp AVANT le hash pour qu'ils soient identiques
    timestamp = time.time()
    p1 = data.get("P1")
    p2 = data.get("P2")
    montant = data.get("a")

    prev_hash = transactions[-1]["h"] if len(transactions) > 0 else "0"

    h = hash_transaction(p1, p2, timestamp, montant, prev_hash)

    transaction = {
        "P1": p1,
        "P2": p2,
        "t": timestamp,
        "a": montant,
        "h": h
    }

    transactions.append(transaction)
    sauvegarder_transactions(transactions)

    return jsonify({"message": "Transaction enregistree", "transaction": transaction}), 201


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


# (A5) Vérifier l'intégrité des données chaînées (Exercices 6 & 9)
@app.route('/integrite', methods=['GET'])
def verifier_integrite():
    transactions = charger_transactions()
    for i, tx in enumerate(transactions):
        # Recalcul du hash chaîné à partir des données stockées et du hash précédent
        prev_hash = transactions[i - 1]["h"] if i > 0 else "0"

        hash_calcule = hash_transaction(tx["P1"], tx["P2"], tx["t"], tx["a"], prev_hash)

        # Comparaison avec le hash d'origine
        if hash_calcule != tx.get("h"):
            return jsonify({
                "statut": "ALERTE : Donnees corrompues !",
                "message": f"La transaction a l'index {i} a ete modifiee ou rompue dans la chaine.",
                "transaction_fautive": tx
            }), 400

    return jsonify({"statut": "OK", "message": "Integrite verifiee, aucune falsification detectee."}), 200


if __name__ == '__main__':
    app.run(debug=True, port=5000)
