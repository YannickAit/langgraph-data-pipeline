"""Lance le pipeline sur les CSV piégés du dossier cas/ et calcule un score.

Rien n'est écrit en base : on s'arrête à la pause de validation humaine, puis on
compare la table proposée au résultat attendu, écrit à la main dans cas/*.json.
"""
import json
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

from pipeline import MODELE, Plan, appliquer, code_http, creer_app, creer_llm, lire

PAUSE = 12  # secondes entre deux cas, pour respecter la limite par minute de l'offre gratuite


def simplifier(valeur):
    """Ramène une valeur pandas à un type simple, comparable au JSON."""
    if pd.isna(valeur):
        return None
    if isinstance(valeur, date):
        return valeur.isoformat()
    return valeur.item() if hasattr(valeur, "item") else valeur


def identiques(a, b) -> bool:
    # En Python, True == 1 : on exige donc que les deux soient des booléens, ou aucun.
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def comparer(df: pd.DataFrame, plan: Plan, attendu: dict) -> str:
    """Renvoie '' si tout est juste, sinon la première différence trouvée."""
    for col in plan.colonnes:
        obtenu = [simplifier(v) for v in df[col.cible]]
        voulu = attendu[col.source]
        if len(obtenu) != len(voulu):
            return f"{len(obtenu)} lignes au lieu de {len(voulu)}"
        for ligne, (o, v) in enumerate(zip(obtenu, voulu), start=1):
            if not identiques(o, v):
                return f"'{col.source}' ligne {ligne} : {o!r} au lieu de {v!r}"
    return ""


def evaluer_cas(app, csv: Path) -> dict:
    cas = json.loads(csv.with_suffix(".json").read_text(encoding="utf-8"))
    config = {"configurable": {"thread_id": csv.stem}}
    app.invoke({"chemin": str(csv)}, config)
    etat = app.get_state(config)
    essais = etat.values["essais"]

    if not etat.next:  # le pipeline a abandonné
        detail = "" if cas["attendu"] is None else "abandon : " + etat.values["erreurs"][0]
    elif cas["attendu"] is None:
        detail = "plan accepté alors qu'il fallait refuser"
    else:
        plan = Plan(**etat.values["plan"])
        detail = comparer(appliquer(lire(str(csv)), plan)[0], plan, cas["attendu"])
    return {"nom": csv.stem, "piege": cas["piege"], "ok": not detail,
            "essais": essais, "detail": detail}


def tableau(resultats: list[dict]) -> str:
    score = sum(r["ok"] for r in resultats)
    lignes = [f"Modèle : `{MODELE}`, le {date.today():%d/%m/%Y}. **Score : {score}/{len(resultats)}**", "",
              "| Cas | Piège | Résultat | Essais | Détail |", "|---|---|---|---|---|"]
    for r in resultats:
        detail = r["detail"].replace("|", "/").replace("\n", " ")
        lignes.append(f"| {r['nom']} | {r['piege']} | {'réussi' if r['ok'] else 'raté'} "
                      f"| {r['essais']} | {detail} |")
    return "\n".join(lignes) + "\n"


def main():
    app = creer_app(creer_llm())
    fichiers = sorted(Path("cas").glob("*.csv"))
    resultats = []
    for i, csv in enumerate(fichiers):
        if i:
            time.sleep(PAUSE)
        try:
            r = evaluer_cas(app, csv)
        except Exception as e:
            if code_http(e) is None:
                raise
            sys.exit(f"\nArrêt au cas {csv.stem}, l'API a répondu {code_http(e)} : {e}\n"
                     "Score non calculé : il serait faux sur une partie des cas.")
        resultats.append(r)
        print(f"{'réussi' if r['ok'] else 'RATÉ  '}  {r['nom']:<22} {r['essais']} essai(s)  {r['detail']}")
    Path("resultats.md").write_text(tableau(resultats), encoding="utf-8")
    print(f"\nScore : {sum(r['ok'] for r in resultats)}/{len(resultats)} (tableau dans resultats.md)")


if __name__ == "__main__":
    main()
