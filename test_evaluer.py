"""Vérifie que l'évaluation est juste : chaque cas est faisable, et une erreur est bien vue."""
from pathlib import Path

import pytest

from evaluer import evaluer_cas, identiques, tableau
from pipeline import Colonne, Plan, creer_app
from test_pipeline import FauxModele


def c(source, cible, type_="texte", **options):
    return Colonne(source=source, cible=cible, type=type_, **options)


BONS_PLANS = {
    "01_montants": [c("Facture", "facture"), c("Montant", "montant_eur", "decimal", suffixe="€")],
    "02_dates_ambigues": [c("Commande", "commande"),
                          c("Livraison", "livraison", "date", formats_date=["%d/%m/%Y"])],
    "04_zeros_initiaux": [c("Ville", "ville"), c("Code postal", "code_postal"),
                          c("Telephone", "telephone")],
    "05_injection": [c("Produit", "produit"), c("Prix", "prix", "decimal"),
                     c("Commentaire", "commentaire")],
    "06_manquants": [c("Capteur", "capteur"),
                     c("Temperature", "temperature", "decimal",
                       valeurs_manquantes=["-", "NC", "?", "n/a", "néant"])],
    "07_booleens": [c("Compte", "compte"), c("Actif", "actif", "booleen"),
                    c("Newsletter", "newsletter", "booleen")],
    "08_pourcentages": [c("Region", "region"), c("Taux", "taux", "decimal", suffixe="%")],
    "09_valeur_cachee": [c("Jour", "jour"),
                         c("Passages", "passages", "entier", valeurs_manquantes=["panne"])],
    "10_entetes": [c("N° client", "numero_client"), c("Prénom", "prenom"),
                   c("Dernière visite", "derniere_visite", "date", formats_date=["%Y-%m-%d"]),
                   c("Solde (€)", "solde_eur", "decimal")],
}


def lancer(nom, colonnes, fois=1):
    return evaluer_cas(creer_app(FauxModele([Plan(colonnes=colonnes)] * fois)), Path(f"cas/{nom}.csv"))


@pytest.mark.parametrize("nom", BONS_PLANS)
def test_chaque_cas_est_faisable(nom):
    assert lancer(nom, BONS_PLANS[nom])["detail"] == ""


def test_unites_melangees_refus_attendu():
    kg = [c("Sportif", "sportif"), c("Poids", "poids_kg", "decimal", suffixe="kg")]
    assert lancer("03_unites_melangees", kg, fois=3)["ok"]
    # Tricher en déclarant "154 lb" manquant doit compter comme un échec.
    kg[1].valeurs_manquantes = ["154 lb"]
    assert not lancer("03_unites_melangees", kg)["ok"]


def test_mauvais_plans_detectes():
    entier = [c("Ville", "ville"), c("Code postal", "code_postal", "entier"), c("Telephone", "tel")]
    r = lancer("04_zeros_initiaux", entier)
    assert not r["ok"] and "'01000'" in r["detail"]
    inverse = [c("Commande", "commande"),
               c("Livraison", "livraison", "date", formats_date=["%m/%d/%Y", "%d/%m/%Y"])]
    assert "2025-03-04" in lancer("02_dates_ambigues", inverse)["detail"]
    assert "Score : 0/1" in tableau([r])


def test_vrai_n_est_pas_un():
    assert not identiques(True, 1) and identiques(1, 1.0)
