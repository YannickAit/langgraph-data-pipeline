"""Tests sans IA réelle : un faux modèle renvoie des réponses écrites d'avance."""
import pandas as pd
import pytest
from langgraph.types import Command
from sqlalchemy import create_engine

import pipeline
from pipeline import Colonne, Diagnostic, Plan, creer_app

CONFIG = {"configurable": {"thread_id": "test"}}


def plan(suffixe="kg"):
    return Plan(colonnes=[
        Colonne(source="Nom Patient", cible="nom", type="texte"),
        Colonne(source="Date naissance", cible="date_naissance", type="date",
                formats_date=["%d/%m/%Y", "%Y-%m-%d"]),
        Colonne(source="Poids", cible="poids_kg", type="decimal", suffixe=suffixe,
                valeurs_manquantes=["inconnu"]),
        Colonne(source="Taille cm", cible="taille_cm", type="entier", valeurs_manquantes=["N/A"]),
        Colonne(source="Fumeur", cible="fumeur", type="booleen"),
        Colonne(source="Visites", cible="visites", type="entier"),
    ])


class FauxModele:
    def __init__(self, plans):
        self.plans, self.prompts = list(plans), []

    def with_structured_output(self, schema, **_):
        self.schema = schema
        return self

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return Diagnostic(problemes=["unités"]) if self.schema is Diagnostic else self.plans.pop(0)


@pytest.fixture
def base(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setattr(pipeline, "BASE", url)
    return create_engine(url)


def test_corrige_puis_charge(base):
    llm = FauxModele([plan(suffixe=""), plan()])  # le 1er plan oublie "kg"
    app = creer_app(llm)
    app.invoke({"chemin": "patients.csv"}, CONFIG)
    assert app.get_state(CONFIG).next == ("validation",)
    assert app.get_state(CONFIG).values["essais"] == 2
    assert "62,5 kg" in llm.prompts[-1] and "a échoué" in llm.prompts[-1]

    app.invoke(Command(resume="oui"), CONFIG)
    df = pd.read_sql("select * from patients", base)
    assert len(df) == 5  # doublon retiré
    assert df["poids_kg"].tolist()[:2] == [62.5, 81.0]
    assert df["poids_kg"].isna().sum() == 1


def test_refus_n_ecrit_rien(base):
    app = creer_app(FauxModele([plan()]))
    app.invoke({"chemin": "patients.csv"}, CONFIG)
    fin = app.invoke(Command(resume="non"), CONFIG)
    assert "refusé" in fin["resultat"]
    assert pd.read_sql("select name from sqlite_master", base).empty


def test_abandonne_apres_trois_essais(base):
    app = creer_app(FauxModele([plan(suffixe="")] * 3))
    fin = app.invoke({"chemin": "patients.csv"}, CONFIG)
    assert fin["essais"] == 3 and "Échec" in fin["resultat"]

def test_unite_perdue_est_une_erreur():
    p = plan()
    p.colonnes[2].cible = "poids"  # il manque _kg
    _, erreurs = pipeline.appliquer(pipeline.lire("patients.csv"), p)
    assert any("kg" in e for e in erreurs)


def test_vraie_donnee_declaree_manquante():
    p = plan()
    p.colonnes[2].valeurs_manquantes = ["inconnu", "81 kg"]
    _, erreurs = pipeline.appliquer(pipeline.lire("patients.csv"), p)
    assert len(erreurs) == 1 and "81 kg" in erreurs[0]