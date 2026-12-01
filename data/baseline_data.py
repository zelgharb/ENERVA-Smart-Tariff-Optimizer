"""
Référentiel des données de base de l'usine CIMAT Ben Ahmed (2019).
Trois états de données :
1. Données initiales 2019 : référence immuable.
2. Données actives : enregistrées et conservées après redémarrage.
3. Données simulées : scénarios temporaires ou sauvegardés sous un nom.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np

# Répertoires
DATA_DIR = Path(__file__).resolve().parent
ACTIVE_DATA_FILE = DATA_DIR / "active_billing_data.json"
ACTIVE_TARIFFS_FILE = DATA_DIR / "active_tariffs.json"
ACTIVE_SETTINGS_FILE = DATA_DIR / "active_settings.json"
SAVED_SCENARIOS_FILE = DATA_DIR / "saved_scenarios.json"
CONFIDENCE_FILE = DATA_DIR / "confidence_notes.json"

# Informations sur le site
SITE_INFO = {
    "nom": "Ciments de l'Atlas — Cimenterie de Ben Ahmed",
    "site": "Usine CIMAT Ben Ahmed",
    "region": "Région de Settat, Maroc",
    "contrat": "Haute Tension ONEE (60 kV)",
    "annee_reference": 2019,
    "puissance_souscrite_hp_kw": 12.0,
    "puissance_souscrite_hpl_kw": 20.0,
    "puissance_souscrite_hc_kw": 20.0,
    "option_actuelle": "CU",
}

# Tarifs ONEE réglementaires HT (2019)
INITIAL_TARIFFS = {
    "TLU": {
        "nom": "Très Longue Utilisation (> 6 000 h)",
        "code": "TLU",
        "prime_fixe": 2086.96,       # DH/kW/an
        "prix_hp": 0.72500,          # DH/kWh
        "prix_hpl": 0.58009,         # DH/kWh
        "prix_hc": 0.54939,          # DH/kWh
        "seuil_heures": 6000,
        "niveau_confiance_dt3": "C",
    },
    "MU": {
        "nom": "Moyenne Utilisation (3 500 – 6 000 h)",
        "code": "MU",
        "prime_fixe": 835.7544,      # DH/kW/an
        "prix_hp": 1.18956,          # DH/kWh
        "prix_hpl": 0.70070,         # DH/kWh
        "prix_hc": 0.54939,          # DH/kWh
        "seuil_heures": 3500,
        "niveau_confiance_dt3": "C",
    },
    "CU": {
        "nom": "Courte Utilisation (1 000 – 3 500 h) — Option actuelle",
        "code": "CU",
        "prime_fixe": 417.0702,      # DH/kW/an
        "prix_hp": 1.58780,          # DH/kWh
        "prix_hpl": 0.82351,         # DH/kWh
        "prix_hc": 0.57605,          # DH/kWh
        "seuil_heures": 1000,
        "niveau_confiance_dt3": "Référence",
    },
    "TCU": {
        "nom": "Très Courte Utilisation (< 1 000 h)",
        "code": "TCU",
        "prime_fixe": 370.0088,      # DH/kW/an
        "prix_hp": 1.84202,          # DH/kWh
        "prix_hpl": 0.85018,         # DH/kWh
        "prix_hc": 0.579912,         # DH/kWh
        "seuil_heures": 0,
        "niveau_confiance_dt3": "C",
    },
}

# Puissances souscrites initiales (kW)
INITIAL_SUBSCRIBED_POWERS = {
    "HP": 12.0,
    "HPL": 20.0,
    "HC": 20.0,
}

# Plages horaires 2019 (heures par jour) :
# Janvier à Mars et Octobre à Décembre = 10 HPL / 5 HP / 9 HC (Total = 24 h)
# Avril à Septembre = 11 HPL / 5 HP / 8 HC (Total = 24 h)
HOURLY_SLOTS_2019 = {
    1: {"jours": 31, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9},
    2: {"jours": 28, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9},
    3: {"jours": 31, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9},
    4: {"jours": 30, "heures_hpl": 11, "heures_hp": 5, "heures_hc": 8},
    5: {"jours": 31, "heures_hpl": 11, "heures_hp": 5, "heures_hc": 8},
    6: {"jours": 30, "heures_hpl": 11, "heures_hp": 5, "heures_hc": 8},
    7: {"jours": 31, "heures_hpl": 11, "heures_hp": 5, "heures_hc": 8},
    8: {"jours": 31, "heures_hpl": 11, "heures_hp": 5, "heures_hc": 8},
    9: {"jours": 30, "heures_hpl": 11, "heures_hp": 5, "heures_hc": 8},
    10: {"jours": 31, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9},
    11: {"jours": 30, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9},
    12: {"jours": 31, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9},
}

# Puissances appelées 2019 de janvier à décembre (kW)
# HP : 10.22, 7.23, 9.28, 11.05, 10.69, 10.36, 10.90, 11.34, 11.19, 11.44, 11.16, 11.01
# HPL: 19.44, 18.93, 19.18, 19.62, 19.51, 19.33, 19.44, 19.65, 19.62, 19.51, 20.12, 19.36
# HC : 19.15, 18.79, 19.04, 19.47, 19.15, 19.08, 19.08, 19.11, 19.33, 19.18, 19.54, 19.51
RAW_CALLED_POWERS_2019 = [
    {"mois": "Janvier", "numero_mois": 1, "pa_hp": 10.22, "pa_hpl": 19.44, "pa_hc": 19.15},
    {"mois": "Février", "numero_mois": 2, "pa_hp": 7.23, "pa_hpl": 18.93, "pa_hc": 18.79},
    {"mois": "Mars", "numero_mois": 3, "pa_hp": 9.28, "pa_hpl": 19.18, "pa_hc": 19.04},
    {"mois": "Avril", "numero_mois": 4, "pa_hp": 11.05, "pa_hpl": 19.62, "pa_hc": 19.47},
    {"mois": "Mai", "numero_mois": 5, "pa_hp": 10.69, "pa_hpl": 19.51, "pa_hc": 19.15},
    {"mois": "Juin", "numero_mois": 6, "pa_hp": 10.36, "pa_hpl": 19.33, "pa_hc": 19.08},
    {"mois": "Juillet", "numero_mois": 7, "pa_hp": 10.90, "pa_hpl": 19.44, "pa_hc": 19.08},
    {"mois": "Août", "numero_mois": 8, "pa_hp": 11.34, "pa_hpl": 19.65, "pa_hc": 19.11},
    {"mois": "Septembre", "numero_mois": 9, "pa_hp": 11.19, "pa_hpl": 19.62, "pa_hc": 19.33},
    {"mois": "Octobre", "numero_mois": 10, "pa_hp": 11.44, "pa_hpl": 19.51, "pa_hc": 19.18},
    {"mois": "Novembre", "numero_mois": 11, "pa_hp": 11.16, "pa_hpl": 20.12, "pa_hc": 19.54},
    {"mois": "Décembre", "numero_mois": 12, "pa_hp": 11.01, "pa_hpl": 19.36, "pa_hc": 19.51},
]

def build_initial_monthly_dataset() -> pd.DataFrame:
    """
    Construit le jeu de données initial de référence 2019 :
    Énergies reconstituées E = PA * jours * heures_poste.
    Totaux attendus :
    HP : 19 182,60 kWh ; HPL : 74 669,00 kWh ; HC : 59 571,92 kWh ; Total = 153 423,52 kWh.
    """
    rows = []
    for entry in RAW_CALLED_POWERS_2019:
        m_num = entry["numero_mois"]
        slot_info = HOURLY_SLOTS_2019[m_num]
        jours = slot_info["jours"]
        h_hpl = slot_info["heures_hpl"]
        h_hp = slot_info["heures_hp"]
        h_hc = slot_info["heures_hc"]

        pa_hp = entry["pa_hp"]
        pa_hpl = entry["pa_hpl"]
        pa_hc = entry["pa_hc"]

        e_hp = round(pa_hp * jours * h_hp, 2)
        e_hpl = round(pa_hpl * jours * h_hpl, 2)
        e_hc = round(pa_hc * jours * h_hc, 2)
        e_total = round(e_hp + e_hpl + e_hc, 2)

        rows.append({
            "Mois": entry["mois"],
            "Numero_Mois": m_num,
            "Jours": jours,
            "Heures_HPL": h_hpl,
            "Heures_HP": h_hp,
            "Heures_HC": h_hc,
            "Puissance_Appelee_HP_kW": pa_hp,
            "Puissance_Appelee_HPL_kW": pa_hpl,
            "Puissance_Appelee_HC_kW": pa_hc,
            "Energie_HP_kWh": e_hp,
            "Energie_HPL_kWh": e_hpl,
            "Energie_HC_kWh": e_hc,
            "Energie_Totale_kWh": e_total,
            "Type_Energie": "Reconstituée (non mesurée)",
        })

    return pd.DataFrame(rows)

INITIAL_BILLING_DATAFRAME = build_initial_monthly_dataset()

# Formatage français strict selon la directive absolue
def format_nombre_fr(valeur: float, decimales: int = 2) -> str:
    """Formate un nombre selon les conventions françaises (espace séparateur milliers, virgule décimale)."""
    if pd.isna(valeur):
        return "—"
    try:
        val = float(valeur)
    except (ValueError, TypeError):
        return str(valeur)
    
    fmt = f"{{:,.{decimales}f}}"
    formatted = fmt.format(val).replace(",", " ").replace(".", ",")
    return formatted

def format_devise_fr(valeur: float, decimales: int = 2) -> str:
    """Formate un montant en dirhams marocains (DH)."""
    return f"{format_nombre_fr(valeur, decimales)} DH"

def parse_nombre_fr(texte: Any) -> float:
    """Convertit une chaîne ou un nombre avec espace et virgule en float."""
    if isinstance(texte, (int, float)):
        return float(texte)
    if texte is None or pd.isna(texte):
        return 0.0
    s = str(texte).strip().replace(" ", "").replace("\xa0", "").replace(",", ".")
    for suffix in ["DH", "dh", "kWh", "kwh", "kW", "kw", "%"]:
        s = s.replace(suffix, "")
    try:
        return float(s)
    except ValueError:
        raise ValueError(f"Impossible de convertir la valeur '{texte}' en nombre.")

# Gestion des 3 états de données (Initiales, Actives, Simulées)

def get_initial_billing_data() -> pd.DataFrame:
    """Retourne une copie immuable des données initiales de référence 2019."""
    return INITIAL_BILLING_DATAFRAME.copy()

def get_initial_tariffs() -> Dict[str, Dict[str, Any]]:
    """Retourne une copie immuable des tarifs initiaux 2019."""
    return json.loads(json.dumps(INITIAL_TARIFFS))

def get_initial_subscribed_powers() -> Dict[str, float]:
    """Retourne les puissances souscrites initiales."""
    return INITIAL_SUBSCRIBED_POWERS.copy()

def load_active_billing_data() -> pd.DataFrame:
    """Charge les données actives persistées, ou initialise avec les données 2019 si aucun fichier n'existe."""
    if ACTIVE_DATA_FILE.exists():
        try:
            with open(ACTIVE_DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            df = pd.DataFrame(data)
            # Vérifier que les colonnes indispensables existent
            required = ["Mois", "Energie_HP_kWh", "Energie_HPL_kWh", "Energie_HC_kWh", 
                        "Puissance_Appelee_HP_kW", "Puissance_Appelee_HPL_kW", "Puissance_Appelee_HC_kW"]
            if all(col in df.columns for col in required):
                return df
        except Exception:
            pass
    return get_initial_billing_data()

def save_active_billing_data(df: pd.DataFrame) -> None:
    """Enregistre les données actives pour conservation après redémarrage."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    records = df.to_dict(orient="records")
    with open(ACTIVE_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

def reset_active_billing_data() -> pd.DataFrame:
    """Réinitialise les données actives avec les données initiales de référence 2019."""
    if ACTIVE_DATA_FILE.exists():
        ACTIVE_DATA_FILE.unlink()
    return get_initial_billing_data()

def load_active_tariffs() -> Dict[str, Dict[str, Any]]:
    """Charge les tarifs actifs modifiables."""
    if ACTIVE_TARIFFS_FILE.exists():
        try:
            with open(ACTIVE_TARIFFS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return get_initial_tariffs()

def save_active_tariffs(tariffs: Dict[str, Dict[str, Any]]) -> None:
    """Enregistre les tarifs actifs modifiés."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(ACTIVE_TARIFFS_FILE, "w", encoding="utf-8") as f:
        json.dump(tariffs, f, ensure_ascii=False, indent=2)

def reset_active_tariffs() -> Dict[str, Dict[str, Any]]:
    """Réinitialise les tarifs actifs aux tarifs réglementaires 2019."""
    if ACTIVE_TARIFFS_FILE.exists():
        ACTIVE_TARIFFS_FILE.unlink()
    return get_initial_tariffs()

def load_active_settings() -> Dict[str, Any]:
    """Charge les paramètres actifs (puissances souscrites, option sélectionnée)."""
    defaults = {
        "puissance_souscrite_hp_kw": 12.0,
        "puissance_souscrite_hpl_kw": 20.0,
        "puissance_souscrite_hc_kw": 20.0,
        "option_actuelle": "CU",
        "dernier_scenario_nom": "",
    }
    if ACTIVE_SETTINGS_FILE.exists():
        try:
            with open(ACTIVE_SETTINGS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                defaults.update(saved)
        except Exception:
            pass
    return defaults

def save_active_settings(settings: Dict[str, Any]) -> None:
    """Enregistre les paramètres actifs."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(ACTIVE_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)

def reset_active_settings() -> Dict[str, Any]:
    """Réinitialise les paramètres actifs."""
    if ACTIVE_SETTINGS_FILE.exists():
        ACTIVE_SETTINGS_FILE.unlink()
    return load_active_settings()

def load_saved_scenarios() -> List[Dict[str, Any]]:
    """Charge les scénarios sauvegardés."""
    if SAVED_SCENARIOS_FILE.exists():
        try:
            with open(SAVED_SCENARIOS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_scenario(scenario: Dict[str, Any]) -> None:
    """Ajoute ou met à jour un scénario nommé sans écraser les données actives."""
    scenarios = load_saved_scenarios()
    # Remplacer si le nom existe déjà, sinon ajouter
    nom = scenario.get("nom", "Scénario sans nom")
    updated = [s for s in scenarios if s.get("nom") != nom]
    updated.append(scenario)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SAVED_SCENARIOS_FILE, "w", encoding="utf-8") as f:
        json.dump(updated, f, ensure_ascii=False, indent=2)

def delete_scenario(scenario_name: str) -> None:
    """Supprime un scénario nommé."""
    scenarios = load_saved_scenarios()
    filtered = [s for s in scenarios if s.get("nom") != scenario_name]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SAVED_SCENARIOS_FILE, "w", encoding="utf-8") as f:
        json.dump(filtered, f, ensure_ascii=False, indent=2)

def clear_all_scenarios() -> None:
    """Efface tous les scénarios sauvegardés."""
    if SAVED_SCENARIOS_FILE.exists():
        SAVED_SCENARIOS_FILE.unlink()
