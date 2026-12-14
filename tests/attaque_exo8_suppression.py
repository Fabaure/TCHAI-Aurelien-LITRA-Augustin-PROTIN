import json
import os
import requests

URL = "http://127.0.0.1:5000"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")

print("=== ATTAQUE 2 (EXO 8 & 10) : SUPPRESSION D'UNE TRANSACTION ===")

with open(FICHIER_DONNEES, "r", encoding="utf-8") as f:
    transactions = json.load(f)

if len(transactions) < 2:
    print("Erreur : il faut au moins 2 transactions. Lancez d'abord test_fonctionnel.py.")
    exit(1)

tx_supprimee = transactions.pop(0)  # Suppression de la première transaction

with open(FICHIER_DONNEES, "w", encoding="utf-8") as f:
    json.dump(transactions, f, indent=4)

print("Transaction supprimée :", tx_supprimee)

r = requests.get(f"{URL}/integrite")
print(f"Réponse /integrite ({r.status_code}) :", r.json())