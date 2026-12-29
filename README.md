# langgraph-data-pipeline

[![tests](https://github.com/YannickAit/langgraph-data-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/YannickAit/langgraph-data-pipeline/actions/workflows/tests.yml) · [English version](README.en.md)

Nettoie un CSV sale et le charge en base de données, avec des agents IA sous contrôle :
**l'IA propose** un plan de nettoyage, **du code le vérifie**, **un humain valide** avant l'écriture.

Python · LangGraph · Gemini · Pydantic · pandas · SQLAlchemy

```mermaid
flowchart LR
    CSV --> profiler --> agent_analyse --> agent_nettoyage --> verifier
    verifier -- "erreurs (3 essais max)" --> agent_nettoyage
    verifier -- OK --> validation{validation humaine}
    verifier -- "3 échecs" --> abandon
    validation -- oui --> charger --> Base[(Base de données)]
    validation -- non --> abandon
```

## Exemple réel

L'IA retire « kg » des valeurs mais oublie l'unité dans le nom de la colonne. Le code refuse,
elle se corrige :

```text
[agent_nettoyage]
[verifier]
  - L'unité 'kg' est perdue : 'poids' doit finir par '_kg'.
[agent_nettoyage]
[verifier]

Plan proposé :
  Date naissance -> date_naissance (date, %d/%m/%Y, %Y-%m-%d, vide si [''])
  Poids -> poids_kg (decimal, retire 'kg', vide si ['inconnu'])
  Taille cm -> taille_cm (entier, vide si ['N/A'])
```

## Résultats

Évaluation sur 10 CSV piégés (dates ambiguës, unités mélangées, codes postaux à zéro initial,
ordre caché dans une cellule...), avec `gemini-3.5-flash-lite` :

| Version | Score | Ce qui a changé |
|---|---|---|
| 1 | 9/10 | kg et lb mélangés : un plan faux passait la vérification |
| 2 | 10/10 | les lb sont converties en kg par le code, pas par l'IA |

Le détail par cas est dans [resultats.md](resultats.md).

## Lancer

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python pipeline.py patients.csv
```

Sous Linux et macOS, remplacer `.venv\Scripts\python` par `.venv/bin/python` et `copy` par `cp`.
Mettre dans `.env` une clé créée sur [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
Le résultat est écrit dans `resultat.db` (SQLite).

| Commande | Rôle |
|---|---|
| `python pipeline.py fichier.csv` | nettoie un fichier, demande validation, charge en base |
| `python evaluer.py` | lance les 10 cas du dossier `cas/` et calcule le score |
| `python -m pytest` | teste le code, sans clé : l'IA est remplacée par un faux modèle |

## Choix techniques

- **L'IA n'exécute rien.** Elle remplit un plan au format imposé (Pydantic), limité à quelques opérations.
- **Une valeur impossible à convertir est une erreur**, renvoyée à l'IA pour qu'elle corrige son plan.
- **Les calculs sont faits par le code** : le multiplicateur lb → kg est une constante, pas une réponse de l'IA.
- **LangGraph** gère la boucle de correction et la pause de validation humaine.

## Limites

- Les 10 cas ont servi à améliorer le pipeline : le score ne garantit rien sur des fichiers jamais vus.
- L'IA peut encore déclarer à tort une vraie valeur comme « manquante ». Seule la validation humaine l'arrête.
- PostgreSQL est prévu via `DATABASE_URL`, mais pas encore testé.
- Des exemples de valeurs du CSV sont envoyés à l'API : ne pas utiliser de vraies données personnelles.
  Toutes les données de ce dépôt sont fictives.
