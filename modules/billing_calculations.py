"""
Module de calcul de la facturation électrique ONEE Haute Tension (60 kV).
Conforme aux règles de tarification de l'ONEE et aux dossiers techniques d'audit.

Formules :
- RC = E_HP * P_HP + E_HPL * P_HPL + E_HC * P_HC
- PS1 = HP, PS2 = HPL, PS3 = HC, dans cet ordre, sans tri :
  Ppond = PS1 + 0.6*(PS2 - PS1) + 0.4*(PS3 - PS2)
- RP annuelle = Pf * Ppond ; RP mensuelle = RP annuelle / 12
- RDPS mensuelle = (1.5 * Pf / 12) * somme sur les 3 postes de max(0, PA - PS)
- RDPS annuelle = somme des 12 mois
- Total = RC + RP + RDPS (arrondir seulement à l'affichage)
- Règle contractuelle : HP <= HPL <= HC. Si non respectée, afficher "règle contractuelle à vérifier"
  et exclure ce cas de l'optimiseur.
"""

from typing import Dict, Any, Tuple, Optional
import pandas as pd
import numpy as np

from data.baseline_data import (
    INITIAL_TARIFFS,
    INITIAL_SUBSCRIBED_POWERS,
    HOURLY_SLOTS_2019,
    get_initial_billing_data,
)


def verify_contractual_rule(ps_hp: float, ps_hpl: float, ps_hc: float) -> Tuple[bool, str]:
    """
    Vérifie la règle contractuelle ONEE : HP <= HPL <= HC.
    Si non respecté, retourne (False, 'règle contractuelle à vérifier').
    """
    if ps_hp <= ps_hpl <= ps_hc:
        return True, "Règle contractuelle respectée (HP ≤ HPL ≤ HC)"
    else:
        return False, "règle contractuelle à vérifier"


def calculate_weighted_subscribed_power(
    ps_hp: float, ps_hpl: float, ps_hc: float
) -> Tuple[float, bool, str]:
    """
    Calcule la puissance réduite pondérée (Ppond en kW) selon la formule stricte du cahier :
    PS1=HP, PS2=HPL, PS3=HC, dans cet ordre, sans tri :
    Ppond = PS1 + 0.6*(PS2 - PS1) + 0.4*(PS3 - PS2)

    Retourne : (Ppond, est_valide_contrat, message_contrat)
    """
    ps1 = float(ps_hp)
    ps2 = float(ps_hpl)
    ps3 = float(ps_hc)

    is_valid, msg = verify_contractual_rule(ps1, ps2, ps3)
    p_pond = ps1 + 0.6 * (ps2 - ps1) + 0.4 * (ps3 - ps2)

    return p_pond, is_valid, msg


def calculate_power_charge(fixed_charge_rate: float, p_pond: float) -> Dict[str, float]:
    """
    Calcule la redevance de puissance (RP).
    RP annuelle = Pf * Ppond
    RP mensuelle = RP annuelle / 12
    """
    rp_annuelle = float(fixed_charge_rate) * float(p_pond)
    rp_mensuelle = rp_annuelle / 12.0
    return {
        "rp_annuelle_dh": rp_annuelle,
        "rp_mensuelle_dh": rp_mensuelle,
        "p_pond_kw": p_pond,
    }


def calculate_monthly_overrun_charge(
    pa_hp: float,
    pa_hpl: float,
    pa_hc: float,
    ps_hp: float,
    ps_hpl: float,
    ps_hc: float,
    fixed_charge_rate: float,
) -> Dict[str, float]:
    """
    Calcule la redevance de dépassement de puissance souscrite (RDPS) pour un mois :
    RDPS mensuelle = (1.5 * Pf / 12) * somme sur les 3 postes de max(0, PA - PS)
    """
    rate = (1.5 * float(fixed_charge_rate)) / 12.0
    dep_hp = max(0.0, float(pa_hp) - float(ps_hp))
    dep_hpl = max(0.0, float(pa_hpl) - float(ps_hpl))
    dep_hc = max(0.0, float(pa_hc) - float(ps_hc))

    depassement_total_kw = dep_hp + dep_hpl + dep_hc
    rdps_mensuelle = rate * depassement_total_kw

    return {
        "rdps_mensuelle_dh": rdps_mensuelle,
        "depassement_total_kw": depassement_total_kw,
        "depassement_hp_kw": dep_hp,
        "depassement_hpl_kw": dep_hpl,
        "depassement_hc_kw": dep_hc,
    }


def calculate_monthly_consumption_charge(
    e_hp: float,
    e_hpl: float,
    e_hc: float,
    p_hp: float,
    p_hpl: float,
    p_hc: float,
) -> Dict[str, float]:
    """
    Calcule la redevance de consommation (RC) pour un mois :
    RC = E_HP * P_HP + E_HPL * P_HPL + E_HC * P_HC
    """
    c_hp = float(e_hp) * float(p_hp)
    c_hpl = float(e_hpl) * float(p_hpl)
    c_hc = float(e_hc) * float(p_hc)
    rc_totale = c_hp + c_hpl + c_hc

    return {
        "rc_mensuelle_dh": rc_totale,
        "cout_hp_dh": c_hp,
        "cout_hpl_dh": c_hpl,
        "cout_hc_dh": c_hc,
    }


def calculate_annual_bill(
    billing_df: pd.DataFrame,
    ps_dict: Dict[str, float],
    tariff_dict: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Calcule la facture électrique annuelle complète à partir du tableau des 12 mois.

    Paramètres :
    - billing_df : DataFrame avec colonnes Energie et Puissance Appelée
    - ps_dict : dictionnaire {'HP': float, 'HPL': float, 'HC': float}
    - tariff_dict : dictionnaire tarifaire {'prime_fixe': float, 'prix_hp': float, 'prix_hpl': float, 'prix_hc': float}

    Retourne le bilan complet non arrondi (l'arrondi se fait uniquement à l'affichage).
    """
    ps_hp = float(ps_dict.get("HP", ps_dict.get("puissance_souscrite_hp_kw", 12.0)))
    ps_hpl = float(ps_dict.get("HPL", ps_dict.get("puissance_souscrite_hpl_kw", 20.0)))
    ps_hc = float(ps_dict.get("HC", ps_dict.get("puissance_souscrite_hc_kw", 20.0)))

    p_pond, is_valid_contract, contract_msg = calculate_weighted_subscribed_power(ps_hp, ps_hpl, ps_hc)

    pf = float(tariff_dict["prime_fixe"])
    p_hp = float(tariff_dict["prix_hp"])
    p_hpl = float(tariff_dict["prix_hpl"])
    p_hc = float(tariff_dict["prix_hc"])

    rp_info = calculate_power_charge(pf, p_pond)
    rp_annuelle = rp_info["rp_annuelle_dh"]
    rp_mensuelle = rp_info["rp_mensuelle_dh"]

    monthly_details = []
    total_rc = 0.0
    total_cout_hp = 0.0
    total_cout_hpl = 0.0
    total_cout_hc = 0.0

    total_rdps = 0.0
    total_depassement_kw = 0.0

    total_e_hp = 0.0
    total_e_hpl = 0.0
    total_e_hc = 0.0

    max_pa_observee = 0.0

    for idx, row in billing_df.iterrows():
        mois = row.get("Mois", f"Mois {idx+1}")
        e_hp = float(row["Energie_HP_kWh"])
        e_hpl = float(row["Energie_HPL_kWh"])
        e_hc = float(row["Energie_HC_kWh"])

        pa_hp = float(row["Puissance_Appelee_HP_kW"])
        pa_hpl = float(row["Puissance_Appelee_HPL_kW"])
        pa_hc = float(row["Puissance_Appelee_HC_kW"])

        max_pa_observee = max(max_pa_observee, pa_hp, pa_hpl, pa_hc)

        total_e_hp += e_hp
        total_e_hpl += e_hpl
        total_e_hc += e_hc

        rc_m = calculate_monthly_consumption_charge(e_hp, e_hpl, e_hc, p_hp, p_hpl, p_hc)
        rdps_m = calculate_monthly_overrun_charge(pa_hp, pa_hpl, pa_hc, ps_hp, ps_hpl, ps_hc, pf)

        total_rc += rc_m["rc_mensuelle_dh"]
        total_cout_hp += rc_m["cout_hp_dh"]
        total_cout_hpl += rc_m["cout_hpl_dh"]
        total_cout_hc += rc_m["cout_hc_dh"]

        total_rdps += rdps_m["rdps_mensuelle_dh"]
        total_depassement_kw += rdps_m["depassement_total_kw"]

        total_mois = rc_m["rc_mensuelle_dh"] + rp_mensuelle + rdps_m["rdps_mensuelle_dh"]

        monthly_details.append({
            "Mois": mois,
            "Energie_HP_kWh": e_hp,
            "Energie_HPL_kWh": e_hpl,
            "Energie_HC_kWh": e_hc,
            "Energie_Totale_kWh": e_hp + e_hpl + e_hc,
            "Puissance_Appelee_HP_kW": pa_hp,
            "Puissance_Appelee_HPL_kW": pa_hpl,
            "Puissance_Appelee_HC_kW": pa_hc,
            "Cout_HP_DH": rc_m["cout_hp_dh"],
            "Cout_HPL_DH": rc_m["cout_hpl_dh"],
            "Cout_HC_DH": rc_m["cout_hc_dh"],
            "RC_DH": rc_m["rc_mensuelle_dh"],
            "RP_DH": rp_mensuelle,
            "RDPS_DH": rdps_m["rdps_mensuelle_dh"],
            "Total_Facture_DH": total_mois,
            "Depassement_kW": rdps_m["depassement_total_kw"],
        })

    total_energie_kwh = total_e_hp + total_e_hpl + total_e_hc
    total_facture_dh = total_rc + rp_annuelle + total_rdps

    # Durée d'utilisation indicative (h) = Énergie totale / Puissance maximale appelée
    duree_utilisation_h = (total_energie_kwh / max_pa_observee) if max_pa_observee > 0 else 0.0

    return {
        "energie_totale_kwh": total_energie_kwh,
        "energie_hp_kwh": total_e_hp,
        "energie_hpl_kwh": total_e_hpl,
        "energie_hc_kwh": total_e_hc,
        "redevance_consommation_dh": total_rc,
        "cout_hp_dh": total_cout_hp,
        "cout_hpl_dh": total_cout_hpl,
        "cout_hc_dh": total_cout_hc,
        "redevance_puissance_dh": rp_annuelle,
        "redevance_depassement_dh": total_rdps,
        "total_facture_dh": total_facture_dh,
        "p_pond_kw": p_pond,
        "ps_hp_kw": ps_hp,
        "ps_hpl_kw": ps_hpl,
        "ps_hc_kw": ps_hc,
        "regle_contractuelle_valide": is_valid_contract,
        "message_contractuel": contract_msg,
        "puissance_max_observee_kw": max_pa_observee,
        "duree_utilisation_indicative_h": duree_utilisation_h,
        "total_depassement_annuel_kw": total_depassement_kw,
        "details_mensuels": pd.DataFrame(monthly_details),
    }


def reconstitute_energies_from_powers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Recalcule les énergies E = PA * jours * heures par jour du poste,
    selon le calendrier et les plages horaires 2019 :
    - Jan-Mar et Oct-Déc = 10 HPL / 5 HP / 9 HC
    - Avr-Sep = 11 HPL / 5 HP / 8 HC
    Ne doit être exécuté que si l'utilisateur en fait la demande explicite.
    """
    recalculated = df.copy()
    for idx, row in recalculated.iterrows():
        m_num = int(row.get("Numero_Mois", idx + 1))
        slot = HOURLY_SLOTS_2019.get(m_num, {"jours": 30, "heures_hpl": 10, "heures_hp": 5, "heures_hc": 9})
        jours = slot["jours"]
        h_hpl = slot["heures_hpl"]
        h_hp = slot["heures_hp"]
        h_hc = slot["heures_hc"]

        pa_hp = float(row["Puissance_Appelee_HP_kW"])
        pa_hpl = float(row["Puissance_Appelee_HPL_kW"])
        pa_hc = float(row["Puissance_Appelee_HC_kW"])

        e_hp = round(pa_hp * jours * h_hp, 2)
        e_hpl = round(pa_hpl * jours * h_hpl, 2)
        e_hc = round(pa_hc * jours * h_hc, 2)

        recalculated.loc[idx, "Energie_HP_kWh"] = e_hp
        recalculated.loc[idx, "Energie_HPL_kWh"] = e_hpl
        recalculated.loc[idx, "Energie_HC_kWh"] = e_hc
        recalculated.loc[idx, "Energie_Totale_kWh"] = round(e_hp + e_hpl + e_hc, 2)
        recalculated.loc[idx, "Type_Energie"] = "Reconstituée (recalculée à la demande)"

    return recalculated


def validate_cu_benchmark() -> Dict[str, Any]:
    """
    Valide les données de référence CU 2019 contre les résultats attendus :
    - Total énergie = 153 423.52 kWh
    - CU : RC = 126 265.20 ; RP = 7 006.78 ; RDPS = 6.26 ; Total = 133 278.24 DH
    - Ppond = 16.8 kW
    """
    df = get_initial_billing_data()
    bill = calculate_annual_bill(df, INITIAL_SUBSCRIBED_POWERS, INITIAL_TARIFFS["CU"])

    expected = {
        "energie_totale_kwh": 153423.52,
        "redevance_consommation_dh": 126265.20,
        "redevance_puissance_dh": 7006.78,
        "redevance_depassement_dh": 6.26,
        "total_facture_dh": 133278.24,
        "p_pond_kw": 16.80,
    }

    errors = []
    tol = 0.01
    for k, exp_val in expected.items():
        actual_val = bill[k]
        if abs(actual_val - exp_val) > tol:
            errors.append(f"{k}: attendu {exp_val}, obtenu {actual_val} (écart = {actual_val - exp_val:.4f})")

    return {
        "conforme": len(errors) == 0,
        "erreurs": errors,
        "calcul": bill,
        "attendu": expected,
    }
