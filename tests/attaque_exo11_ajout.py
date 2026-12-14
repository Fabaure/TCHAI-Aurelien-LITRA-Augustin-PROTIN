import json
import os
import time
import hashlib
import requests

URL = "http://127.0.0.1:5000"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")

print("=== ATTAQUE 3 (EXO 11) : AJOUT D'UNE TRANSACTION FRAUDULEUSE ===")

with open(FICHIER_DONNEES, "r", encoding="utf-8") as f:
    transactions = json.load(f)

prev_hash = transactions[-1]["h"] if len(transactions) > 0 else "0"

p1 = "Thomas"
p2 = "Augustin"
t = time.time()
a = 50000

chaine = f"{p1}{p2}{t}{a}{prev_hash}"
faux_hash = hashlib.sha256(chaine.encode("UTF-8")).hexdigest()

transactions.append({
    "P1": p1,
    "P2": p2,
    "t": t,
    "a": a,
    "h": faux_hash
})

with open(FICHIER_DONNEES, "w", encoding="utf-8") as f:
    json.dump(transactions, f, indent=4)

print("Fausse transaction ajoutée en fin de chaîne.")

r = requests.get(f"{URL}/integrite")
print(f"Réponse /integrite ({r.status_code}) :", r.json())
print("Nouveau solde de Augustin :", requests.get(f"{URL}/solde/Augustin").json())