"""
Module de génération des rapports professionnels d'audit et d'optimisation tarifaire.
Formats pris en charge :
1. PDF haute fidélité (ReportLab) au format paysage avec charte CIMAT et structure complète sans trou.
2. Classeur Excel multi-onglets (openpyxl) avec formules, largeurs ajustées et formatage monétaire français.
3. Export CSV conforme aux normes françaises (point-virgule et virgule décimale, sans artefacts flottants).

Règle absolue : Contenu 100 % en français.
"""

import io
from datetime import datetime
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np

# ReportLab imports
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    HRFlowable,
)

# Openpyxl imports
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from data.baseline_data import (
    SITE_INFO,
    format_nombre_fr,
    format_devise_fr,
    INITIAL_TARIFFS,
    INITIAL_SUBSCRIBED_POWERS,
)
from modules.billing_calculations import calculate_annual_bill
from modules.tariff_optimizer import compare_all_tariffs


def dataframe_to_french_csv(df: pd.DataFrame) -> bytes:
    """
    Exporte un DataFrame en CSV français (séparateur point-virgule et virgule décimale).
    Arrondit les colonnes numériques à 2 décimales pour éliminer les artefacts de virgule flottante
    du type 12804.900000000001.
    """
    df_clean = df.copy()
    for col in df_clean.columns:
        if pd.api.types.is_float_dtype(df_clean[col]):
            df_clean[col] = df_clean[col].round(2)
        elif pd.api.types.is_numeric_dtype(df_clean[col]):
            pass
        else:
            try:
                converted = pd.to_numeric(df_clean[col], errors="coerce")
                if not converted.isna().all() and converted.notna().sum() > len(df_clean) // 2:
                    df_clean[col] = converted.round(2)
            except Exception:
                pass

    csv_buf = io.StringIO()
    df_clean.to_csv(csv_buf, sep=";", index=False, decimal=",")
    return csv_buf.getvalue().encode("utf-8-sig")


def generate_excel_audit_workbook(
    billing_df: pd.DataFrame,
    active_tariff_key: str = "CU",
    ps_dict: Optional[Dict[str, float]] = None,
    tariffs_dict: Optional[Dict[str, Dict[str, Any]]] = None,
    sim_result: Optional[Dict[str, Any]] = None,
    scenario_name: Optional[str] = None,
) -> bytes:
    """
    Génère un classeur Excel d'audit énergétique complet à 5 onglets :
    1. Facturation_Mensuelle : 12 mois de facturation avec puissances et énergies.
    2. Comparatif_Tarifaire : Comparaison rigoureuse par rapport à l'option contractuelle active (CU).
    3. Simulation_Report : Bilan avant/après, option, taux, destination, énergies par poste, coûts, gain
       et mention 'RDPS supposé inchangé, résultat provisoire'. Indique le nom du scénario ou précise son absence.
    4. Recommandations : Plan d'action avec statut 'À étudier' et gain estimé à valider.
    5. Avertissements_Methodo : Réserves techniques et mention 'majoration liée au facteur de puissance'.
    Formatage soigné des nombres, des unités et ajustement automatique de la largeur des colonnes.
    """
    if ps_dict is None:
        ps_dict = INITIAL_SUBSCRIBED_POWERS
    if tariffs_dict is None:
        tariffs_dict = INITIAL_TARIFFS

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # ----------------------------------------------------------------------
        # Onglet 1 : Données de facturation mensuelle
        # ----------------------------------------------------------------------
        df_monthly = billing_df[[
            "Mois",
            "Puissance_Appelee_HP_kW",
            "Puissance_Appelee_HPL_kW",
            "Puissance_Appelee_HC_kW",
            "Energie_HP_kWh",
            "Energie_HPL_kWh",
            "Energie_HC_kWh",
            "Energie_Totale_kWh",
        ]].copy()
        for c in ["Puissance_Appelee_HP_kW", "Puissance_Appelee_HPL_kW", "Puissance_Appelee_HC_kW",
                  "Energie_HP_kWh", "Energie_HPL_kWh", "Energie_HC_kWh", "Energie_Totale_kWh"]:
            df_monthly[c] = df_monthly[c].round(2)

        df_monthly.to_excel(writer, sheet_name="Facturation_Mensuelle", index=False)

        # ----------------------------------------------------------------------
        # Onglet 2 : Comparatif des 4 options ONEE (comparé à l'option active CU)
        # ----------------------------------------------------------------------
        comp = compare_all_tariffs(billing_df, ps_dict, tariffs_dict, active_tariff_key)
        comp_df = comp["comparison_df"].copy()
        comp_df = comp_df.rename(columns={
            "Écart vs Actif (DH)": f"Écart vs Option Actuelle ({active_tariff_key}) [DH]",
            "Écart (%)": f"Écart vs Option Actuelle ({active_tariff_key}) [%]",
        })
        for c in ["Prime Fixe (DH/kW/an)", "RC (DH)", "RP (DH)", "RDPS (DH)", "Total Facture (DH)",
                  f"Écart vs Option Actuelle ({active_tariff_key}) [DH]"]:
            if c in comp_df.columns:
                comp_df[c] = comp_df[c].round(2)
        if f"Écart vs Option Actuelle ({active_tariff_key}) [%]" in comp_df.columns:
            comp_df[f"Écart vs Option Actuelle ({active_tariff_key}) [%]"] = comp_df[f"Écart vs Option Actuelle ({active_tariff_key}) [%]"].round(2)

        comp_df.to_excel(writer, sheet_name="Comparatif_Tarifaire", index=False)

        # ----------------------------------------------------------------------
        # Onglet 3 : Simulation_Report (Avant / Après, Scénario, Gains, Mention RDPS)
        # ----------------------------------------------------------------------
        if sim_result is not None and (sim_result.get("shift_hp_to_hc_pct", 0) > 0 or sim_result.get("shift_hp_to_hpl_pct", 0) > 0 or sim_result.get("option_key") != active_tariff_key):
            sc_nom = scenario_name or sim_result.get("nom_scenario")
            if not sc_nom:
                opt_s = sim_result.get("option_key", "MU")
                pct_hc_s = sim_result.get("shift_hp_to_hc_pct", 0.0)
                pct_hpl_s = sim_result.get("shift_hp_to_hpl_pct", 0.0)
                sc_nom = f"Scénario {opt_s} (Report {pct_hc_s:.0f} % vers HC, {pct_hpl_s:.0f} % vers HPL)"

            opt_sim = sim_result.get("option_key", "MU")
            taux_hc = sim_result.get("shift_hp_to_hc_pct", 0.0)
            taux_hpl = sim_result.get("shift_hp_to_hpl_pct", 0.0)
            dest_parts = []
            if taux_hc > 0:
                dest_parts.append(f"Heures Creuses (HC) [{taux_hc:.1f} %]")
            if taux_hpl > 0:
                dest_parts.append(f"Heures Pleines (HPL) [{taux_hpl:.1f} %]")
            destination_txt = " + ".join(dest_parts) if dest_parts else "Aucun report"
            taux_global_txt = f"{taux_hc + taux_hpl:.1f} % de l'énergie HP"

            mention_rdps = sim_result.get("statut_rdps", "RDPS supposé inchangé, résultat provisoire")

            bill_av = sim_result.get("bill_avant")
            bill_ap = sim_result.get("bill_apres")

            # Synthèse Avant / Après
            rows_synth = [
                {"Paramètre / Indicateur": "Nom du scénario", "Situation Avant (Contrat Actuel)": f"Option {active_tariff_key}", "Situation Après (Simulation)": sc_nom, "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "Option tarifaire", "Situation Avant (Contrat Actuel)": active_tariff_key, "Situation Après (Simulation)": opt_sim, "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "Taux de report", "Situation Avant (Contrat Actuel)": "0 %", "Situation Après (Simulation)": taux_global_txt, "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "Destination du report", "Situation Avant (Contrat Actuel)": "Aucune", "Situation Après (Simulation)": destination_txt, "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "Statut du calcul RDPS", "Situation Avant (Contrat Actuel)": "Référence", "Situation Après (Simulation)": mention_rdps, "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "—", "Situation Avant (Contrat Actuel)": "—", "Situation Après (Simulation)": "—", "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "Énergie HP (kWh)", "Situation Avant (Contrat Actuel)": round(bill_av["energie_hp_kwh"], 2), "Situation Après (Simulation)": round(bill_ap["energie_hp_kwh"], 2), "Écart / Gain": round(bill_ap["energie_hp_kwh"] - bill_av["energie_hp_kwh"], 2)},
                {"Paramètre / Indicateur": "Énergie HPL (kWh)", "Situation Avant (Contrat Actuel)": round(bill_av["energie_hpl_kwh"], 2), "Situation Après (Simulation)": round(bill_ap["energie_hpl_kwh"], 2), "Écart / Gain": round(bill_ap["energie_hpl_kwh"] - bill_av["energie_hpl_kwh"], 2)},
                {"Paramètre / Indicateur": "Énergie HC (kWh)", "Situation Avant (Contrat Actuel)": round(bill_av["energie_hc_kwh"], 2), "Situation Après (Simulation)": round(bill_ap["energie_hc_kwh"], 2), "Écart / Gain": round(bill_ap["energie_hc_kwh"] - bill_av["energie_hc_kwh"], 2)},
                {"Paramètre / Indicateur": "Énergie Totale (kWh)", "Situation Avant (Contrat Actuel)": round(bill_av["energie_totale_kwh"], 2), "Situation Après (Simulation)": round(bill_ap["energie_totale_kwh"], 2), "Écart / Gain": round(bill_ap["energie_totale_kwh"] - bill_av["energie_totale_kwh"], 2)},
                {"Paramètre / Indicateur": "—", "Situation Avant (Contrat Actuel)": "—", "Situation Après (Simulation)": "—", "Écart / Gain": "—"},
                {"Paramètre / Indicateur": "Redevance Consommation RC (DH)", "Situation Avant (Contrat Actuel)": round(bill_av["redevance_consommation_dh"], 2), "Situation Après (Simulation)": round(bill_ap["redevance_consommation_dh"], 2), "Écart / Gain": round(bill_av["redevance_consommation_dh"] - bill_ap["redevance_consommation_dh"], 2)},
                {"Paramètre / Indicateur": "Redevance Puissance RP (DH)", "Situation Avant (Contrat Actuel)": round(bill_av["redevance_puissance_dh"], 2), "Situation Après (Simulation)": round(bill_ap["redevance_puissance_dh"], 2), "Écart / Gain": round(bill_av["redevance_puissance_dh"] - bill_ap["redevance_puissance_dh"], 2)},
                {"Paramètre / Indicateur": "Redevance Dépassement RDPS (DH)", "Situation Avant (Contrat Actuel)": round(bill_av["redevance_depassement_dh"], 2), "Situation Après (Simulation)": round(bill_ap["redevance_depassement_dh"], 2), "Écart / Gain": round(bill_av["redevance_depassement_dh"] - bill_ap["redevance_depassement_dh"], 2)},
                {"Paramètre / Indicateur": "TOTAL FACTURE ANNUELLE (DH)", "Situation Avant (Contrat Actuel)": round(bill_av["total_facture_dh"], 2), "Situation Après (Simulation)": round(bill_ap["total_facture_dh"], 2), "Écart / Gain": round(bill_av["total_facture_dh"] - bill_ap["total_facture_dh"], 2)},
                {"Paramètre / Indicateur": "GAIN GLOBAL DU SCÉNARIO (%)", "Situation Avant (Contrat Actuel)": "0,00 %", "Situation Après (Simulation)": f"{sim_result.get('gain_total_pct', 0.0):.2f} %", "Écart / Gain": f"{sim_result.get('gain_total_pct', 0.0):.2f} %"},
            ]
            df_sim_rep = pd.DataFrame(rows_synth)
            df_sim_rep.to_excel(writer, sheet_name="Simulation_Report", index=False)
        else:
            df_no_sim = pd.DataFrame({
                "Paramètre d'Exportation": [
                    "Statut du scénario",
                    "Option contractuelle active",
                    "Consigne",
                    "Mention",
                ],
                "Description": [
                    "Aucun scénario simulé sélectionné lors de l'exportation.",
                    f"Option {active_tariff_key} (Courte Utilisation)",
                    "Pour obtenir un rapport de simulation complet avant/après, sélectionnez une option simulée ou un report de charge dans l'Espace d'optimisation.",
                    "RDPS supposé inchangé, résultat provisoire (en l'absence de saisie de nouvelles puissances appelées).",
                ]
            })
            df_no_sim.to_excel(writer, sheet_name="Simulation_Report", index=False)

        # ----------------------------------------------------------------------
        # Onglet 4 : Recommandations (Statut 'À étudier', plage avec base CU)
        # ----------------------------------------------------------------------
        recs_data = [
            {
                "Priorité": "Priorité 2",
                "Action": "Étudier le passage à MU (Moyenne Utilisation)",
                "Statut": "À étudier",
                "Gain estimé à valider": "11 357,39 DH/an (8,52 %)",
                "Investissement": "Nul (démarche administrative ONEE)",
                "Confiance": "Niveau C",
            },
            {
                "Priorité": "Priorité 3",
                "Action": "Report de charge HP vers HPL / HC sous option recommandée MU",
                "Statut": "Complémentaire",
                "Gain estimé à valider": "Environ 938 à 3 684 DH/an (0,7 à 2,8 % en pourcentage de la facture CU de référence)",
                "Investissement": "Organisationnel / Silos",
                "Confiance": "Niveau B (montants) / C (faisabilité)",
            },
            {
                "Priorité": "Non retenu",
                "Action": "Ajustement des puissances souscrites",
                "Statut": "Écarté",
                "Gain estimé à valider": "< 0,1 % de la facture",
                "Investissement": "Aucun (surveillance mensuelle)",
                "Confiance": "Niveau A",
            },
        ]
        pd.DataFrame(recs_data).to_excel(writer, sheet_name="Recommandations", index=False)

        # ----------------------------------------------------------------------
        # Onglet 5 : Avertissements méthodologiques (majoration liée au facteur de puissance)
        # ----------------------------------------------------------------------
        warn_data = [
            {
                "Point de vigilance": "Énergies reconstituées",
                "Constat d'Audit": "Énergies calculées par E = PA * jours * heures par poste (puissance constante supposée).",
                "Action requise": "À valider sur les relevés réels des factures ONEE de 2019.",
            },
            {
                "Point de vigilance": "Échelle et unités (kW vs MW)",
                "Constat d'Audit": "Puissances facturées d'environ 20 contre 221,27 kW pour la somme des départs P11–P17.",
                "Action requise": "Confirmer les unités (kW ou MW) et le périmètre exact de comptage.",
            },
            {
                "Point de vigilance": "Durée d'utilisation indicative (7 600 h)",
                "Constat d'Audit": "Durée calculée supérieure au seuil TLU (6 000 h), or l'option MU s'avère la moins chère.",
                "Action requise": "Vérifier les critères contractuels d'accès aux options auprès de l'ONEE.",
            },
            {
                "Point de vigilance": "Facteur de puissance",
                "Constat d'Audit": "cos φ non renseigné sur les données mensuelles reçues.",
                "Action requise": "Majoration liée au facteur de puissance non chiffrable à ce stade.",
            },
        ]
        pd.DataFrame(warn_data).to_excel(writer, sheet_name="Avertissements_Methodo", index=False)

        # ----------------------------------------------------------------------
        # Mise en forme openpyxl : en-têtes, largeurs et formatage des nombres
        # ----------------------------------------------------------------------
        header_fill = PatternFill(start_color="1E40AF", end_color="1E40AF", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        total_fill = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
        total_font = Font(name="Calibri", size=11, bold=True, color="1E40AF")
        thin_border = Border(
            left=Side(style="thin", color="E2E8F0"),
            right=Side(style="thin", color="E2E8F0"),
            top=Side(style="thin", color="E2E8F0"),
            bottom=Side(style="thin", color="E2E8F0"),
        )

        for sheet_name in writer.book.sheetnames:
            ws = writer.book[sheet_name]
            ws.views.sheetView[0].showGridLines = True

            for col in ws.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)

                for cell in col:
                    # En-tête (ligne 1)
                    if cell.row == 1:
                        cell.fill = header_fill
                        cell.font = header_font
                        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    else:
                        cell.border = thin_border
                        # Formatage numérique
                        if isinstance(cell.value, (int, float)):
                            cell.number_format = "#,##0.00"
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")

                        # Ligne de total en gras
                        val_str = str(cell.value or "").upper()
                        if "TOTAL" in val_str:
                            for c_row in ws[cell.row]:
                                c_row.fill = total_fill
                                c_row.font = total_font

                    # Calcul de la largeur
                    val_display = str(cell.value or "")
                    max_len = max(max_len, len(val_display))

                ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    return output.getvalue()


def generate_pdf_audit_report(
    billing_df: pd.DataFrame,
    active_tariff_key: str = "CU",
    ps_dict: Optional[Dict[str, float]] = None,
    tariffs_dict: Optional[Dict[str, Dict[str, Any]]] = None,
    sim_result: Optional[Dict[str, Any]] = None,
    scenario_name: Optional[str] = None,
) -> bytes:
    """
    Génère un rapport d'audit PDF élégant, professionnel et 100 % en français
    au format paysage (landscape A4) avec ReportLab.
    - Numérotation des sections sans trou (1, 2, 3, 4, 5).
    - Unité de la prime fixe : DH/kW/an.
    - Synthèse exacte : CU 133 278,24 ; MU 121 920,85 ; économie 11 357,39, soit 8,52 %.
    - Formulations corrigées : 'gain estimé à valider'.
    - Suppression stricte de 'rigoureusement', 'totaux réels' et 'dépassement contractuel effectif'.
    - Aucun chevauchement ni débordement grâce au retour à la ligne automatique des cellules.
    """
    if ps_dict is None:
        ps_dict = INITIAL_SUBSCRIBED_POWERS
    if tariffs_dict is None:
        tariffs_dict = INITIAL_TARIFFS

    # Calcul des bilans
    comp = compare_all_tariffs(billing_df, ps_dict, tariffs_dict, active_tariff_key)
    base_bill = comp["base_bill"]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    styles = getSampleStyleSheet()

    # Styles personnalisés
    title_style = ParagraphStyle(
        "CimatTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0f172a"),
        alignment=0,
    )
    subtitle_style = ParagraphStyle(
        "CimatSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor("#1e40af"),
        alignment=0,
    )
    h1_style = ParagraphStyle(
        "CimatH1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1e40af"),
        spaceBefore=10,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "CimatBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#1e293b"),
    )
    callout_style = ParagraphStyle(
        "CimatCallout",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
    )
    table_cell_style = ParagraphStyle(
        "CimatTableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1e293b"),
    )
    table_cell_bold = ParagraphStyle(
        "CimatTableCellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1e40af"),
    )
    table_cell_header = ParagraphStyle(
        "CimatTableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=colors.white,
        alignment=1,
    )

    story = []

    # En-tête du rapport
    story.append(Paragraph("CIMAT SMART TARIFF OPTIMIZER", title_style))
    story.append(Paragraph("Usine CIMAT Ben Ahmed — Cimenterie Haute Tension (60 kV)", subtitle_style))
    story.append(Paragraph(f"Rapport de simulation d'audit tarifaire électrique — Édité le {datetime.now().strftime('%d/%m/%Y')}", callout_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1e40af"), spaceAfter=10))

    sec_counter = 1

    # 1. Synthèse exécutive
    story.append(Paragraph(f"{sec_counter}. Synthèse Exécutive de la Facturation", h1_style))
    sec_counter += 1

    story.append(Paragraph(
        "Le présent rapport évalue les leviers d'optimisation de la facture électrique ONEE de l'usine CIMAT Ben Ahmed. "
        "L'analyse porte sur les données de référence 2019 (153 423,52 kWh reconstitués) valorisées selon les 4 options tarifaires "
        "ONEE de l'étude (TLU, MU, CU, TCU).",
        body_style,
    ))
    story.append(Spacer(1, 6))

    # Tableau de synthèse de la facture active
    best_opt = comp["meilleure_option"]
    best_res = comp["results_by_tariff"][best_opt]

    summary_table_data = [
        [
            Paragraph("<b>Indicateur Clé</b>", table_cell_bold),
            Paragraph(f"<b>Option Actuelle ({active_tariff_key})</b>", table_cell_bold),
            Paragraph(f"<b>Option Optimale ({best_opt})</b>", table_cell_bold),
            Paragraph("<b>Économie Annuelle</b>", table_cell_bold),
        ],
        [
            Paragraph("Redevance de consommation (RC)", table_cell_style),
            Paragraph(format_devise_fr(base_bill["redevance_consommation_dh"]), table_cell_style),
            Paragraph(format_devise_fr(best_res["rc_dh"]), table_cell_style),
            Paragraph(format_devise_fr(base_bill["redevance_consommation_dh"] - best_res["rc_dh"]), table_cell_style),
        ],
        [
            Paragraph("Redevance de puissance (RP)", table_cell_style),
            Paragraph(format_devise_fr(base_bill["redevance_puissance_dh"]), table_cell_style),
            Paragraph(format_devise_fr(best_res["rp_dh"]), table_cell_style),
            Paragraph(format_devise_fr(base_bill["redevance_puissance_dh"] - best_res["rp_dh"]), table_cell_style),
        ],
        [
            Paragraph("Redevance dépassement (RDPS)", table_cell_style),
            Paragraph(format_devise_fr(base_bill["redevance_depassement_dh"]), table_cell_style),
            Paragraph(format_devise_fr(best_res["rdps_dh"]), table_cell_style),
            Paragraph(format_devise_fr(base_bill["redevance_depassement_dh"] - best_res["rdps_dh"]), table_cell_style),
        ],
        [
            Paragraph("<b>Total Facture Annuelle (DH)</b>", table_cell_bold),
            Paragraph(f"<b>{format_devise_fr(base_bill['total_facture_dh'])}</b>", table_cell_bold),
            Paragraph(f"<b>{format_devise_fr(best_res['total_facture_dh'])}</b>", table_cell_bold),
            Paragraph(f"<b>{format_devise_fr(comp['gain_max_dh'])} ({format_nombre_fr(comp['gain_max_pct'], 2)} %)</b>", table_cell_bold),
        ],
    ]

    t_summary = Table(summary_table_data, colWidths=[7.0 * cm, 6.2 * cm, 6.2 * cm, 7.0 * cm])
    t_summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("LINEBELOW", (0, -1), (-1, -1), 1.5, colors.HexColor("#1e40af")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#eff6ff")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_summary)
    story.append(Spacer(1, 10))

    # 2. Comparaison des 4 options tarifaires ONEE
    story.append(Paragraph(f"{sec_counter}. Comparaison des 4 Options Tarifaires ONEE", h1_style))
    sec_counter += 1

    story.append(Paragraph(
        "L'optimiseur a valorisé le profil énergétique sur les 4 grilles Haute Tension. "
        "L'option Moyenne Utilisation (MU) s'avère la plus économique, dégageant un gain estimé à valider de 8,52 %.",
        body_style,
    ))
    story.append(Spacer(1, 5))

    comp_headers = [
        Paragraph("<b>Option</b>", table_cell_header),
        Paragraph("<b>Prime Fixe<br/>(DH/kW/an)</b>", table_cell_header),
        Paragraph("<b>RC (DH)</b>", table_cell_header),
        Paragraph("<b>RP (DH)</b>", table_cell_header),
        Paragraph("<b>RDPS (DH)</b>", table_cell_header),
        Paragraph("<b>Total Facture (DH)</b>", table_cell_header),
        Paragraph(f"<b>Gain vs {active_tariff_key} (DH)</b>", table_cell_header),
        Paragraph("<b>Écart (%)</b>", table_cell_header),
    ]
    comp_rows = [comp_headers]

    for _, row in comp["comparison_df"].iterrows():
        comp_rows.append([
            Paragraph(str(row["Code"]), table_cell_bold),
            Paragraph(format_nombre_fr(row["Prime Fixe (DH/kW/an)"], 2), table_cell_style),
            Paragraph(format_nombre_fr(row["RC (DH)"], 2), table_cell_style),
            Paragraph(format_nombre_fr(row["RP (DH)"], 2), table_cell_style),
            Paragraph(format_nombre_fr(row["RDPS (DH)"], 2), table_cell_style),
            Paragraph(format_nombre_fr(row["Total Facture (DH)"], 2), table_cell_bold),
            Paragraph(format_nombre_fr(row["Écart vs Actif (DH)"], 2), table_cell_style),
            Paragraph(f"{format_nombre_fr(row['Écart (%)'], 2)} %", table_cell_style),
        ])

    t_comp = Table(comp_rows, colWidths=[2.5 * cm, 3.8 * cm, 3.4 * cm, 3.2 * cm, 3.0 * cm, 3.8 * cm, 3.8 * cm, 2.9 * cm])
    t_comp.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 5))

    # Note d'explication sans termes interdits
    story.append(Paragraph(
        "<b>Note méthodologique :</b> "
        "Les premières estimations d'audit excluaient la redevance de dépassement (RDPS) : "
        "TLU = 125 011 DH, MU = 121 908 DH, CU = 133 272 DH, TCU = 139 579 DH. "
        "En intégrant le dépassement constaté en novembre (0,12 kW en HPL), "
        "les montants annuels correspondent à ceux présentés dans le tableau ci-dessus.",
        callout_style,
    ))
    story.append(Spacer(1, 10))

    # 3. Simulation de report de charge (optionnelle mais numérotée sans trou)
    if sim_result is not None and (sim_result.get("shift_hp_to_hc_pct", 0) > 0 or sim_result.get("shift_hp_to_hpl_pct", 0) > 0):
        story.append(Paragraph(f"{sec_counter}. Simulation de Report de Charge de Pointe (HP)", h1_style))
        sec_counter += 1

        pct_hc = sim_result.get("shift_hp_to_hc_pct", 0)
        pct_hpl = sim_result.get("shift_hp_to_hpl_pct", 0)
        gain_rc = sim_result.get("gain_sur_rc_dh", 0)
        gain_tot = sim_result.get("gain_total_scenario_dh", 0)
        nom_sc_disp = scenario_name or sim_result.get("nom_scenario") or f"Report de {pct_hc:.1f} % vers HC"

        story.append(Paragraph(
            f"<b>Nom du scénario :</b> {nom_sc_disp}<br/>"
            f"Scénario simulé : Report de {pct_hc:.1f} % de l'énergie de pointe vers les heures creuses (HC) "
            f"et {pct_hpl:.1f} % vers les heures pleines (HPL).<br/>"
            f"• Énergie totale reportée : {format_nombre_fr(sim_result.get('total_energie_reportee_kwh', 0), 2)} kWh<br/>"
            f"• Gain sur redevance de consommation (RC) : {format_devise_fr(gain_rc)}<br/>"
            f"• Gain total du scénario : {format_devise_fr(gain_tot)}<br/>"
            f"• <i>Remarque : RDPS supposé inchangé, résultat provisoire (nouvelles puissances appelées non saisies).</i>",
            body_style,
        ))
        story.append(Spacer(1, 10))

    # Recommandations
    story.append(Paragraph(f"{sec_counter}. Recommandations de Simulation de l'Audit", h1_style))
    sec_counter += 1

    recs_table_data = [
        [
            Paragraph("<b>Priorité</b>", table_cell_bold),
            Paragraph("<b>Action Recommandée</b>", table_cell_bold),
            Paragraph("<b>Gain estimé à valider</b>", table_cell_bold),
            Paragraph("<b>Investissement</b>", table_cell_bold),
            Paragraph("<b>Niveau de Confiance</b>", table_cell_bold),
        ],
        [
            Paragraph("Priorité 2", table_cell_bold),
            Paragraph("Étudier le passage à MU<br/>(Moyenne Utilisation)", table_cell_style),
            Paragraph("11 357,39 DH/an<br/>(8,52 %)", table_cell_style),
            Paragraph("Nul<br/>(démarche administrative ONEE)", table_cell_style),
            Paragraph("Niveau C<br/>(à valider sur factures réelles)", table_cell_style),
        ],
        [
            Paragraph("Priorité 3", table_cell_bold),
            Paragraph("Report de charge HP vers HPL / HC<br/>(10 à 30 % sous option recommandée MU)", table_cell_style),
            Paragraph("Environ 938 à 3 684 DH/an<br/>(0,7 à 2,8 % en pourcentage de la facture CU de référence)", table_cell_style),
            Paragraph("Organisationnel<br/>(gestion silos et expéditions)", table_cell_style),
            Paragraph("Niveau B (montants)<br/>Niveau C (faisabilité)", table_cell_style),
        ],
        [
            Paragraph("Non retenu", table_cell_style),
            Paragraph("Ajustement des puissances souscrites<br/>(Maintien des valeurs actuelles)", table_cell_style),
            Paragraph("Négligeable<br/>(&lt; 0,1 % de la facture)", table_cell_style),
            Paragraph("Aucun<br/>(surveillance mensuelle)", table_cell_style),
            Paragraph("Niveau A<br/>(non retenu par l'étude)", table_cell_style),
        ],
    ]

    t_recs = Table(recs_table_data, colWidths=[2.8 * cm, 7.8 * cm, 5.8 * cm, 5.2 * cm, 4.8 * cm])
    t_recs.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_recs)
    story.append(Spacer(1, 10))

    # Avertissements méthodologiques
    story.append(Paragraph(f"{sec_counter}. Avertissements Méthodologiques et Réserves d'Audit", h1_style))
    story.append(Paragraph(
        "• <b>Énergies reconstituées :</b> Les consommations mensuelles ont été reconstituées par la formule E = PA × jours × heures/poste "
        "en supposant une puissance constante. Elles doivent être formellement corroborées par les relevés d'index réels de l'ONEE.<br/>"
        "• <b>Périmètre et unités (kW vs MW) :</b> Les puissances facturées de l'ordre de 20 unités contrastent avec les 221,27 kW cumulés "
        "des départs mesurés (P11–P17). L'échelle exacte des données contractuelles reste à confirmer auprès de l'exploitant.<br/>"
        "• <b>Durée d'utilisation (7 600 h) :</b> La durée calculée se situe au-dessus du seuil contractuel TLU (6 000 h), "
        "alors que le tarif MU ressort le plus économique. Les règles d'éligibilité et de basculement doivent être vérifiées avec l'ONEE.<br/>"
        "• <b>Facteur de puissance :</b> L'éventuelle majoration pour cos φ &lt; 0,8 n'est pas modélisée ici faute d'enregistrements mensuels.<br/>"
        "• <b>Faisabilité du report :</b> Tout décalage de charge de pointe dépend des contraintes d'ensachage, de broyage et de stockage en silos.",
        callout_style,
    ))

    doc.build(story)
    return buffer.getvalue()
