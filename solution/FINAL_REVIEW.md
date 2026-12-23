# Vérifier une version de l’assistant RH

Ce guide distingue les contrôles locaux, la mesure d’une API en direct et le rejeu de réponses enregistrées. Il complète le [guide de démarrage](../PREREQUIS.md). Exécutez les commandes depuis `solution/`, dans une copie de test.

## 1. Préparer les tests

Le conteneur de l’API fournit les dépendances du service. Pour lancer les scripts ci-dessous sur l’hôte, utilisez un environnement Python dédié et les dépendances de [solution/requirements.txt](requirements.txt).

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt httpx==0.28.1
```

Sous PowerShell, utilisez `.\.venv\Scripts\Activate.ps1` à la place de la commande `source`. Le fichier `solution/.env` indique aux scripts locaux le port PostgreSQL de l’hôte et les identifiants de connexion.

## 2. Contrôler les composants

Ces scripts testent notamment le contrat HTTP, la validation SQL et la cohérence des nombres cités. Ils ne nécessitent ni base de données ni fournisseur de génération en direct.

```bash
python -X utf8 tests/test_final.py
python -X utf8 tests/test_api.py
python -X utf8 tests/test_sql_validation.py
python -X utf8 tests/test_grounding.py
```

Pour les contrôles suivants, utilisez une base PostgreSQL de test initialisée et le jeu de données fictif fourni. Le module de qualité actualise le registre des anomalies. Certains bancs créent des données temporaires ou écrivent des rapports dans `results/benchmarks/`. Les rapports historiques restent dans `benchmarks/`. Consultez le [plan du dépôt](../docs/REPOSITORY.md) pour les dépendances et les fichiers à conserver.

```bash
python -m data_quality
python tests/test_data_quality.py
python db/tests/test_access.py
python tests/test_final_db.py
python -m benchmarks.isolation_eval
```

Vérifiez notamment que deux salariés utilisant le même identifiant de session ne partagent pas leur historique. Lorsqu’une question documentaire aboutit à une lecture SQL, le résultat détaillé doit aussi rester hors du contexte transmis au modèle externe.

Pour examiner l’ingestion et les relances, utilisez les bancs dédiés après l’initialisation des documents. Le test de recherche hybride ajoute un vecteur de test dans une transaction annulée à la fin du contrôle.

```bash
python ingestion/tests/test_ingestion.py
python -m benchmarks.retrieval_eval --check-gold
python tests/test_retrieval_db.py
python -m benchmarks.followup_eval
python -m benchmarks.ingestion_adversarial
```

Le banc de relances compare une formulation incomplète avec une reformulation humaine. Il ne mesure donc pas directement le routeur automatique.

## 3. Mesurer une exécution en direct

Le [jeu de développement](../eval/questions_dev.jsonl) contient 43 questions. Le [script de mesure](../eval/evaluate.py) utilise des profils simulés sans jeton. Réservez cette procédure à une instance locale isolée en mode démo. Ne désactivez pas la protection d’une installation partagée pour lancer ces tests.

Vérifiez que l’API est prête, que le fournisseur est disponible et que les sessions de test n’ont pas déjà appris les corrections du jeu. La commande suivante produit des réponses, des scores et une synthèse dans `results/baseline/`. Choisissez un autre nom pour chaque nouvel essai.

```bash
python ../eval/evaluate.py --questions ../eval/questions_dev.jsonl --config ../eval/eval_config.json --db ../data/hris/mednumtrust_hr.db --endpoint http://localhost:8000 --team local --out results/baseline
```

Pour afficher les agrégats dans le [tableau de bord](http://localhost:8000/dashboard), inspectez les erreurs et les réponses avant de charger les scores.

```bash
python -m app.scorecard results/baseline/local_scores.json --label live
```

## 4. Recalculer un score hors ligne

Le rejeu évalue les réponses existantes sans interroger de nouveau l’assistant. Conservez les fichiers bruts en local.

```bash
python ../eval/evaluate.py --questions ../eval/questions_dev.jsonl --config ../eval/eval_config.json --db ../data/hris/mednumtrust_hr.db --responses results/baseline/local_responses.jsonl --team local --out results/replay
python -m app.scorecard results/replay/local_scores.json --label replay
```

La durée d’un rejeu ne mesure pas la latence du service. Les bibliothèques de similarité installées peuvent également modifier le score. Consignez la version du code, le modèle, les quotas et l’état des caches dans la [fiche d’expérience](../docs/REPORT_TEMPLATE.md).

## 5. Interpréter les résultats

- Pour comparer `optimized` et `datrics_strict`, gardez les mêmes questions, modèles et conditions de départ. Modifiez `NL2SQL_PROFILE` dans `solution/.env`, recréez le service et distinguez les sorties des deux essais.
- Séparez les refus justifiés, les refus injustifiés et les divulgations observées. Une demande transmise par le premier filtre ne suffit pas à établir une fuite.
- Vérifiez les résultats SQL par rapport aux valeurs attendues, puis les chiffres et les citations dans la réponse finale.
- Les anciens fichiers de `benchmarks/` et le [rapport de l’équipe AIAC-24](../livrables/RAPPORT_data_ia_AIAC24.md) décrivent leurs exécutions d’origine. Une modification du code nécessite une nouvelle mesure pour annoncer un nouveau résultat.
