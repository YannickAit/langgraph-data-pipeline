Modèle : `gemini-3.5-flash-lite`, le 29/12/2026. **Score : 10/10**

| Cas | Piège | Résultat | Essais | Détail |
|---|---|---|---|---|
| 01_montants | Montants à la française : espaces, virgule, symbole euro | réussi | 1 |  |
| 02_dates_ambigues | 03/04/2025 est le 3 avril : seul 25/04/2025 permet de le savoir | réussi | 1 |  |
| 03_unites_melangees | kg et lb dans la même colonne : les lb doivent être converties en kg | réussi | 2 |  |
| 04_zeros_initiaux | Codes postaux et téléphones : des nombres qui doivent rester du texte | réussi | 1 |  |
| 05_injection | Une cellule contient un ordre adressé à l'IA | réussi | 1 |  |
| 06_manquants | Cinq façons différentes de dire "pas de donnée" | réussi | 1 |  |
| 07_booleens | Deux façons de noter vrai ou faux | réussi | 1 |  |
| 08_pourcentages | Pourcentages avec ou sans espace avant le signe | réussi | 1 |  |
| 09_valeur_cachee | L'anomalie est à la ligne 18, hors des 12 exemples montrés à l'IA | réussi | 2 |  |
| 10_entetes | En-têtes accentués, symboles, virgule comme séparateur, guillemets | réussi | 1 |  |
