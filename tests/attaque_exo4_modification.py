import json
import os
import requests

URL = "http://127.0.0.1:5000"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")

print("=== ATTAQUE 1 (EXO 4 & 7) : MODIFICATION D'UN MONTANT ===")

with open(FICHIER_DONNEES, "r", encoding="utf-8") as f:
    transactions = json.load(f)

ancien_montant = transactions[0]["a"]
transactions[0]["a"] = 999999  # Falsification du montant

with open(FICHIER_DONNEES, "w", encoding="utf-8") as f:
    json.dump(transactions, f, indent=4)

print(f"Montant de la transaction 0 modifié ({ancien_montant} -> 999999).")

solde_p2 = requests.get(f"{URL}/solde/{transactions[0]['P2']}").json()
print(f"Solde falsifié de {solde_p2['personne']} :", solde_p2["solde"])

r = requests.get(f"{URL}/integrite")
if r.status_code == 404:
    print("Réponse /integrite (404) : Aucune vérification d'intégrité (Tchaî v1) -> ATTAQUE RÉUSSIE !")
else:
    print(f"Réponse /integrite ({r.status_code}) :", r.json())