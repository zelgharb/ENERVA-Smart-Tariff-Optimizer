"""
Module de validation et contrôle qualité des données de facturation.
Règles strictes de contrôle :
1. Refus catégorique des valeurs négatives avec message clair en français.
2. Refus des valeurs non numériques.
3. Refus des colonnes obligatoires manquantes.
4. Refus des mois en double.
5. Alerte si la consommation totale annuelle change par rapport aux données initiales (153 423,52 kWh).
6. Fonctions de génération de modèles d'import CSV et Excel conformes.
"""

import io
from typing import Dict, Any, List, Tuple, Optional
import pandas as pd
import numpy as np

from data.baseline_data import (
    INITIAL_BILLING_DATAFRAME,
    format_nombre_fr,
    parse_nombre_fr,
)

# Colonnes obligatoires pour une table de facturation mensuelle complète
REQUIRED_COLUMNS = [
    "Mois",
    "Puissance_Appelee_HP_kW",
    "Puissance_Appelee_HPL_kW",
    "Puissance_Appelee_HC_kW",
    "Energie_HP_kWh",
    "Energie_HPL_kWh",
    "Energie_HC_kWh",
]

NUMERIC_COLUMNS = [
    "Puissance_Appelee_HP_kW",
    "Puissance_Appelee_HPL_kW",
    "Puissance_Appelee_HC_kW",
    "Energie_HP_kWh",
    "Energie_HPL_kWh",
    "Energie_HC_kWh",
]

# Noms français des mois valides
MONTH_NAMES = [
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
]


def validate_billing_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Vérifie la conformité rigoureuse d'un DataFrame de facturation.
    Retourne :
    {
        'est_valide': bool,
        'erreurs': List[str],
        'avertissements': List[str],
        'df_nettoye': Optional[pd.DataFrame],
        'consommation_changee': bool,
        'ecart_consommation_kwh': float,
    }
    """
    erreurs = []
    avertissements = []

    if df is None or len(df) == 0:
        return {
            "est_valide": False,
            "erreurs": ["Le fichier ou tableau de données est entièrement vide."],
            "avertissements": [],
            "df_nettoye": None,
            "consommation_changee": False,
            "ecart_consommation_kwh": 0.0,
        }

    # 1. Vérification des colonnes manquantes
    colonnes_manquantes = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if colonnes_manquantes:
        erreurs.append(
            f"Colonnes obligatoires manquantes dans le fichier : {', '.join(colonnes_manquantes)}."
        )
        return {
            "est_valide": False,
            "erreurs": erreurs,
            "avertissements": avertissements,
            "df_nettoye": None,
            "consommation_changee": False,
            "ecart_consommation_kwh": 0.0,
        }

    df_clean = df.copy()
    for col in NUMERIC_COLUMNS:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].astype(object)

    # 2. Vérification des doublons sur les mois
    mois_series = df_clean["Mois"].astype(str).str.strip()
    doublons = mois_series[mois_series.duplicated()].unique()
    if len(doublons) > 0:
        erreurs.append(f"Mois en double détectés dans le tableau : {', '.join(doublons)}.")

    # 3. Vérification du nombre de mois
    if len(df_clean) != 12:
        avertissements.append(
            f"Le tableau contient {len(df_clean)} mois au lieu des 12 mois complets de l'année civile."
        )

    # 4. Vérification et conversion des types numériques, détection de non-numériques et négatifs
    for col in NUMERIC_COLUMNS:
        for idx, val in df_clean[col].items():
            mois_nom = df_clean.loc[idx, "Mois"]
            try:
                num_val = parse_nombre_fr(val)
                df_clean.loc[idx, col] = num_val
                if num_val < 0.0:
                    erreurs.append(
                        f"Valeur négative interdite : colonne '{col}', ligne '{mois_nom}' = {val}."
                    )
            except Exception:
                erreurs.append(
                    f"Valeur non numérique invalide : colonne '{col}', ligne '{mois_nom}' = '{val}'."
                )

    # Si erreurs bloquantes, on arrête ici
    if len(erreurs) > 0:
        return {
            "est_valide": False,
            "erreurs": erreurs,
            "avertissements": avertissements,
            "df_nettoye": None,
            "consommation_changee": False,
            "ecart_consommation_kwh": 0.0,
        }

    # Calcul de la colonne Energie Totale
    df_clean["Energie_Totale_kWh"] = (
        df_clean["Energie_HP_kWh"] + df_clean["Energie_HPL_kWh"] + df_clean["Energie_HC_kWh"]
    )

    # 5. Détection de changement de consommation totale par rapport à la référence (153 423.52 kWh)
    ref_total = INITIAL_BILLING_DATAFRAME["Energie_Totale_kWh"].sum()
    actuel_total = df_clean["Energie_Totale_kWh"].sum()
    ecart_conso = actuel_total - ref_total

    consommation_changee = abs(ecart_conso) > 0.1
    if consommation_changee:
        signe = "+" if ecart_conso > 0 else ""
        avertissements.append(
            f"Attention : La consommation totale annuelle ({format_nombre_fr(actuel_total, 2)} kWh) "
            f"diffère de la référence 2019 ({format_nombre_fr(ref_total, 2)} kWh), soit {signe}{format_nombre_fr(ecart_conso, 2)} kWh."
        )

    return {
        "est_valide": True,
        "erreurs": [],
        "avertissements": avertissements,
        "df_nettoye": df_clean,
        "consommation_changee": consommation_changee,
        "ecart_consommation_kwh": ecart_conso,
    }


def parse_uploaded_file(uploaded_file) -> Tuple[Optional[pd.DataFrame], List[str]]:
    """
    Lit un fichier téléversé (CSV ou Excel) et le convertit en DataFrame prêt pour validation.
    Gère les séparateurs français (virgule, point-virgule) et encodages (UTF-8, Latin-1).
    """
    filename = uploaded_file.name.lower()
    errors = []

    try:
        if filename.endswith(".csv"):
            content = uploaded_file.getvalue()
            # Tester UTF-8 puis Latin-1
            for encoding in ["utf-8-sig", "utf-8", "latin-1"]:
                try:
                    text = content.decode(encoding)
                    # Détection du séparateur (; ou ,)
                    sep = ";" if ";" in text[:500] else ","
                    df = pd.read_csv(io.StringIO(text), sep=sep)
                    return df, []
                except UnicodeDecodeError:
                    continue
            errors.append("Impossible de décoder l'encodage du fichier CSV.")
            return None, errors

        elif filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file, engine="openpyxl")
            return df, []
        else:
            errors.append("Format non pris en charge. Veuillez fournir un fichier CSV ou Excel (.xlsx).")
            return None, errors

    except Exception as e:
        errors.append(f"Erreur de lecture du fichier : {str(e)}")
        return None, errors


def generate_template_csv() -> bytes:
    """Génère un modèle CSV type en français prêt à remplir."""
    df_template = INITIAL_BILLING_DATAFRAME[[
        "Mois",
        "Puissance_Appelee_HP_kW",
        "Puissance_Appelee_HPL_kW",
        "Puissance_Appelee_HC_kW",
        "Energie_HP_kWh",
        "Energie_HPL_kWh",
        "Energie_HC_kWh",
    ]].copy()

    # Formater les nombres avec virgule et séparateur point-virgule
    csv_buffer = io.StringIO()
    df_template.to_csv(csv_buffer, sep=";", index=False, decimal=",")
    return csv_buffer.getvalue().encode("utf-8-sig")


def generate_template_excel() -> bytes:
    """Génère un classeur Excel type en français avec consignes."""
    df_template = INITIAL_BILLING_DATAFRAME[[
        "Mois",
        "Puissance_Appelee_HP_kW",
        "Puissance_Appelee_HPL_kW",
        "Puissance_Appelee_HC_kW",
        "Energie_HP_kWh",
        "Energie_HPL_kWh",
        "Energie_HC_kWh",
    ]].copy()

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_template.to_excel(writer, sheet_name="Donnees_Facturation", index=False)
        # Onglet d'aide
        df_instructions = pd.DataFrame({
            "Consigne": [
                "1. Ne pas modifier le nom des colonnes.",
                "2. Renseigner les 12 mois de janvier à décembre.",
                "3. Les puissances appelées sont en kW (ex. 19,44).",
                "4. Les énergies sont en kWh (ex. 6026,40).",
                "5. Les valeurs doivent être positives ou nulles.",
                "6. Enregistrer et téléverser dans l'Espace d'optimisation.",
            ]
        })
        df_instructions.to_excel(writer, sheet_name="Instructions", index=False)

    return output.getvalue()
