import os
import time
import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

URL = "http://127.0.0.1:5000"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_DONNEES = os.path.join(BASE_DIR, "transactions.json")
FICHIER_CLES = os.path.join(BASE_DIR, "cles_publiques.json")


def generer_paire_cles():
    """Génère une paire de clés ECDSA (courbe SECP256K1) côté client."""
    cle_privee = ec.generate_private_key(ec.SECP256K1())
    cle_publique_hex = cle_privee.public_key().public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.CompressedPoint
    ).hex()
    return cle_privee, cle_publique_hex


def signer_transaction(cle_privee, P1, P2, t, a):
    """Signe la transaction (P1, P2, t, a) avec la clé privée de l'expéditeur P1."""
    message = f"{P1}|{P2}|{t}|{a}".encode("utf-8")
    return cle_privee.sign(message, ec.ECDSA(hashes.SHA256())).hex()


# Remise à zéro des fichiers pour un test propre
for fichier in (FICHIER_DONNEES, FICHIER_CLES):
    if os.path.exists(fichier):
        os.remove(fichier)

print("=== TEST FONCTIONNEL DE L'API TCHAÎ v4 (SIGNATURES ECDSA) ===")

# 0. Génération des clés côté client et enregistrement des clés publiques
utilisateurs = ["Augustin", "Aurelien", "Thomas", "Lou", "Theo"]
cles_privees = {}
for nom in utilisateurs:
    priv, pub_hex = generer_paire_cles()
    cles_privees[nom] = priv
    r = requests.post(f"{URL}/utilisateurs", json={"nom": nom, "cle_publique": pub_hex})
    assert r.status_code == 201, f"Erreur enregistrement {nom}: {r.text}"
print(f"[OK] {len(utilisateurs)} utilisateurs enregistrés avec leurs clés publiques SECP256K1.")

# 1. Enregistrement de 3 transactions signées (A1)
txs = [
    ("Augustin", "Aurelien", 500),
    ("Thomas", "Lou", 25000),
    ("Theo", "Thomas", 25000)
]
for p1, p2, montant in txs:
    t = time.time()
    sig = signer_transaction(cles_privees[p1], p1, p2, t, montant)
    r = requests.post(f"{URL}/transactions", json={
        "P1": p1, "P2": p2, "t": t, "a": montant, "signature": sig
    })
    assert r.status_code == 201, f"Erreur POST: {r.text}"
print("[OK] (A1) 3 transactions signées enregistrées.")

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

# 5. Vérification de l'intégrité et des signatures (A5)
integrite = requests.get(f"{URL}/integrite")
assert integrite.status_code == 200, f"Erreur /integrite: {integrite.text}"
print(f"[OK] (A5) Intégrité & authenticité : {integrite.json()['statut']}")

# 6. Vérification du rejet d'une usurpation via l'API (Augustin signe au nom de Thomas)
t_faux = time.time()
sig_usurpee = signer_transaction(cles_privees["Augustin"], "Thomas", "Augustin", t_faux, 50000)
r_faux = requests.post(f"{URL}/transactions", json={
    "P1": "Thomas", "P2": "Augustin", "t": t_faux, "a": 50000, "signature": sig_usurpee
})
assert r_faux.status_code == 403, f"Une usurpation aurait dû être rejetée (403), reçu {r_faux.status_code}"
print(f"[OK] Tentative d'usurpation via POST /transactions bloquée ({r_faux.status_code}) : {r_faux.json()['erreur']}")
