import requests
import os

URL = "http://127.0.0.1:5000"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")

# Remise à zéro du fichier pour un test propre
if os.path.exists(FICHIER_DONNEES):
    os.remove(FICHIER_DONNEES)

print("=== TEST FONCTIONNEL DE L'API TCHAÎ ===")

# 1. Enregistrement de 3 transactions (A1)
txs = [
    {"P1": "Augustin", "P2": "Aurelien", "a": 500},
    {"P1": "Thomas", "P2": "Lou", "a": 25000},
    {"P1": "Theo", "P2": "Thomas", "a": 25000}
]
for tx in txs:
    r = requests.post(f"{URL}/transactions", json=tx)
    assert r.status_code == 201, f"Erreur POST: {r.text}"
print("[OK] (A1) 3 transactions enregistrées.")

# 2. Affichage de toutes les transactions (A2)
all_tx = requests.get(f"{URL}/transactions").json()
assert len(all_tx) == 3
print(f"[OK] (A2) {len(all_tx)} transactions récupérées dans l'ordre chronologique.")

# 3. Transactions d'une personne (A3)
thomas_tx = requests.get(f"{URL}/transactions/Thomas").json()
assert len(thomas_tx) == 2
print(f"[OK] (A3) {len(thomas_tx)} transactions trouvées pour Thomas.")

# 4. Solde d'une personne (A4)
solde_thomas = requests.get(f"{URL}/solde/Thomas").json()
assert solde_thomas["solde"] == 0
print(f"[OK] (A4) Solde de Thomas vérifié : {solde_thomas['solde']}.")

# 5. Vérification de l'intégrité (A5 — disponible à partir de v2)
integrite = requests.get(f"{URL}/integrite")
if integrite.status_code == 404:
    print("[INFO] (A5) Route /integrite absente (normal pour Tchaî v1).")
else:
    assert integrite.status_code == 200, f"Erreur /integrite: {integrite.text}"
    print(f"[OK] (A5) Intégrité : {integrite.json()['statut']}")