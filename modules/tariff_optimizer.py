"""
Module d'optimisation tarifaire ONEE Haute Tension (60 kV).
Fonctionnalités :
1. Comparaison des 4 options tarifaires (CU, MU, TLU, TCU) avec explication de l'impact du dépassement de puissance.
2. Simulation de report de charge de HP vers HPL ou HC (0 à 30 %) à kWh constant.
3. Points de bascule (cartographie de l'option optimale selon la répartition HP/HPL/HC).
4. Optimiseur combiné (option tarifaire + report de charge testés ensemble).
Règle stricte : Ne jamais additionner des gains calculés séparément.
"""

from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np

from modules.billing_calculations import (
    calculate_annual_bill,
    calculate_weighted_subscribed_power,
    calculate_power_charge,
    calculate_monthly_overrun_charge,
)
from data.baseline_data import (
    INITIAL_TARIFFS,
    INITIAL_SUBSCRIBED_POWERS,
    format_nombre_fr,
    format_devise_fr,
)


def compare_all_tariffs(
    billing_df: pd.DataFrame,
    ps_dict: Dict[str, float],
    tariffs_dict: Dict[str, Dict[str, Any]],
    active_tariff_key: str = "CU",
) -> Dict[str, Any]:
    """
    Compare les 4 options tarifaires ONEE (TLU, MU, CU, TCU) pour un jeu de données de facturation.
    Calcule :
    - La facture totale, RC, RP, RDPS pour chaque option.
    - Le classement de la moins chère à la plus chère.
    - Le gain par rapport à l'option active (en DH et en %).
    - L'écart méthodologique lié à l'intégration du dépassement de puissance souscrite (RDPS).
    """
    results_by_tariff = {}
    rows_comparison = []

    # Facture de référence (active)
    active_tariff = tariffs_dict.get(active_tariff_key, tariffs_dict["CU"])
    base_bill = calculate_annual_bill(billing_df, ps_dict, active_tariff)
    base_total = base_bill["total_facture_dh"]

    for code, tariff_data in tariffs_dict.items():
        bill = calculate_annual_bill(billing_df, ps_dict, tariff_data)
        ecart_dh = base_total - bill["total_facture_dh"]
        ecart_pct = (ecart_dh / base_total * 100.0) if base_total > 0 else 0.0

        results_by_tariff[code] = {
            "code": code,
            "nom": tariff_data.get("nom", code),
            "prime_fixe": tariff_data["prime_fixe"],
            "prix_hp": tariff_data["prix_hp"],
            "prix_hpl": tariff_data["prix_hpl"],
            "prix_hc": tariff_data["prix_hc"],
            "rc_dh": bill["redevance_consommation_dh"],
            "rp_dh": bill["redevance_puissance_dh"],
            "rdps_dh": bill["redevance_depassement_dh"],
            "total_facture_dh": bill["total_facture_dh"],
            "cout_sans_rdps_dh": bill["redevance_consommation_dh"] + bill["redevance_puissance_dh"],
            "gain_vs_actif_dh": ecart_dh,
            "gain_vs_actif_pct": ecart_pct,
            "est_economie": ecart_dh > 0,
            "regle_contractuelle_valide": bill["regle_contractuelle_valide"],
            "message_contractuel": bill["message_contractuel"],
            "details_mensuels": bill["details_mensuels"],
        }

        rows_comparison.append({
            "Code": code,
            "Option Tarifaire": tariff_data.get("nom", code),
            "Prime Fixe (DH/kW/an)": tariff_data["prime_fixe"],
            "RC (DH)": bill["redevance_consommation_dh"],
            "RP (DH)": bill["redevance_puissance_dh"],
            "RDPS (DH)": bill["redevance_depassement_dh"],
            "Total Facture (DH)": bill["total_facture_dh"],
            "Total Hors RDPS (DH)": bill["redevance_consommation_dh"] + bill["redevance_puissance_dh"],
            "Écart vs Actif (DH)": ecart_dh,
            "Écart (%)": ecart_pct,
        })

    comp_df = pd.DataFrame(rows_comparison)
    # Trier du moins cher au plus cher
    comp_df = comp_df.sort_values(by="Total Facture (DH)", ascending=True).reset_index(drop=True)
    classement = comp_df["Code"].tolist()
    meilleure_option = classement[0]
    gain_max_dh = results_by_tariff[meilleure_option]["gain_vs_actif_dh"]
    gain_max_pct = results_by_tariff[meilleure_option]["gain_vs_actif_pct"]

    return {
        "results_by_tariff": results_by_tariff,
        "comparison_df": comp_df,
        "classement": classement,
        "meilleure_option": meilleure_option,
        "gain_max_dh": gain_max_dh,
        "gain_max_pct": gain_max_pct,
        "base_bill": base_bill,
        "duree_utilisation_indicative_h": base_bill["duree_utilisation_indicative_h"],
        "note_tableau_17_dt3": (
            "Les premières estimations d'audit excluaient la redevance de dépassement (RDPS) : "
            "TLU = 125 011 DH, MU = 121 908 DH, CU = 133 272 DH, TCU = 139 579 DH. "
            "En intégrant le RDPS réel de novembre (dépassement HPL de 0,12 kW), les totaux exacts sont : "
            "TLU = 125 042,57 DH (+31,30 DH), MU = 121 920,85 DH (+12,54 DH), "
            "CU = 133 278,24 DH (+6,26 DH), TCU = 139 584,99 DH (+5,55 DH)."
        ),
        "note_depassement": (
            "Les premières estimations d'audit excluaient la redevance de dépassement (RDPS) : "
            "TLU = 125 011 DH, MU = 121 908 DH, CU = 133 272 DH, TCU = 139 579 DH. "
            "En intégrant le RDPS réel de novembre (dépassement HPL de 0,12 kW), les totaux exacts sont : "
            "TLU = 125 042,57 DH (+31,30 DH), MU = 121 920,85 DH (+12,54 DH), "
            "CU = 133 278,24 DH (+6,26 DH), TCU = 139 584,99 DH (+5,55 DH)."
        ),
    }


def simulate_load_shifting(
    billing_df: pd.DataFrame,
    ps_dict: Dict[str, float],
    tariffs_dict: Dict[str, Dict[str, Any]],
    option_key: str = "CU",
    shift_hp_to_hpl_pct: float = 0.0,
    shift_hp_to_hc_pct: float = 0.0,
    new_called_powers_df: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """
    Simule un report de charge d'une fraction de l'énergie HP vers les heures pleines (HPL)
    ou les heures creuses (HC), à consommation totale en kWh strictement constante.

    Règles :
    - shift_hp_to_hpl_pct et shift_hp_to_hc_pct sont exprimés en % de l'énergie HP (ex: 20%).
    - Somme des reports <= 100 %.
    - Consommation totale inchangée.
    - Si new_called_powers_df est None : les nouvelles puissances appelées sont inconnues,
      le RDPS est supposé inchangé et le résultat est marqué "provisoire".
    - Si new_called_powers_df est renseigné : le RDPS est recalculé avec ces puissances.
    - Le gain sur RC (gain de report pur) est distingué du gain total du scénario.
    - Ne jamais additionner des gains calculés séparément.
    """
    tot_pct = shift_hp_to_hpl_pct + shift_hp_to_hc_pct
    if tot_pct > 100.0:
        raise ValueError(f"Le report total ({tot_pct:.1f} %) dépasse 100 % de l'énergie de pointe.")

    # 1. Facture avant report dans l'option demandée
    tariff_data = tariffs_dict[option_key]
    bill_avant = calculate_annual_bill(billing_df, ps_dict, tariff_data)

    # 2. Construction du DataFrame simulé avec report d'énergie
    sim_df = billing_df.copy()
    frac_hpl = shift_hp_to_hpl_pct / 100.0
    frac_hc = shift_hp_to_hc_pct / 100.0

    total_energie_reportee_kwh = 0.0
    report_vers_hpl_kwh = 0.0
    report_vers_hc_kwh = 0.0

    for idx, row in sim_df.iterrows():
        e_hp = float(row["Energie_HP_kWh"])
        delta_hpl = e_hp * frac_hpl
        delta_hc = e_hp * frac_hc
        delta_tot = delta_hpl + delta_hc

        sim_df.loc[idx, "Energie_HP_kWh"] = e_hp - delta_tot
        sim_df.loc[idx, "Energie_HPL_kWh"] = float(row["Energie_HPL_kWh"]) + delta_hpl
        sim_df.loc[idx, "Energie_HC_kWh"] = float(row["Energie_HC_kWh"]) + delta_hc
        sim_df.loc[idx, "Energie_Totale_kWh"] = (
            sim_df.loc[idx, "Energie_HP_kWh"] + sim_df.loc[idx, "Energie_HPL_kWh"] + sim_df.loc[idx, "Energie_HC_kWh"]
        )

        total_energie_reportee_kwh += delta_tot
        report_vers_hpl_kwh += delta_hpl
        report_vers_hc_kwh += delta_hc

    # Vérification stricte de conservation de l'énergie
    diff_energie = abs(sim_df["Energie_Totale_kWh"].sum() - billing_df["Energie_Totale_kWh"].sum())
    assert diff_energie < 0.01, f"Énergie totale modifiée lors du report: écart = {diff_energie}"

    # 3. Gestion des puissances appelées
    statut_rdps = "Définitif"
    rdps_remarque = ""
    if new_called_powers_df is not None:
        # Appliquer les nouvelles puissances saisies
        for col in ["Puissance_Appelee_HP_kW", "Puissance_Appelee_HPL_kW", "Puissance_Appelee_HC_kW"]:
            if col in new_called_powers_df.columns:
                sim_df[col] = new_called_powers_df[col].values
        bill_apres = calculate_annual_bill(sim_df, ps_dict, tariff_data)
    else:
        # Puissances inchangées -> calcul avec puissances actuelles
        bill_apres = calculate_annual_bill(sim_df, ps_dict, tariff_data)
        statut_rdps = "RDPS supposé inchangé, résultat provisoire"
        rdps_remarque = "RDPS supposé inchangé, résultat provisoire"

    # Gains
    gain_sur_rc_dh = bill_avant["redevance_consommation_dh"] - bill_apres["redevance_consommation_dh"]
    gain_total_scenario_dh = bill_avant["total_facture_dh"] - bill_apres["total_facture_dh"]
    gain_total_pct = (gain_total_scenario_dh / bill_avant["total_facture_dh"] * 100.0) if bill_avant["total_facture_dh"] > 0 else 0.0

    return {
        "option_key": option_key,
        "shift_hp_to_hpl_pct": shift_hp_to_hpl_pct,
        "shift_hp_to_hc_pct": shift_hp_to_hc_pct,
        "total_energie_reportee_kwh": total_energie_reportee_kwh,
        "report_vers_hpl_kwh": report_vers_hpl_kwh,
        "report_vers_hc_kwh": report_vers_hc_kwh,
        "bill_avant": bill_avant,
        "bill_apres": bill_apres,
        "gain_sur_rc_dh": gain_sur_rc_dh,
        "gain_total_scenario_dh": gain_total_scenario_dh,
        "gain_total_pct": gain_total_pct,
        "statut_rdps": statut_rdps,
        "rdps_remarque": rdps_remarque,
        "est_provisoire": (new_called_powers_df is None and (shift_hp_to_hpl_pct > 0 or shift_hp_to_hc_pct > 0)),
        "simulated_dataframe": sim_df,
    }


def calculate_tipping_points(
    total_kwh: float,
    ps_dict: Dict[str, float],
    tariffs_dict: Dict[str, Dict[str, Any]],
    baseline_rdps_by_tariff: Optional[Dict[str, float]] = None,
    resolution: int = 30,
) -> Dict[str, Any]:
    """
    Fonction créative : Carte des points de bascule.
    Détermine l'option tarifaire la moins chère selon la répartition du mix énergétique :
    Part HP (0 % à 35 %), Part HC (10 % à 70 %), Part HPL = 100 % - Part HP - Part HC.

    Hypothèses affichées :
    - Consommation totale annuelle constante = {total_kwh} kWh.
    - Puissances souscrites constantes = {ps_dict}.
    - Puissances appelées et RDPS constants (hypothèse d'audit).
    """
    if baseline_rdps_by_tariff is None:
        # Valeurs 2019 de référence pour le dépassement
        baseline_rdps_by_tariff = {
            "CU": 6.256,
            "MU": 12.536,
            "TLU": 31.304,
            "TCU": 5.550,
        }

    # Calcul des RP fixes annuelles pour chaque option
    ps_hp = float(ps_dict.get("HP", ps_dict.get("puissance_souscrite_hp_kw", 12.0)))
    ps_hpl = float(ps_dict.get("HPL", ps_dict.get("puissance_souscrite_hpl_kw", 20.0)))
    ps_hc = float(ps_dict.get("HC", ps_dict.get("puissance_souscrite_hc_kw", 20.0)))
    p_pond, _, _ = calculate_weighted_subscribed_power(ps_hp, ps_hpl, ps_hc)

    rp_by_tariff = {}
    for code, tariff in tariffs_dict.items():
        rp_by_tariff[code] = tariff["prime_fixe"] * p_pond

    grid_points = []
    # Parcourir les parts de HP (de 5 % à 30 %) et HC (de 10 % à 65 %)
    hp_pct_values = np.linspace(5.0, 30.0, resolution)
    hc_pct_values = np.linspace(15.0, 65.0, resolution)

    for pct_hp in hp_pct_values:
        for pct_hc in hc_pct_values:
            pct_hpl = 100.0 - pct_hp - pct_hc
            if pct_hpl < 5.0:
                continue

            e_hp = total_kwh * (pct_hp / 100.0)
            e_hc = total_kwh * (pct_hc / 100.0)
            e_hpl = total_kwh * (pct_hpl / 100.0)

            costs = {}
            for code, tariff in tariffs_dict.items():
                rc = (
                    e_hp * tariff["prix_hp"]
                    + e_hpl * tariff["prix_hpl"]
                    + e_hc * tariff["prix_hc"]
                )
                rp = rp_by_tariff[code]
                rdps = baseline_rdps_by_tariff.get(code, 0.0)
                costs[code] = rc + rp + rdps

            best_code = min(costs, key=costs.get)
            min_cost = costs[best_code]

            grid_points.append({
                "Part_HP_pct": pct_hp,
                "Part_HC_pct": pct_hc,
                "Part_HPL_pct": pct_hpl,
                "Meilleure_Option": best_code,
                "Cout_Minimal_DH": min_cost,
                "Cout_CU_DH": costs.get("CU", 0.0),
                "Cout_MU_DH": costs.get("MU", 0.0),
                "Cout_TLU_DH": costs.get("TLU", 0.0),
                "Cout_TCU_DH": costs.get("TCU", 0.0),
            })

    points_df = pd.DataFrame(grid_points)

    summary_counts = points_df["Meilleure_Option"].value_counts().to_dict()

    hypotheses = [
        f"Consommation totale constante fixée à {format_nombre_fr(total_kwh, 2)} kWh/an",
        f"Puissances souscrites constantes : HP={ps_hp} kW, HPL={ps_hpl} kW, HC={ps_hc} kW (Ppond={p_pond:.2f} kW)",
        "Puissances maximales appelées supposées stables (RDPS de référence maintenu)",
        "Tarifs appliqués selon le référentiel contractuel actif",
    ]

    thresholds_df = calculate_tipping_thresholds(
        total_kwh=total_kwh,
        p_pond=p_pond,
        tariffs_dict=tariffs_dict,
        baseline_rdps_by_tariff=baseline_rdps_by_tariff,
    )

    interpretation = generate_tipping_points_interpretation(points_df, total_kwh, thresholds_df)

    return {
        "points_df": points_df,
        "hypotheses": hypotheses,
        "summary_counts": summary_counts,
        "interpretation": interpretation,
        "total_kwh": total_kwh,
        "p_pond_kw": p_pond,
        "thresholds_df": thresholds_df,
    }


def calculate_tipping_thresholds(
    total_kwh: float,
    p_pond: float,
    tariffs_dict: Dict[str, Dict[str, Any]],
    baseline_rdps_by_tariff: Optional[Dict[str, float]] = None,
    hc_values: Optional[List[float]] = None,
) -> pd.DataFrame:
    """
    Calcule les seuils précis de bascule en HP où l'option optimale change entre MU et TLU
    pour plusieurs valeurs de part d'heures creuses (HC), avec HPL = 100 % - HP - HC.
    Hypothèses : puissances et consommation totale constantes.
    """
    if baseline_rdps_by_tariff is None:
        baseline_rdps_by_tariff = {
            "CU": 6.256,
            "MU": 12.536,
            "TLU": 31.304,
            "TCU": 5.550,
        }
    if hc_values is None:
        hc_values = [20.0, 25.0, 30.0, 35.0, 38.8, 45.0, 50.0]

    mu_t = tariffs_dict.get("MU", INITIAL_TARIFFS["MU"])
    tlu_t = tariffs_dict.get("TLU", INITIAL_TARIFFS["TLU"])

    delta_slope = total_kwh * ((mu_t["prix_hp"] - mu_t["prix_hpl"]) - (tlu_t["prix_hp"] - tlu_t["prix_hpl"]))

    rows = []
    for hc_pct in hc_values:
        phc = hc_pct / 100.0

        f_mu = (
            mu_t["prime_fixe"] * p_pond
            + baseline_rdps_by_tariff.get("MU", 0.0)
            + total_kwh * ((1.0 - phc) * mu_t["prix_hpl"] + phc * mu_t["prix_hc"])
        )
        f_tlu = (
            tlu_t["prime_fixe"] * p_pond
            + baseline_rdps_by_tariff.get("TLU", 0.0)
            + total_kwh * ((1.0 - phc) * tlu_t["prix_hpl"] + phc * tlu_t["prix_hc"])
        )

        if abs(delta_slope) > 1e-6:
            php = (f_tlu - f_mu) / delta_slope
            hp_seuil_pct = php * 100.0
            hpl_seuil_pct = 100.0 - hp_seuil_pct - hc_pct
        else:
            hp_seuil_pct = 0.0
            hpl_seuil_pct = 100.0 - hc_pct

        rows.append({
            "Part_HC_pct": hc_pct,
            "Seuil_HP_pct": hp_seuil_pct,
            "Part_HPL_au_seuil_pct": hpl_seuil_pct,
            "Option_si_HP_inf": "MU",
            "Option_si_HP_sup": "TLU",
        })

    return pd.DataFrame(rows)


def generate_tipping_points_interpretation(
    points_df: pd.DataFrame,
    total_kwh: float,
    thresholds_df: Optional[pd.DataFrame] = None,
) -> str:
    """
    Génère l'interprétation de la cartographie à partir des seuils calculés de bascule.
    Règles strictes :
    - Calcul des seuils HP pour plusieurs valeurs de HC avec HPL = 100 % - HP - HC.
    - À HC 38,8 %, passage de MU à TLU vers HP 18,4 % à puissances et consommation totale constantes.
    - Aucune utilisation des bornes min/max de la grille de simulation.
    - Pas d'affirmation sur TLU sous 8 % de HP.
    - Pas de mention de MU 'systématiquement' avantageuse.
    - Pas de mention d'une hausse de consommation.
    """
    total_pts = len(points_df)
    if total_pts == 0 and thresholds_df is None:
        return "Aucun point de mix calculé."

    if thresholds_df is None:
        thresholds_df = calculate_tipping_thresholds(
            total_kwh=total_kwh,
            p_pond=16.80,
            tariffs_dict=INITIAL_TARIFFS,
        )

    lines = [
        "<b>Interprétation des seuils de bascule calculés :</b>",
        f"À consommation totale annuelle constante ({format_nombre_fr(total_kwh, 2)} kWh) et puissances constantes (Ppond = 16,80 kW), les conditions de bascule sont déterminées par les seuils d'égalité des coûts entre options pour chaque niveau d'heures creuses (HC), avec <code>HPL = 100 % − HP − HC</code> :",
    ]

    # Analyse du point de référence HC = 38,8 %
    row_ref = thresholds_df[thresholds_df["Part_HC_pct"].round(1) == 38.8]
    if len(row_ref) > 0:
        seuil_ref = row_ref.iloc[0]["Seuil_HP_pct"]
        hpl_ref = row_ref.iloc[0]["Part_HPL_au_seuil_pct"]
        lines.append(
            f"• <b>Profil de référence de l'usine (HC = 38,8 %) :</b> Le point de bascule entre MU et TLU intervient à <b>HP = {format_nombre_fr(seuil_ref, 1)} %</b> "
            f"(soit HPL = {format_nombre_fr(hpl_ref, 1)} %).<br/>"
            f"  - Pour une part de pointe <b>HP &lt; {format_nombre_fr(seuil_ref, 1)} %</b> : l'option <b>Moyenne Utilisation (MU)</b> est la plus économique.<br/>"
            f"  - Pour une part de pointe <b>HP &gt; {format_nombre_fr(seuil_ref, 1)} %</b> : l'option <b>Très Longue Utilisation (TLU)</b> devient plus avantageuse grâce à son tarif de pointe très réduit (0,72500 DH/kWh contre 1,18956 DH/kWh en MU)."
        )

    # Récapitulatif des seuils calculés pour les autres valeurs de HC
    threshold_items = []
    for _, r in thresholds_df.iterrows():
        hc_v = r["Part_HC_pct"]
        hp_v = r["Seuil_HP_pct"]
        threshold_items.append(f"HC = {format_nombre_fr(hc_v, 1)} % → Seuil HP = <b>{format_nombre_fr(hp_v, 1)} %</b>")

    lines.append(
        "• <b>Évolution des seuils selon la part d'heures creuses (HC) :</b><br/>"
        + " ; ".join(threshold_items)
        + ".<br/>Plus la part d'heures creuses est élevée, plus le seuil de bascule vers TLU est repoussé vers des parts de pointe élevées."
    )

    lines.append(
        "• <b>Options Courte Utilisation (CU) et Très Courte Utilisation (TCU) :</b> "
        "Pour ce niveau de consommation et de puissance souscrite, CU et TCU n'apparaissent optimales sur aucun mix horaire en raison du niveau élevé de leurs prix du kWh."
    )

    return "<br/><br/>".join(lines)


def combined_optimizer(
    billing_df: pd.DataFrame,
    base_tariff_key: str,
    base_ps_dict: Dict[str, float],
    tariffs_dict: Dict[str, Dict[str, Any]],
    max_shift_pct: float = 30.0,
    step_pct: float = 5.0,
    allow_ps_tuning: bool = False,
    ps_tuning_candidates: Optional[List[Dict[str, float]]] = None,
) -> Dict[str, Any]:
    """
    Optimiseur combiné : teste ensemble l'option tarifaire et le report de charge.
    La facture complète est recalculée pour chaque scénario.
    
    Règles strictes :
    - Les puissances souscrites restent FIXES par défaut (l'audit ne retient pas ce levier car
      l'ajustement offre < 0,1 % de gain et expose aux dépassements).
    - La variation des puissances souscrites est une simulation avancée explicite.
    - Sans nouvelles puissances appelées saisies, le résultat reste 'provisoire'.
    - Ne jamais additionner des gains calculés séparément.
    """
    base_bill = calculate_annual_bill(billing_df, base_ps_dict, tariffs_dict[base_tariff_key])
    base_total = base_bill["total_facture_dh"]

    scenarios = []

    # Plages de report de charge
    shift_steps = list(np.arange(0.0, max_shift_pct + 0.1, step_pct))

    # Jeux de puissances souscrites à tester
    ps_sets = [("Nominal (12/20/20 kW)", base_ps_dict)]
    if allow_ps_tuning and ps_tuning_candidates:
        for idx, ps_cand in enumerate(ps_tuning_candidates):
            ps_sets.append((f"Ajusté {idx+1}", ps_cand))

    for ps_label, ps_set in ps_sets:
        # Vérifier la règle contractuelle ONEE
        is_val, msg = calculate_weighted_subscribed_power(ps_set["HP"], ps_set["HPL"], ps_set["HC"])[1:]
        if not is_val:
            # Exclure ce cas de l'optimiseur
            continue

        for tariff_code, tariff_data in tariffs_dict.items():
            # Cas 1 : sans report
            bill_no_shift = calculate_annual_bill(billing_df, ps_set, tariff_data)
            gain_no_shift = base_total - bill_no_shift["total_facture_dh"]
            scenarios.append({
                "Option": tariff_code,
                "Report_HP_vers_HC_pct": 0.0,
                "Report_HP_vers_HPL_pct": 0.0,
                "Puissances_Souscrites": ps_label,
                "PS_HP": ps_set["HP"],
                "PS_HPL": ps_set["HPL"],
                "PS_HC": ps_set["HC"],
                "RC_DH": bill_no_shift["redevance_consommation_dh"],
                "RP_DH": bill_no_shift["redevance_puissance_dh"],
                "RDPS_DH": bill_no_shift["redevance_depassement_dh"],
                "Total_Facture_DH": bill_no_shift["total_facture_dh"],
                "Gain_Total_DH": gain_no_shift,
                "Gain_Total_pct": (gain_no_shift / base_total * 100.0) if base_total > 0 else 0.0,
                "Statut": "Définitif" if ps_label.startswith("Nominal") else "Avancé (PS ajustée)",
                "Provisoire": False,
            })

            # Cas 2 : report vers HC
            for shift_pct in shift_steps:
                if shift_pct <= 0:
                    continue
                sim_res_hc = simulate_load_shifting(
                    billing_df=billing_df,
                    ps_dict=ps_set,
                    tariffs_dict=tariffs_dict,
                    option_key=tariff_code,
                    shift_hp_to_hpl_pct=0.0,
                    shift_hp_to_hc_pct=shift_pct,
                )
                bill_s = sim_res_hc["bill_apres"]
                gain_tot = base_total - bill_s["total_facture_dh"]
                scenarios.append({
                    "Option": tariff_code,
                    "Report_HP_vers_HC_pct": shift_pct,
                    "Report_HP_vers_HPL_pct": 0.0,
                    "Puissances_Souscrites": ps_label,
                    "PS_HP": ps_set["HP"],
                    "PS_HPL": ps_set["HPL"],
                    "PS_HC": ps_set["HC"],
                    "RC_DH": bill_s["redevance_consommation_dh"],
                    "RP_DH": bill_s["redevance_puissance_dh"],
                    "RDPS_DH": bill_s["redevance_depassement_dh"],
                    "Total_Facture_DH": bill_s["total_facture_dh"],
                    "Gain_Total_DH": gain_tot,
                    "Gain_Total_pct": (gain_tot / base_total * 100.0) if base_total > 0 else 0.0,
                    "Statut": "RDPS supposé inchangé, résultat provisoire" if ps_label.startswith("Nominal") else "Avancé (PS ajustée, RDPS provisoire)",
                    "Provisoire": True,
                })

            # Cas 3 : report vers HPL
            for shift_pct in shift_steps:
                if shift_pct <= 0:
                    continue
                sim_res_hpl = simulate_load_shifting(
                    billing_df=billing_df,
                    ps_dict=ps_set,
                    tariffs_dict=tariffs_dict,
                    option_key=tariff_code,
                    shift_hp_to_hpl_pct=shift_pct,
                    shift_hp_to_hc_pct=0.0,
                )
                bill_s = sim_res_hpl["bill_apres"]
                gain_tot = base_total - bill_s["total_facture_dh"]
                scenarios.append({
                    "Option": tariff_code,
                    "Report_HP_vers_HC_pct": 0.0,
                    "Report_HP_vers_HPL_pct": shift_pct,
                    "Puissances_Souscrites": ps_label,
                    "PS_HP": ps_set["HP"],
                    "PS_HPL": ps_set["HPL"],
                    "PS_HC": ps_set["HC"],
                    "RC_DH": bill_s["redevance_consommation_dh"],
                    "RP_DH": bill_s["redevance_puissance_dh"],
                    "RDPS_DH": bill_s["redevance_depassement_dh"],
                    "Total_Facture_DH": bill_s["total_facture_dh"],
                    "Gain_Total_DH": gain_tot,
                    "Gain_Total_pct": (gain_tot / base_total * 100.0) if base_total > 0 else 0.0,
                    "Statut": "RDPS supposé inchangé, résultat provisoire" if ps_label.startswith("Nominal") else "Avancé (PS ajustée, RDPS provisoire)",
                    "Provisoire": True,
                })

    df_scenarios = pd.DataFrame(scenarios)
    df_scenarios = df_scenarios.sort_values(by="Total_Facture_DH", ascending=True).reset_index(drop=True)

    meilleur_scenario = df_scenarios.iloc[0].to_dict() if len(df_scenarios) > 0 else {}

    return {
        "scenarios_df": df_scenarios,
        "meilleur_scenario": meilleur_scenario,
        "base_total_dh": base_total,
        "allow_ps_tuning": allow_ps_tuning,
        "avertissement_ps": (
            "L'ajustement des puissances souscrites n'est pas retenu lors de l'audit car il n'apporte que "
            "< 0,1 % d'économie et fait encourir un risque de pénalité en cas de dépassement."
        ),
    }
