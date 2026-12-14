# Tchaî - Système de Transactions Électroniques

**Projet réalisé dans le cadre du module "Chaîne des transactions" à Polytech Dijon.**

## Auteurs
*   **[Aurélien LITRA]** **aurelien_litra@etu.ube.fr**
*   **[Augustin PROTIN]** **augustin_prtin@etu.ube.fr**

---

## 📖 Description du Projet
L'objectif de ce projet est de concevoir un système de transactions électroniques garantissant l'intégrité des données, accessible via le protocole HTTP. Le système évolue de manière itérative, d'un simple registre de transactions (v1) vers un système sécurisé par chaînage cryptographique (façon blockchain) et signatures asymétriques (v4).

## 🛠️ Choix Techniques et Architecture

Conformément aux consignes du TP, voici la documentation de nos choix techniques :

*   **Langage de programmation :** Python 3
*   **Framework Web :** Flask 
*   **Stockage des données :** Fichier JSON (`transactions.json`, et `cles_publiques.json` en v4)
*   **Fonction de hachage :** SHA-256
*   **Cryptographie asymétrique (v4) :** Signatures numériques **ECDSA** sur la courbe elliptique **SECP256K1** (la même courbe que Bitcoin, en lien avec l'Exercice 12) avec SHA-256 via la bibliothèque Python `cryptography`. Les clés privées restent côté client ; le serveur ne stocke que les clés publiques.

## 📁 Structure des versions

Chaque version du système **Tchaî** dispose de son propre fichier exécutable :

*   `tchai_v1.py` — **Tchaî v1 (Exercices 3 & 4)** : transactions `(P1, P2, t, a)` sans hash, routes (A1) à (A4).
*   `tchai_v2.py` — **Tchaî v2 (Exercices 5 à 8)** : ajout d'un hash SHA-256 indépendant `(P1, P2, t, a, h)` et de la route de vérification d'intégrité (A5) `GET /integrite`.
*   `tchai_v3.py` — **Tchaî v3 (Exercices 9 à 11)** : chaînage des hashs (`h_{i+1} = SHA-256(P1, P2, t, a, h_i)`) pour empêcher la modification et la suppression de transactions.
*   `tchai_v4.py` — **Tchaî v4 cryptographique (Exercice 13)** : ajout des signatures asymétriques ECDSA SECP256K1 `(P1, P2, t, a, signature, h)` et de l'annuaire de clés publiques `/utilisateurs` pour garantir l'authenticité de l'expéditeur.

## 🚀 Installation et Lancement

1. Cloner le dépôt :
   ```bash
   git clone [URL_DE_VOTRE_DEPOT]
   cd TCHAI-Aurelien-LITRA-Augustin-PROTIN
   ```
2. Installer les dépendances :
   ```bash
   pip install -r requirement.txt
   ```
3. Lancer la version souhaitée (par défaut sur `http://127.0.0.1:5000`) :
   ```bash
   python tchai_v1.py   # pour Tchaî v1
   python tchai_v2.py   # pour Tchaî v2
   python tchai_v3.py   # pour Tchaî v3
   python tchai_v4.py   # pour Tchaî v4 (cryptographique)
   ```

---

## AJOUT POST

*  **POST une transaction** `curl.exe --% -X POST http://127.0.0.1:5000/transactions -H "Content-Type: application/json" -d "{\"P1\":\"NOM1\",\"P2\":\"NOM2\",\"a\":CREDIT}"`

---

## 📡 API HTTP (Fonctionnalités)

Le système expose les routes HTTP suivantes :

*   **(A1) Enregistrer une transaction :** `POST /transactions`
*   **(A2) Afficher toutes les transactions :** `GET /transactions` (Triées par ordre chronologique)
*   **(A3) Afficher les transactions d'une personne :** `GET /transactions/<personne>`
*   **(A4) Afficher le solde d'un compte :** `GET /solde/<personne>`
*   **(A5) Vérifier l'intégrité des données :** `GET /integrite` (Vérifie les hashs de la chaîne, et en v4 également les signatures ECDSA de chaque expéditeur)
*   **Gestion des clés publiques (v4) :** `POST /utilisateurs` (enregistrer la clé publique d'un utilisateur) et `GET /utilisateurs` (consulter les clés publiques)

---

## ⚔️ Tests et Attaques (Évolution de la sécurité)

Cette section détaille les vulnérabilités identifiées et corrigées au cours des différentes versions du système, ainsi que les scripts disponibles dans le dossier `/tests`.

### Tchaî v1 : Attaque par modification (Exercice 4)
*   **Description de l'attaque :** En modifiant la valeur d'un montant directement dans `transactions.json`, on peut artificiellement changer le solde d'un compte.
*   **Script de test :** `tests/attaque_exo4_modification.py` (après `tests/test_fonctionnel.py`)
*   **Conséquences :** Lors d'un appel HTTP `GET /solde/<personne>`, le serveur renvoie le solde falsifié.
*   **Résultat :** Sur `tchai_v1.py`, l'attaque réussit car le système n'a aucun moyen de vérifier l'intégrité des données.
*   **Correction apportée (v2) :** Ajout d'un hash SHA-256 par transaction et de la route `GET /integrite` (Exercice 7 : l'attaque est détectée et renvoie une erreur `400`).

### Tchaî v2 : Attaque par suppression (Exercice 8)
*   **Description de l'attaque :** Suppression directe d'une transaction dans le fichier `transactions.json`.
*   **Script de test :** `tests/attaque_exo8_suppression.py`
*   **Résultat :** Sur `tchai_v2.py`, bien que les transactions restantes aient des hashs valides, le système ne détecte pas le "trou" laissé par la suppression (`/integrite` renvoie `200 OK`). Cela peut mener à une attaque de *double dépense*.
*   **Correction apportée (v3) :** Implémentation d'un chaînage où le hash de la transaction $i+1$ dépend du hash de la transaction $i$ (Exercice 10 : la suppression casse la chaîne et renvoie une erreur `400`).

### Tchaî v3 : Attaque par falsification / Usurpation d'identité (Exercice 11)
*   **Description de l'attaque :** Ajout direct d'une transaction non autorisée (ex: de Thomas vers Augustin) en fin de chaîne, en calculant un hash chaîné valide.
*   **Script de test :** `tests/attaque_exo11_ajout.py`
*   **Résultat :** Sur `tchai_v3.py`, la chaîne reste cryptographiquement valide du point de vue des hashs (`/integrite` renvoie `200 OK`), mais la transaction est frauduleuse car l'expéditeur n'y a jamais consenti.
*   **Correction apportée (v4) :** Ajout de la cryptographie asymétrique (signatures numériques ECDSA SECP256K1) pour garantir l'authenticité de l'expéditeur.

### Tchaî v4 : Défense contre l'usurpation d'identité (Exercice 13)
*   **Principe :** Chaque utilisateur génère sa paire de clés (clé privée / clé publique) côté client et enregistre uniquement sa clé publique via `POST /utilisateurs`. Chaque transaction `(P1, P2, t, a)` est signée par la clé privée de `P1`. Le serveur vérifie la signature à la réception (`POST /transactions`) ainsi que lors du contrôle global (`GET /integrite`).
*   **Scripts de test :** `tests/test_fonctionnel_v4.py` puis `tests/attaque_exo11_sur_v4.py` (les attaques `attaque_exo4_modification.py` et `attaque_exo8_suppression.py` restent également bloquées en v4).
*   **Résultat :** Toute transaction forgée via l'API est rejetée (`403 Forbidden`), et toute injection directe dans `transactions.json` — même avec un hash chaîné valide — est immédiatement détectée par `GET /integrite` (`400 ALERTE : Signature invalide !`).
