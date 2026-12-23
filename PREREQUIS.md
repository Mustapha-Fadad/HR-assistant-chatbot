# Installation locale de l’assistant RH

Cette procédure lance l’interface, l’API FastAPI et PostgreSQL avec pgvector. Les données décrivent une entreprise fictive au **1er décembre 2026**. Utilisez uniquement des exemples fictifs et une machine de développement isolée. Les ports publiés par Docker peuvent être accessibles depuis le réseau.

## 1. Préparer la machine

Installez Git et Docker avec une version récente de Compose v2 qui accepte les fichiers `env_file` facultatifs. Prévoyez une connexion Internet pour télécharger les images et les modèles au premier démarrage. Le conteneur intègre Python et les dépendances de l’application. L’ingestion réutilise les lectures des scans fournies dans le dépôt.

```bash
git --version
docker version
docker compose version
git clone https://github.com/Mustapha-Fadad/HR-assistant-chatbot.git
cd HR-assistant-chatbot/solution
```

Si vous avez déjà le dépôt, ouvrez directement son dossier `solution`. Le fichier [docker-compose.yml](solution/docker-compose.yml) de ce dossier lance toute l’application.

## 2. Configurer le service

Créez le fichier `solution/.env` une seule fois à partir de [son modèle](solution/.env.example). Conservez votre configuration si le fichier existe déjà.

| Terminal | Commande depuis `solution` |
| --- | --- |
| PowerShell | `Copy-Item .env.example .env` |
| Bash | `cp .env.example .env` |

Renseignez `GROQ_API_KEY` pour les réponses en direct. Avant de créer la base, générez des mots de passe distincts pour `POSTGRES_PASSWORD`, `MNT_API_PASSWORD` et `MNT_INGEST_PASSWORD`. Utilisez des valeurs aléatoires compatibles avec une URL, par exemple 32 caractères hexadécimaux. Gardez ces valeurs hors de Git.

Le mode de démonstration `AUTH_MODE=off` accepte l’identité choisie dans l’interface. Le mode `token` vérifie un jeton signé. Consultez le [guide technique](solution/README.md#identity-and-privacy) avant de changer de mode.

## 3. Démarrer et vérifier

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
docker compose logs init
```

Le service `db` charge les tables RH. Le service `init` exécute les migrations, prépare les documents et les index puis contrôle la qualité des données. Il se termine normalement avec le code 0. Le service `api` démarre ensuite.

1. Ouvrez [la page de santé](http://localhost:8000/health) et attendez que `ready` vaille `true`.
2. Dans [la conversation](http://localhost:8000/ui), choisissez le salarié 35 en mode démo.
3. Demandez « Quel est le plafond pour une nuit d’hôtel à Lyon ? ». Vérifiez le montant de 120 € et la référence à la procédure de frais.
4. Consultez [le tableau de bord](http://localhost:8000/dashboard) pour voir les mesures disponibles.

Pour arrêter les services en conservant le volume PostgreSQL, utilisez `docker compose down`.

## 4. Résoudre un problème

| Symptôme | Vérification |
| --- | --- |
| La commande Docker échoue | Vérifiez que le moteur Docker fonctionne et que le terminal se trouve dans `solution`. |
| Les tests échouent avec `UnicodeEncodeError` sous Windows | Activez le mode UTF-8 de Python avec `python -X utf8 tests/test_grounding.py` ou définissez `$env:PYTHONUTF8 = '1'` dans PowerShell. |
| Le service `init` échoue | Consultez `docker compose logs init db`. Au premier démarrage, vérifiez l’accès aux modèles et l’espace disque. |
| Un port est occupé | Modifiez `API_PORT` ou `DB_PORT` dans `solution/.env`. Les valeurs par défaut sur l’hôte sont 8000 et 5434. Relancez Compose et adaptez les URL. |
| La page répond, mais le modèle est indisponible | Vérifiez la clé, le quota et `docker compose logs api`. La page de santé seule ne valide pas le fournisseur. |
| Les documents semblent anciens | L’initialisation réutilise les index existants. Testez une réindexation sur une copie isolée avant de toucher à une base contenant des corrections. |

Le dossier [infra](infra/docker-compose.yml) sert aux expériences séparées. Il ne faut pas lancer le script de rechargement CSV pour démarrer l’assistant. Ce script remplace les enregistrements RH de la base ciblée.

[Accueil du projet](README.md) · [Tests et mesures](solution/FINAL_REVIEW.md)
