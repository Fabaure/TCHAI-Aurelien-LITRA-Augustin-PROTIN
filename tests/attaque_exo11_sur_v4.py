import json
import os
import time
import hashlib
import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

URL = "http://127.0.0.1:5000"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")

print("=== ATTAQUE 3 SUR v4 (EXO 11 vs EXO 13) : USURPATION D'IDENTITÉ ===")

# L'attaquant ne possède PAS la clé privée de Thomas : il génère sa propre clé pirate
cle_pirate = ec.generate_private_key(ec.SECP256K1())

p1 = "Thomas"
p2 = "Augustin"
t = time.time()
a = 50000

message = f"{p1}|{p2}|{t}|{a}".encode("utf-8")
fausse_signature = cle_pirate.sign(message, ec.ECDSA(hashes.SHA256())).hex()

# Volet 1 : Tentative d'envoi via l'API HTTP
r_api = requests.post(f"{URL}/transactions", json={
    "P1": p1, "P2": p2, "t": t, "a": a, "signature": fausse_signature
})
print(f"[Volet 1 - API] Réponse POST /transactions ({r_api.status_code}) :", r_api.json())

# Volet 2 : Injection directe dans transactions.json avec un hash chaîné valide (comme en v3)
with open(FICHIER_DONNEES, "r", encoding="utf-8") as f:
    transactions = json.load(f)

prev_hash = transactions[-1]["h"] if len(transactions) > 0 else "0"
chaine = f"{p1}|{p2}|{t}|{a}|{fausse_signature}|{prev_hash}"
faux_hash = hashlib.sha256(chaine.encode("utf-8")).hexdigest()

transactions.append({
    "P1": p1,
    "P2": p2,
    "t": t,
    "a": a,
    "signature": fausse_signature,
    "h": faux_hash
})

with open(FICHIER_DONNEES, "w", encoding="utf-8") as f:
    json.dump(transactions, f, indent=4)

print("[Volet 2 - Fichier] Fausse transaction injectée directement dans transactions.json avec hash chaîné valide.")

r_int = requests.get(f"{URL}/integrite")
print(f"[Volet 2 - Vérification] Réponse /integrite ({r_int.status_code}) :", r_int.json())
