# langgraph-data-pipeline

Pipeline de données CSV orchestré par IA.
Nettoie un CSV sale et le charge en base. Des agents IA **proposent** le nettoyage,
du code classique l'**applique et le vérifie**, un humain **valide** avant l'écriture.

```mermaid
flowchart LR
    CSV --> profiler --> agent_analyse --> agent_nettoyage --> verifier
    verifier -- "erreurs (3 essais max)" --> agent_nettoyage
    verifier -- OK --> validation{validation humaine}
    verifier -- "3 échecs" --> abandon
    validation -- oui --> charger --> Base[(Base de données)]
    validation -- non --> abandon
```

## Lancer

```powershell
python -m venv .venv
.venv\Scripts\activate          # Linux / macOS : source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Linux / macOS : cp ; puis y mettre une clé API Gemini
python pipeline.py patients.csv
```

La clé se crée gratuitement sur [aistudio.google.com/apikey](https://aistudio.google.com/apikey).

Le résultat est écrit dans `resultat.db` (SQLite). Pour PostgreSQL, ajouter dans `.env` :
`DATABASE_URL=postgresql+psycopg://utilisateur:motdepasse@localhost/ma_base`

## Évaluation

`python evaluer.py` lance le pipeline sur les 10 CSV piégés du dossier `cas/`, compare chaque
résultat à la réponse attendue et écrit le score dans `resultats.md`. Un des cas doit être refusé.

## Tests

`python -m pytest` : aucune clé nécessaire, l'IA est remplacée par un faux modèle.

## Choix techniques

- **L'IA n'exécute rien** : elle remplit un plan au format imposé (Pydantic), limité à quelques opérations.
- **Aucune perte silencieuse** : une valeur impossible à convertir est une erreur renvoyée à l'agent.
- **LangGraph** gère la boucle de correction et la pause de validation humaine.

`patients.csv` contient des données fictives. Des exemples de valeurs du CSV sont envoyés
à l'API : ne pas utiliser de vraies données personnelles.
