"""
================================================================================
CIMAT SMART TARIFF OPTIMIZER
Plateforme Industrielle d'Optimisation de la Facturation Électrique ONEE (Haute Tension 60 kV)
Usine CIMAT Ben Ahmed — Groupe Ciments de l'Atlas (Settat, Maroc)
Design : Verre et Blanc avec Bleu Discret (Glassmorphism & Crisp White)
================================================================================
"""

import io
import json
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

# Configuration de la page Streamlit
st.set_page_config(
    page_title="CIMAT SMART TARIFF OPTIMIZER",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Import des référentiels et chargeurs de données
from data.baseline_data import (
    SITE_INFO,
    INITIAL_TARIFFS,
    INITIAL_SUBSCRIBED_POWERS,
    get_initial_billing_data,
    get_initial_tariffs,
    get_initial_subscribed_powers,
    load_active_billing_data,
    save_active_billing_data,
    reset_active_billing_data,
    load_active_tariffs,
    save_active_tariffs,
    reset_active_tariffs,
    load_active_settings,
    save_active_settings,
    reset_active_settings,
    load_saved_scenarios,
    save_scenario,
    delete_scenario,
    clear_all_scenarios,
    format_nombre_fr,
    format_devise_fr,
    parse_nombre_fr,
)
from modules.billing_calculations import (
    calculate_annual_bill,
    calculate_weighted_subscribed_power,
    calculate_power_charge,
    calculate_monthly_overrun_charge,
    reconstitute_energies_from_powers,
    validate_cu_benchmark,
)
from modules.tariff_optimizer import (
    compare_all_tariffs,
    simulate_load_shifting,
    calculate_tipping_points,
    combined_optimizer,
)
from modules.confidence_manager import (
    load_confidence_state,
    save_confidence_state,
    update_action_confidence,
    check_and_invalidate_on_data_change,
)
from modules.data_validation import (
    validate_billing_dataframe,
    parse_uploaded_file,
    generate_template_csv,
    generate_template_excel,
)
from modules.theme_helper import (
    apply_glassmorphism_theme,
    get_plotly_layout,
    plot_waterfall_savings,
    plot_scenario_waterfall,
    plot_radar_tariff_comparison,
    plot_double_donut_energy_vs_cost,
    plot_monthly_stacked_billing_breakdown,
    plot_called_powers_timeline,
    plot_load_factor_gauge,
    render_light_html_table,
    COLOR_HP,
    COLOR_HPL,
    COLOR_HC,
    COLOR_BLUE,
    COLOR_BLUE_DARK,
    COLOR_TARIFF_MU,
    COLOR_TARIFF_TLU,
    COLOR_TARIFF_CU,
    COLOR_TARIFF_TCU,
)
from modules.report_generator import (
    generate_pdf_audit_report,
    generate_excel_audit_workbook,
    dataframe_to_french_csv,
)

# Application du thème en verre et blanc avec bleu discret
apply_glassmorphism_theme()

# Initialisation du Session State
if "billing_data" not in st.session_state:
    st.session_state.billing_data = load_active_billing_data()

if "tariffs" not in st.session_state:
    st.session_state.tariffs = load_active_tariffs()

if "settings" not in st.session_state:
    st.session_state.settings = load_active_settings()

if "option_simulee" not in st.session_state:
    st.session_state.option_simulee = st.session_state.settings.get("option_actuelle", "CU")

if "shift_hp_to_hc" not in st.session_state:
    st.session_state.shift_hp_to_hc = 0.0

if "shift_hp_to_hpl" not in st.session_state:
    st.session_state.shift_hp_to_hpl = 0.0

if "new_called_powers" not in st.session_state:
    st.session_state.new_called_powers = None

if "simulation_result" not in st.session_state:
    st.session_state.simulation_result = None

if "economic_results_generated" not in st.session_state:
    st.session_state.economic_results_generated = True

if "generation_timestamp" not in st.session_state:
    st.session_state.generation_timestamp = "Initialisé"

def get_current_ps_dict():
    """Retourne un dictionnaire standardisé des puissances souscrites courantes."""
    s = st.session_state.settings
    return {
        "HP": float(s.get("HP", s.get("puissance_souscrite_hp_kw", 12.0))),
        "HPL": float(s.get("HPL", s.get("puissance_souscrite_hpl_kw", 20.0))),
        "HC": float(s.get("HC", s.get("puissance_souscrite_hc_kw", 20.0))),
    }

# Vérification d'invalidation automatique de la confiance en cas de changement de données
check_and_invalidate_on_data_change(st.session_state.billing_data)

# Barre latérale : Navigation et Résumé du site en Verre et Bleu discret
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 12px 0 16px 0; border-bottom: 2px solid rgba(226, 232, 240, 0.9); margin-bottom: 16px;">
        <h2 style="color: #1e40af; margin-bottom: 2px; font-size: 1.35rem; font-weight: 800; letter-spacing: -0.3px;">CIMAT BEN AHMED</h2>
        <span style="font-size: 0.80rem; font-weight: 700; color: #2563eb; letter-spacing: 0.8px;">SMART TARIFF OPTIMIZER</span>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigation",
        [
            "Accueil",
            "Espace d'optimisation",
            "Analyse de la facture",
            "Comparaison tarifaire",
            "Points de bascule",
            "Recommandations",
            "Rapports (PDF, Excel, CSV)",
        ],
        index=1,  # Par défaut sur Espace d'optimisation
    )

    st.markdown("<br/>", unsafe_allow_html=True)

    active_opt_sidebar = st.session_state.settings.get("option_actuelle", "CU")
    active_tariff_sidebar = st.session_state.tariffs.get(active_opt_sidebar, {}).get("nom", active_opt_sidebar).split(" (")[0]
    current_ps_sidebar = get_current_ps_dict()
    p_pond_sidebar, _, _ = calculate_weighted_subscribed_power(
        current_ps_sidebar["HP"], current_ps_sidebar["HPL"], current_ps_sidebar["HC"]
    )

    # Informations clés du site (Style Verre et Bleu)
    st.markdown(f"""
    <div class="glass-card" style="padding: 14px 16px; margin-bottom: 14px; border-left: 4px solid #2563eb;">
        <div style="font-size: 0.78rem; font-weight: 800; color: #1e40af; text-transform: uppercase;">Réseau & Contrat</div>
        <div style="font-size: 0.95rem; font-weight: 800; color: #0f172a; margin-top: 2px;">ONEE Haute Tension (60 kV)</div>
        <div style="font-size: 0.82rem; color: #334155; margin-top: 6px; line-height: 1.45;">
            <b>Site :</b> Cimenterie Ben Ahmed<br/>
            <b>Option active :</b> {active_tariff_sidebar} ({active_opt_sidebar})<br/>
            <b>Puissances souscrites :</b><br/>
            HP {current_ps_sidebar['HP']:.0f} kW | HPL {current_ps_sidebar['HPL']:.0f} kW | HC {current_ps_sidebar['HC']:.0f} kW<br/>
            <b>Ppond :</b> {p_pond_sidebar:.2f} kW
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Références d'audit
    st.markdown("""
    <div style="background: rgba(241, 245, 249, 0.85); border: 1px solid rgba(226, 232, 240, 0.9); border-radius: 10px; padding: 12px; font-size: 0.8rem; color: #1e293b;">
        <b>Référence d'audit :</b><br/>
        Campagne de mesures et facturation 2019<br/>
        <i>Haute Tension 60 kV — Audit énergétique</i>
    </div>
    """, unsafe_allow_html=True)

# ==============================================================================
# PAGE 1 : ACCUEIL
# ==============================================================================
if page == "Accueil":
    st.markdown("""
    <div class="glass-card-accent">
        <h1 style="color: #1e40af; margin-bottom: 6px; font-size: 1.85rem;">CIMAT SMART TARIFF OPTIMIZER</h1>
        <p style="font-size: 1.05rem; color: #1e293b; margin-bottom: 0;">
            Plateforme interactive d'audit, de modélisation et d'optimisation de la facturation électrique ONEE Haute Tension (60 kV)
            pour l'usine <b>Ciments de l'Atlas (CIMAT) de Ben Ahmed</b>.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Cartes métriques de synthèse 2019 (Thème Verre et Blanc avec Bleu)
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.markdown("""
        <div class="metric-container">
            <div class="metric-label">Énergie Annuelle Reconstituée</div>
            <div class="metric-value" style="color: #1e40af;">153 423,52</div>
            <div class="metric-sub">kWh / an (Référence 2019)</div>
        </div>
        """, unsafe_allow_html=True)

    active_opt_home = st.session_state.settings.get("option_actuelle", "CU")
    with m_col2:
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-label">Facture Annuelle Référence ({active_opt_home})</div>
            <div class="metric-value" style="color: #0f172a;">133 278,24</div>
            <div class="metric-sub">DH hors TVA (Option actuelle {active_opt_home})</div>
        </div>
        """, unsafe_allow_html=True)

    with m_col3:
        st.markdown("""
        <div class="metric-container">
            <div class="metric-label">Gain Estimé à Valider (Option MU)</div>
            <div class="metric-value" style="color: #2563eb;">11 357,39</div>
            <div class="metric-sub">DH / an (−8,52 % sur facture)</div>
        </div>
        """, unsafe_allow_html=True)

    with m_col4:
        st.markdown("""
        <div class="metric-container">
            <div class="metric-label">Report 20 % HP → HC</div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #0284c7;">3 881,60 DH <span style="font-size: 0.8rem; font-weight: 600; color: #64748b;">(en CU)</span></div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #1e40af; margin-top: 2px;">2 456,03 DH <span style="font-size: 0.8rem; font-weight: 600; color: #64748b;">(en MU)</span></div>
            <div class="metric-sub">Gains sur RC selon l'option</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br/>", unsafe_allow_html=True)

    # Graphique en cascade d'accueil
    st.markdown("<h3 style='color: #1e40af; font-size: 1.15rem; margin-top: 14px; margin-bottom: 8px;'>Décomposition des Gisements Financiers de l'Étude</h3>", unsafe_allow_html=True)
    fig_waterfall_home = plot_waterfall_savings(
        facture_initiale_cu=133278.24,
        gain_tarif_mu=11357.39,
        gain_report_hp=2456.03,  # Report 20 % de HP vers HC sous MU
        facture_finale=119464.82,
        title="Trajectoire d'Optimisation Financière (Facture active CU → Option MU → Report 20 % HP vers HC)",
    )
    st.plotly_chart(fig_waterfall_home, use_container_width=True)

    st.markdown("""
    <div style="font-size: 0.88rem; color: #1e293b; background: #eff6ff; border-left: 4px solid #2563eb; padding: 10px 14px; border-radius: 8px; margin-top: -6px; margin-bottom: 14px;">
        <b>Note méthodologique sur la trajectoire :</b> La cascade ci-dessus illustre l'effet combiné recommandé en passant à l'option MU (−11 357,39 DH), 
        puis en appliquant un <b>report de 20 % de HP vers HC sous tarif MU</b> (−2 456,03 DH sur la redevance de consommation), 
        aboutissant à une facture simulée de <b>119 464,82 DH</b> (<i>RDPS supposé inchangé, résultat provisoire</i>). 
        Pour comparaison, sous l'option contractuelle active CU, un report identique de 20 % vers HC procure un gain de <b>3 881,60 DH</b>.
    </div>
    """, unsafe_allow_html=True)

    col_g, col_d = st.columns([1.2, 1])
    with col_g:
        st.markdown("""
        <div class="glass-card">
            <h3 style="color: #1e40af; margin-bottom: 12px;">Hiérarchisation des Gisements de Facturation</h3>
            <div style="margin-bottom: 14px; padding: 14px; background: #eff6ff; border-left: 4px solid #2563eb; border-radius: 8px;">
                <b style="color: #1e40af;">Priorité 2 — Étudier le passage à MU (Moyenne Utilisation)</b><br/>
                <span style="font-size: 0.9rem; color: #1e293b;">
                    Gain estimé à valider : <b>11 357,39 DH/an (8,52 %)</b> sans investissement matériel. 
                    Démarche auprès de l'ONEE, à valider sur les relevés réels des factures.
                </span>
            </div>
            <div style="margin-bottom: 14px; padding: 14px; background: #fffbeb; border-left: 4px solid #d97706; border-radius: 8px;">
                <b style="color: #b45309;">Priorité 3 — Report de charge des Heures de Pointe (HP)</b><br/>
                <span style="font-size: 0.9rem; color: #1e293b;">
                    La pointe pèse environ <b>24,1 % du coût</b> pour seulement 12,5 % de l'énergie sous contrat CU. 
                    Sous l'option recommandée MU, un report de 10 à 30 % vers HPL ou HC permet d'économiser environ <b>938 à 3 684 DH/an</b> 
                    (0,7 à 2,8 % en pourcentage de la facture CU de référence, soit 1 466 à 5 822 DH/an sous l'option CU).
                </span>
            </div>
            <div style="padding: 14px; background: #f8fafc; border-left: 4px solid #94a3b8; border-radius: 8px;">
                <b style="color: #475569;">Non retenu — Ajustement des puissances souscrites</b><br/>
                <span style="font-size: 0.9rem; color: #1e293b;">
                    Le taux d'utilisation est élevé (87 à 97 %) avec un seul dépassement en novembre (20,12 kW en HPL, 6,26 DH). 
                    Le gisement est < 0,1 % et risquerait d'augmenter les pénalités de dépassement.
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_d:
        st.markdown("""
        <div class="glass-card">
            <h3 style="color: #1e40af; margin-bottom: 12px;">Points de Vigilance et Réserves d'Audit</h3>
            <ul style="font-size: 0.88rem; color: #1e293b; line-height: 1.6; padding-left: 18px;">
                <li><b>Énergies reconstituées :</b> Énergies issues de la formule <code>E = PA × jours × heures/poste</code> (puissance constante supposée). À valider sur factures réelles.</li>
                <li><b>Périmètre & Unités :</b> Puissances facturées (~20 unités) inférieures aux 221,27 kW cumulés des départs P11–P17. Unités (kW ou MW) à confirmer.</li>
                <li><b>Durée d'utilisation (~7 625 h) :</b> Supérieure au seuil TLU (6 000 h), mais MU est financièrement la plus économique. Éligibilité ONEE à vérifier.</li>
                <li><b>Facteur de puissance :</b> cos φ non renseigné, pénalité réactive non chiffrée.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

# ==============================================================================
# PAGE 2 : ESPACE D'OPTIMISATION (Cockpit avec Paramètres et Bouton Générer)
# ==============================================================================
elif page == "Espace d'optimisation":
    st.markdown("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #1e40af; margin-bottom: 2px;">Espace d'Optimisation et Simulateur Économique</h2>
        <span style="color: #475569; font-size: 0.95rem;">
            Ajustez vos paramètres, configurez vos hypothèses et cliquez sur <b>« GÉNÉRER LES RÉSULTATS ÉCONOMIQUES »</b> pour recalculer le bilan complet.
        </span>
    </div>
    """, unsafe_allow_html=True)

    df_current = st.session_state.billing_data.copy()
    tariffs_current = st.session_state.tariffs
    settings_current = st.session_state.settings

    # ==========================================================================
    # SECTION INTERACTIVE : PANNEAU DE SAISIE DES PARAMÈTRES
    # ==========================================================================
    st.markdown('<div class="param-panel">', unsafe_allow_html=True)
    st.markdown("""
    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px;">
        <div>
            <h3 style="color: #1e40af; font-size: 1.25rem; margin: 0; font-weight: 800;">Panneau des Paramètres d'Entrée</h3>
            <span style="font-size: 0.85rem; color: #475569;">Modifiez les paramètres ci-dessous puis lancez le calcul économique.</span>
        </div>
        <span class="badge-confiance badge-valide">MODE PARAMÉTRABLE ACTIF</span>
    </div>
    """, unsafe_allow_html=True)

    p_col1, p_col2, p_col3, p_col4, p_col5 = st.columns(5)
    with p_col1:
        ps_hp_input = st.number_input(
            "Puissance souscrite HP (kW)",
            min_value=1.0, max_value=500.0,
            value=float(settings_current.get("puissance_souscrite_hp_kw", 12.0)),
            step=0.5,
            key="input_ps_hp",
        )
    with p_col2:
        ps_hpl_input = st.number_input(
            "Puissance souscrite HPL (kW)",
            min_value=1.0, max_value=500.0,
            value=float(settings_current.get("puissance_souscrite_hpl_kw", 20.0)),
            step=0.5,
            key="input_ps_hpl",
        )
    with p_col3:
        ps_hc_input = st.number_input(
            "Puissance souscrite HC (kW)",
            min_value=1.0, max_value=500.0,
            value=float(settings_current.get("puissance_souscrite_hc_kw", 20.0)),
            step=0.5,
            key="input_ps_hc",
        )
    with p_col4:
        contract_opt_key = settings_current.get("option_actuelle", "CU")
        st.markdown(f"""
        <div style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 10px 12px; height: 100%;">
            <div style="font-size: 0.75rem; font-weight: 700; color: #475569; text-transform: uppercase;">Option Contractuelle</div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #1e40af; margin-top: 2px;">{contract_opt_key}</div>
            <div style="font-size: 0.75rem; color: #64748b;">Contrat réel (protégé)</div>
        </div>
        """, unsafe_allow_html=True)
        with st.popover("Modifier contrat réel", help="Réservé à la correction formelle du contrat réel ONEE"):
            st.warning("Attention : vous modifiez l'option contractuelle réelle enregistrée, et non une simple simulation.")
            new_contract_val = st.selectbox(
                "Nouveau contrat réel",
                ["CU", "MU", "TLU", "TCU"],
                index=["CU", "MU", "TLU", "TCU"].index(contract_opt_key),
                key="select_contract_change_p2",
            )
            confirm_contract_val = st.checkbox("Je confirme la modification du contrat réel ONEE", key="chk_confirm_contract_p2")
            if st.button("Valider la modification du contrat réel", disabled=not confirm_contract_val, key="btn_apply_contract_p2"):
                st.session_state.settings["option_actuelle"] = new_contract_val
                save_active_settings(st.session_state.settings)
                st.success(f"Contrat réel mis à jour à {new_contract_val}.")
                st.rerun()

    with p_col5:
        opt_sim_def = st.session_state.get("option_simulee", "MU")
        if opt_sim_def not in ["CU", "MU", "TLU", "TCU"]:
            opt_sim_def = "MU"
        option_simulee_input = st.selectbox(
            "Option tarifaire simulée (scénario)",
            ["CU", "MU", "TLU", "TCU"],
            index=["CU", "MU", "TLU", "TCU"].index(opt_sim_def),
            key="input_option_simulee",
        )

    # Mise à jour des paramètres courants
    current_ps_dict = {"HP": ps_hp_input, "HPL": ps_hpl_input, "HC": ps_hc_input}
    p_pond_calc, regle_valide, msg_regle = calculate_weighted_subscribed_power(ps_hp_input, ps_hpl_input, ps_hc_input)

    if not regle_valide:
        st.error(f"Attention contractuelle : {msg_regle} (HP ≤ HPL ≤ HC exigé par l'ONEE). Ce cas est exclu de l'optimiseur.")
    else:
        st.markdown(f"<div style='background: #eff6ff; border-left: 4px solid #2563eb; padding: 8px 12px; border-radius: 6px; font-size: 0.85rem; color: #1e40af; margin-bottom: 12px;'>"
                    f"Règle contractuelle respectée (HP ≤ HPL ≤ HC) — Puissance réduite pondérée <b>Ppond = {p_pond_calc:.2f} kW</b>"
                    f"</div>", unsafe_allow_html=True)

    # Curseurs de report de charge
    st.markdown("<b style='color: #1e40af; font-size: 0.95rem;'>Levier d'effacement de pointe : Report d'énergie HP (0 à 30 %)</b>", unsafe_allow_html=True)
    c_sl1, c_sl2 = st.columns(2)
    with c_sl1:
        shift_hp_to_hc = st.slider("Report HP vers Heures Creuses (HC)", min_value=0.0, max_value=30.0, value=float(st.session_state.shift_hp_to_hc), step=1.0, format="%.0f %%", key="slider_shift_hc")
    with c_sl2:
        shift_hp_to_hpl = st.slider("Report HP vers Heures Pleines (HPL)", min_value=0.0, max_value=30.0, value=float(st.session_state.shift_hp_to_hpl), step=1.0, format="%.0f %%", key="slider_shift_hpl")

    # Grille des tarifs personnalisable dans un expander
    with st.expander("Grille tarifaire ONEE de l'étude (Prime fixe Pf, HP, HPL, HC)", expanded=False):
        st.markdown("<span style='font-size: 0.85rem; color: #475569;'>Vous pouvez adapter les barèmes de l'ONEE en cas de mise à jour des grilles tarifaires :</span>", unsafe_allow_html=True)
        t_cols = st.columns(4)
        editable_tariffs = {}
        for idx, (code, t_data) in enumerate(tariffs_current.items()):
            with t_cols[idx]:
                st.markdown(f"**{code}** ({t_data.get('nom', code).split('(')[0]})")
                pf_val = st.number_input(f"Pf ({code}) [DH/kW/an]", value=float(t_data["prime_fixe"]), step=10.0, key=f"pf_input_{code}", format="%.4f")
                php_val = st.number_input(f"HP ({code}) [DH/kWh]", value=float(t_data["prix_hp"]), step=0.01, key=f"php_input_{code}", format="%.5f")
                phpl_val = st.number_input(f"HPL ({code}) [DH/kWh]", value=float(t_data["prix_hpl"]), step=0.01, key=f"phpl_input_{code}", format="%.5f")
                phc_val = st.number_input(f"HC ({code}) [DH/kWh]", value=float(t_data["prix_hc"]), step=0.01, key=f"phc_input_{code}", format="%.5f")
                editable_tariffs[code] = {
                    "nom": t_data["nom"],
                    "code": code,
                    "prime_fixe": pf_val,
                    "prix_hp": php_val,
                    "prix_hpl": phpl_val,
                    "prix_hc": phc_val,
                    "seuil_heures": t_data.get("seuil_heures", 0),
                    "niveau_confiance": t_data.get("niveau_confiance", "C"),
                }
        if st.button("Réinitialiser les tarifs ONEE 2019", key="btn_reset_tariffs"):
            st.session_state.tariffs = reset_active_tariffs()
            st.rerun()

    tarifs_actifs = editable_tariffs if len(editable_tariffs) == 4 else tariffs_current

    # BOUTON PRINCIPAL D'EXÉCUTION
    st.markdown("<div style='text-align: center; margin-top: 15px;'>", unsafe_allow_html=True)
    generer_clique = st.button(
        "GÉNÉRER LES RÉSULTATS ÉCONOMIQUES",
        type="primary",
        use_container_width=True,
        help="Calcule immédiatement l'impact économique, les économies et génère tous les graphiques associés.",
        key="btn_generer_resultats",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if generer_clique:
        st.session_state.shift_hp_to_hc = shift_hp_to_hc
        st.session_state.shift_hp_to_hpl = shift_hp_to_hpl
        st.session_state.settings["puissance_souscrite_hp_kw"] = ps_hp_input
        st.session_state.settings["puissance_souscrite_hpl_kw"] = ps_hpl_input
        st.session_state.settings["puissance_souscrite_hc_kw"] = ps_hc_input
        # L'option contractuelle réelle est protégée et n'est jamais modifiée par la simulation
        st.session_state.option_simulee = option_simulee_input
        st.session_state.tariffs = tarifs_actifs
        st.session_state.economic_results_generated = True
        st.session_state.generation_timestamp = pd.Timestamp.now().strftime("%H:%M:%S")
        st.success(f"Résultats économiques calculés et actualisés avec succès à {st.session_state.generation_timestamp}.")

    st.markdown("</div>", unsafe_allow_html=True)

    # ==========================================================================
    # AFFICHAGE DES RÉSULTATS ÉCONOMIQUES DU SCÉNARIO CHOISI
    # ==========================================================================
    if regle_valide:
        contract_opt_key = st.session_state.settings.get("option_actuelle", "CU")
        opt_sim = st.session_state.get("option_simulee", "MU")

        # 1. Facture active (départ de référence contractuel)
        bill_active = calculate_annual_bill(st.session_state.billing_data, current_ps_dict, tarifs_actifs[contract_opt_key])

        # 2. Effet du changement d'option seul (à puissances courantes, sans report)
        bill_option_seule = calculate_annual_bill(st.session_state.billing_data, current_ps_dict, tarifs_actifs[opt_sim])
        effet_option = bill_option_seule["total_facture_dh"] - bill_active["total_facture_dh"]

        # 3. Effet du report de charge (sous l'option simulée, à puissances courantes)
        sim_load = simulate_load_shifting(
            billing_df=st.session_state.billing_data,
            ps_dict=current_ps_dict,
            tariffs_dict=tarifs_actifs,
            option_key=opt_sim,
            shift_hp_to_hpl_pct=st.session_state.shift_hp_to_hpl,
            shift_hp_to_hc_pct=st.session_state.shift_hp_to_hc,
        )
        bill_avec_report = sim_load["bill_apres"]
        effet_report = bill_avec_report["total_facture_dh"] - bill_option_seule["total_facture_dh"]

        # 4. Effet des autres modifications
        bill_simulee = bill_avec_report
        effet_autres = 0.0
        if st.session_state.new_called_powers is not None:
            sim_df_pa = sim_load["simulated_dataframe"].copy()
            for c_pa in ["Puissance_Appelee_HP_kW", "Puissance_Appelee_HPL_kW", "Puissance_Appelee_HC_kW"]:
                if c_pa in st.session_state.new_called_powers.columns:
                    sim_df_pa[c_pa] = st.session_state.new_called_powers[c_pa].values
            bill_simulee = calculate_annual_bill(sim_df_pa, current_ps_dict, tarifs_actifs[opt_sim])
            effet_autres = bill_simulee["total_facture_dh"] - bill_avec_report["total_facture_dh"]
            sim_load["est_provisoire"] = False
            sim_load["statut_rdps"] = "Définitif"
            sim_load["rdps_remarque"] = ""
            sim_load["bill_apres"] = bill_simulee
        else:
            sim_load["bill_apres"] = bill_simulee

        st.session_state.simulation_result = sim_load

        tot_sim_dh = bill_simulee["total_facture_dh"]
        diff_dh = bill_active["total_facture_dh"] - tot_sim_dh
        diff_pct = (diff_dh / bill_active["total_facture_dh"] * 100.0) if bill_active["total_facture_dh"] > 0 else 0.0

        # Calcul de la meilleure option séparément
        comp_tarifs_sim = compare_all_tariffs(sim_load["simulated_dataframe"], current_ps_dict, tarifs_actifs, contract_opt_key)
        meilleure_opt_sim = comp_tarifs_sim["meilleure_option"]
        meilleure_facture_sim = comp_tarifs_sim["results_by_tariff"][meilleure_opt_sim]["total_facture_dh"]
        meilleur_gain_sim = bill_active["total_facture_dh"] - meilleure_facture_sim

        # 1. Cartes des indicateurs clés économiques (avec meilleure option affichée séparément)
        st.markdown('<div class="glass-card-accent">', unsafe_allow_html=True)
        st.markdown(f"<h3 style='color: #1e40af; font-size: 1.25rem; margin-bottom: 12px;'>Bilan Économique du Scénario Choisi (Option active {contract_opt_key} → Option simulée {opt_sim})</h3>", unsafe_allow_html=True)

        r_col1, r_col2, r_col3, r_col4 = st.columns(4)
        with r_col1:
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-label">Facture Active ({contract_opt_key})</div>
                <div class="metric-value">{format_devise_fr(bill_active['total_facture_dh'])}</div>
                <div class="metric-sub">RC: {format_devise_fr(bill_active['redevance_consommation_dh'])} | RP: {format_devise_fr(bill_active['redevance_puissance_dh'])}</div>
            </div>
            """, unsafe_allow_html=True)

        with r_col2:
            st.markdown(f"""
            <div class="metric-container" style="border-left: 4px solid #2563eb;">
                <div class="metric-label">Facture Simulée ({opt_sim})</div>
                <div class="metric-value" style="color: #2563eb;">{format_devise_fr(tot_sim_dh)}</div>
                <div class="metric-sub"><b>Écart vs actif :</b> {format_devise_fr(diff_dh)} ({diff_pct:+.2f} %)</div>
            </div>
            """, unsafe_allow_html=True)

        with r_col3:
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-label">Gains Cumulés Scénario</div>
                <div class="metric-value" style="color: {'#16a34a' if diff_dh >= 0 else '#dc2626'};">{format_devise_fr(diff_dh)}</div>
                <div class="metric-sub">Option: {format_devise_fr(-effet_option)} | Report: {format_devise_fr(-effet_report)}</div>
            </div>
            """, unsafe_allow_html=True)

        with r_col4:
            # Meilleure option affichée SÉPARÉMENT
            st.markdown(f"""
            <div class="metric-container" style="background: #eff6ff; border: 1.5px solid #2563eb;">
                <div class="metric-label" style="color: #1e40af;">★ Meilleure Option Globale ({meilleure_opt_sim})</div>
                <div class="metric-value" style="color: #1e40af;">{format_devise_fr(meilleure_facture_sim)}</div>
                <div class="metric-sub">Gain max possible = <b>{format_devise_fr(meilleur_gain_sim)}</b></div>
            </div>
            """, unsafe_allow_html=True)

        if sim_load["est_provisoire"]:
            st.markdown(
                "<div class='alert-box alert-box-info' style='margin-top: 12px;'>"
                "<b>Remarque de calcul :</b> Nouvelles puissances appelées non saisies. <b>RDPS supposé inchangé, résultat provisoire</b>."
                "</div>",
                unsafe_allow_html=True,
            )

        st.markdown("</div>", unsafe_allow_html=True)

        # 2. Section Graphiques : Cascade du Scénario Choisi, Barres Empilées et Donut (aucun radar)
        st.markdown("<h3 style='color: #1e40af; font-size: 1.25rem; margin-top: 14px; margin-bottom: 12px;'>Visualisations Graphiques du Scénario Choisi</h3>", unsafe_allow_html=True)

        tab_g1, tab_g2, tab_g3 = st.tabs([
            "Cascade Financière (Waterfall)",
            "Barres Empilées Mensuelles",
            "Décalage Énergie vs Coût (Donut)",
        ])

        with tab_g1:
            desc_report = "Report 0 %"
            tot_shift = st.session_state.shift_hp_to_hc + st.session_state.shift_hp_to_hpl
            if tot_shift > 0:
                parts = []
                if st.session_state.shift_hp_to_hc > 0:
                    parts.append(f"{st.session_state.shift_hp_to_hc:.0f} % vers HC")
                if st.session_state.shift_hp_to_hpl > 0:
                    parts.append(f"{st.session_state.shift_hp_to_hpl:.0f} % vers HPL")
                desc_report = f"Report ({', '.join(parts)})"

            fig_wf = plot_scenario_waterfall(
                facture_active=bill_active["total_facture_dh"],
                effet_option=effet_option,
                effet_report=effet_report,
                effet_autres=effet_autres,
                facture_simulee=tot_sim_dh,
                nom_option_simulee=opt_sim,
                description_report=desc_report,
                title=f"Cascade d'Optimisation Financière : Scénario Choisi ({contract_opt_key} → {opt_sim})",
            )
            st.plotly_chart(fig_wf, use_container_width=True)

        with tab_g2:
            fig_stacked = plot_monthly_stacked_billing_breakdown(
                billing_df=sim_load["simulated_dataframe"],
                ps_dict=current_ps_dict,
                tariff_dict=tarifs_actifs[opt_sim],
                title=f"Facture Mensuelle Décomposée (Option {opt_sim} Simulé)",
            )
            st.plotly_chart(fig_stacked, use_container_width=True)

        with tab_g3:
            fig_donut = plot_double_donut_energy_vs_cost(
                energie_hp=bill_simulee["energie_hp_kwh"],
                energie_hpl=bill_simulee["energie_hpl_kwh"],
                energie_hc=bill_simulee["energie_hc_kwh"],
                cout_hp=bill_simulee["cout_hp_dh"],
                cout_hpl=bill_simulee["cout_hpl_dh"],
                cout_hc=bill_simulee["cout_hc_dh"],
                title="Répartition Énergie (kWh) vs Répartition Coût (DH)",
            )
            st.plotly_chart(fig_donut, use_container_width=True)

        # 3. Tableau de bord détaillé des 12 mois et classement
        col_tb1, col_tb2 = st.columns([1.1, 1], gap="medium")
        with col_tb1:
            comparatif_table = [
                {"Poste de Coût": "Redevance Consommation (RC)", "Active (DH)": bill_active["redevance_consommation_dh"], "Simulée (DH)": bill_simulee["redevance_consommation_dh"], "Écart (DH)": bill_active["redevance_consommation_dh"] - bill_simulee["redevance_consommation_dh"]},
                {"Poste de Coût": "Redevance Puissance (RP)", "Active (DH)": bill_active["redevance_puissance_dh"], "Simulée (DH)": bill_simulee["redevance_puissance_dh"], "Écart (DH)": bill_active["redevance_puissance_dh"] - bill_simulee["redevance_puissance_dh"]},
                {"Poste de Coût": "Dépassement (RDPS)", "Active (DH)": bill_active["redevance_depassement_dh"], "Simulée (DH)": bill_simulee["redevance_depassement_dh"], "Écart (DH)": bill_active["redevance_depassement_dh"] - bill_simulee["redevance_depassement_dh"]},
                {"Poste de Coût": "TOTAL ANNUEL (DH)", "Active (DH)": bill_active["total_facture_dh"], "Simulée (DH)": bill_simulee["total_facture_dh"], "Écart (DH)": diff_dh},
            ]
            df_disp = pd.DataFrame(comparatif_table)
            for c in ["Active (DH)", "Simulée (DH)", "Écart (DH)"]:
                df_disp[c] = df_disp[c].apply(lambda x: format_devise_fr(x))
            html_disp = render_light_html_table(
                df_disp,
                highlight_total_row=True,
                title="Détail Annuel : Facture Active vs Simulée",
            )
            st.markdown(html_disp, unsafe_allow_html=True)

        with col_tb2:
            df_rank = comp_tarifs_sim["comparison_df"][["Code", "Option Tarifaire", "Total Facture (DH)", "Écart vs Actif (DH)", "Écart (%)"]].copy()
            df_rank = df_rank.rename(columns={
                "Écart vs Actif (DH)": "Économie vs option actuelle (DH)",
                "Écart (%)": "Économie (%)"
            })
            df_rank["Total Facture (DH)"] = df_rank["Total Facture (DH)"].apply(lambda x: format_devise_fr(x))
            df_rank["Économie vs option actuelle (DH)"] = df_rank["Économie vs option actuelle (DH)"].apply(lambda x: format_devise_fr(x))
            df_rank["Économie (%)"] = df_rank["Économie (%)"].apply(lambda x: f"{x:+.2f} %")
            html_rank = render_light_html_table(
                df_rank,
                best_option_code=meilleure_opt_sim,
                active_option_code=contract_opt_key,
                code_column="Code",
                title="Classement des 4 Options ONEE (Profil Simulé)",
                extra_note=f"<b>Option la plus avantageuse :</b> {meilleure_opt_sim} ({tarifs_actifs[meilleure_opt_sim]['nom']})",
            )
            st.markdown(html_rank, unsafe_allow_html=True)

    # ==========================================================================
    # TABLEAU MODIFIABLE DES 12 MOIS & ACTIONS DE GESTION DES DONNÉES
    # ==========================================================================
    st.markdown("""
    <div style="margin-top: 18px; margin-bottom: 8px;">
        <h3 style='color: #1e40af; font-size: 1.15rem; margin-bottom: 4px;'>Tableau des Relevés Mensuels (12 Mois)</h3>
        <span style='font-size: 0.85rem; color: #475569;'>Modifiable directement ou par copier-coller depuis Excel. Pour recalculer les énergies à partir des puissances, utilisez le bouton ci-dessous.</span>
    </div>
    """, unsafe_allow_html=True)

    cols_display = [
        "Mois",
        "Puissance_Appelee_HP_kW",
        "Puissance_Appelee_HPL_kW",
        "Puissance_Appelee_HC_kW",
        "Energie_HP_kWh",
        "Energie_HPL_kWh",
        "Energie_HC_kWh",
    ]

    edited_df = st.data_editor(
        df_current[cols_display],
        use_container_width=True,
        num_rows="fixed",
        key="editor_mensuel_page2",
        column_config={
            "Mois": st.column_config.TextColumn("Mois", required=True),
            "Puissance_Appelee_HP_kW": st.column_config.NumberColumn("PA HP (kW)", format="%.2f kW"),
            "Puissance_Appelee_HPL_kW": st.column_config.NumberColumn("PA HPL (kW)", format="%.2f kW"),
            "Puissance_Appelee_HC_kW": st.column_config.NumberColumn("PA HC (kW)", format="%.2f kW"),
            "Energie_HP_kWh": st.column_config.NumberColumn("Énergie HP (kWh)", format="%.2f kWh"),
            "Energie_HPL_kWh": st.column_config.NumberColumn("Énergie HPL (kWh)", format="%.2f kWh"),
            "Energie_HC_kWh": st.column_config.NumberColumn("Énergie HC (kWh)", format="%.2f kWh"),
        },
    )

    val_res = validate_billing_dataframe(edited_df)
    if not val_res["est_valide"]:
        for err in val_res["erreurs"]:
            st.error(f"Erreur de validation : {err}")
    else:
        st.session_state.billing_data = val_res["df_nettoye"]

    c_b1, c_b2, c_b3, c_b4, c_b5 = st.columns(5)
    with c_b1:
        if st.button("Recalculer les énergies", help="Formule E = PA × jours × heures (Calendrier 2019)"):
            recalc_df = reconstitute_energies_from_powers(st.session_state.billing_data)
            st.session_state.billing_data = recalc_df
            st.success("Énergies reconstituées recalculées avec succès.")
            st.rerun()
    with c_b2:
        if st.button("Annuler les reports", help="Remet les curseurs de report à 0 %"):
            st.session_state.shift_hp_to_hc = 0.0
            st.session_state.shift_hp_to_hpl = 0.0
            st.rerun()
    with c_b3:
        if st.button("Réinitialiser (2019)", help="Rétablit les données de référence 2019"):
            st.session_state.billing_data = reset_active_billing_data()
            st.session_state.tariffs = reset_active_tariffs()
            st.session_state.settings = reset_active_settings()
            st.session_state.shift_hp_to_hc = 0.0
            st.session_state.shift_hp_to_hpl = 0.0
            st.success("Données de référence 2019 rétablies.")
            st.rerun()
    with c_b4:
        with st.popover("Sauvegarder Scénario"):
            sc_nom = st.text_input("Nom du scénario", value=f"Scénario {opt_sim} Report {st.session_state.shift_hp_to_hc:.0f}% HC")
            if st.button("Enregistrer", key="btn_save_sc_p2"):
                save_scenario({
                    "nom": sc_nom,
                    "date": pd.Timestamp.now().strftime("%d/%m/%Y %H:%M"),
                    "option": opt_sim,
                    "ps": current_ps_dict,
                    "report_hc_pct": st.session_state.shift_hp_to_hc,
                    "report_hpl_pct": st.session_state.shift_hp_to_hpl,
                })
                st.success(f"Scénario '{sc_nom}' sauvegardé.")
    with c_b5:
        with st.popover("Appliquer Actives"):
            st.warning("Remplacer définitivement les données actives du serveur.")
            conf_chk = st.checkbox("Je confirme qu'il s'agit de données réelles.")
            if st.button("Confirmer l'application", disabled=not conf_chk, key="btn_apply_act_p2"):
                save_active_billing_data(st.session_state.billing_data)
                save_active_settings({
                    "puissance_souscrite_hp_kw": ps_hp_input,
                    "puissance_souscrite_hpl_kw": ps_hpl_input,
                    "puissance_souscrite_hc_kw": ps_hc_input,
                    "option_actuelle": contract_opt_key,
                })
                st.success("Données actives mises à jour.")
                st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# PAGE 3 : ANALYSE DE LA FACTURE (ENRICHIE ET CORRIGÉE)
# ==============================================================================
elif page == "Analyse de la facture":
    st.markdown("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #1e40af; margin-bottom: 2px;">Analyse Approfondie de la Facture Électrique</h2>
        <span style="color: #475569; font-size: 0.95rem;">
            Diagnostic électrotechnique, décomposition rigoureuse des redevances ONEE Haute Tension (60 kV) et répartition temporelle des charges.
        </span>
    </div>
    """, unsafe_allow_html=True)

    df_b = st.session_state.billing_data.copy()
    current_ps = get_current_ps_dict()
    active_opt_key = st.session_state.settings.get("option_actuelle", "CU")
    active_tariff = st.session_state.tariffs[active_opt_key]
    active_t_nom = active_tariff.get("nom", active_opt_key)
    bill_ref = calculate_annual_bill(df_b, current_ps, active_tariff)

    total_kwh_annuel = bill_ref["energie_totale_kwh"]
    total_facture_annuelle = bill_ref["total_facture_dh"]
    prix_moyen_kwh = (total_facture_annuelle / total_kwh_annuel) if total_kwh_annuel > 0 else 0.0

    # 1. Bandeau de provenance des données
    st.markdown(f"""
    <div class="glass-card-accent" style="padding: 14px 18px; margin-bottom: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
            <div>
                <b style="color: #1e40af; font-size: 0.95rem;">Données de Facturation Active : Cimenterie Ben Ahmed (Haute Tension 60 kV)</b><br/>
                <span style="font-size: 0.85rem; color: #334155;">
                    Énergies mensuelles reconstituées par <code>E = PA × jours × heures/poste</code> (puissance constante supposée).
                    Contrat souscrit : Option <b>{active_t_nom} ({active_opt_key})</b>.
                </span>
            </div>
            <span class="badge-confiance badge-valide">DONNÉES DE FACTURATION 2019</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2. Cartes KPI de Décomposition Contractuelle (RC, RP, RDPS, Facture Totale)
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        rc_val = bill_ref["redevance_consommation_dh"]
        rc_pct = (rc_val / total_facture_annuelle * 100.0) if total_facture_annuelle > 0 else 0.0
        st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid #1d4ed8;">
            <div class="metric-label">Redevance Consommation (RC)</div>
            <div class="metric-value" style="color: #1d4ed8;">{format_devise_fr(rc_val)}</div>
            <div class="metric-sub">{rc_pct:.2f} % de la facture · {format_nombre_fr(total_kwh_annuel)} kWh</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi2:
        rp_val = bill_ref["redevance_puissance_dh"]
        rp_pct = (rp_val / total_facture_annuelle * 100.0) if total_facture_annuelle > 0 else 0.0
        st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid #3b82f6;">
            <div class="metric-label">Redevance Puissance (RP)</div>
            <div class="metric-value" style="color: #2563eb;">{format_devise_fr(rp_val)}</div>
            <div class="metric-sub">{rp_pct:.2f} % de la facture · Ppond = {bill_ref['p_pond_kw']:.2f} kW</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi3:
        rdps_val = bill_ref["redevance_depassement_dh"]
        rdps_pct = (rdps_val / total_facture_annuelle * 100.0) if total_facture_annuelle > 0 else 0.0
        sub_text = "1 dépassement ponctuel (nov.)" if rdps_val > 0 else "0,00 DH (aucun dépassement)"
        st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid #ef4444;">
            <div class="metric-label">Dépassement de Puissance (RDPS)</div>
            <div class="metric-value" style="color: #dc2626;">{format_devise_fr(rdps_val)}</div>
            <div class="metric-sub">{rdps_pct:.3f} % · {sub_text}</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi4:
        st.markdown(f"""
        <div class="metric-container" style="background: #eff6ff; border-left: 4px solid #1e40af;">
            <div class="metric-label">Facture Annuelle Totale</div>
            <div class="metric-value" style="color: #1e40af;">{format_devise_fr(total_facture_annuelle)}</div>
            <div class="metric-sub">Coût moyen avec puissance et dépassements : <b>{format_nombre_fr(prix_moyen_kwh, 3)} DH/kWh</b></div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br/>", unsafe_allow_html=True)

    # 3. Formules Mathématiques et Règles de Calcul ONEE
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("<h3 style='color: #1e40af; font-size: 1.15rem; margin-bottom: 12px;'>Formules utilisées dans l'étude Haute Tension (60 kV)</h3>", unsafe_allow_html=True)
    f_c1, f_c2, f_c3 = st.columns(3)
    with f_c1:
        st.markdown(f"""
        <div style="background: #ffffff; border: 1px solid rgba(226, 232, 240, 0.9); border-radius: 10px; padding: 14px; height: 100%;">
            <b style="color: #1d4ed8; font-size: 0.9rem;">1. Redevance de Consommation (RC)</b>
            <div style="font-family: monospace; font-size: 0.85rem; background: #f8fafc; padding: 6px 8px; border-radius: 6px; margin: 8px 0; color: #0f172a;">
                RC = E_HP×p_HP + E_HPL×p_HPL + E_HC×p_HC
            </div>
            <span style="font-size: 0.82rem; color: #475569; line-height: 1.45;">
                • <b>HP :</b> {format_nombre_fr(active_tariff['prix_hp'], 5)} DH/kWh (pointe)<br/>
                • <b>HPL :</b> {format_nombre_fr(active_tariff['prix_hpl'], 5)} DH/kWh (heures pleines)<br/>
                • <b>HC :</b> {format_nombre_fr(active_tariff['prix_hc'], 5)} DH/kWh (heures creuses)
            </span>
        </div>
        """, unsafe_allow_html=True)
    with f_c2:
        st.markdown(f"""
        <div style="background: #ffffff; border: 1px solid rgba(226, 232, 240, 0.9); border-radius: 10px; padding: 14px; height: 100%;">
            <b style="color: #2563eb; font-size: 0.9rem;">2. Redevance de Puissance (RP - Prime Fixe)</b>
            <div style="font-family: monospace; font-size: 0.85rem; background: #f8fafc; padding: 6px 8px; border-radius: 6px; margin: 8px 0; color: #0f172a;">
                RP = Pf × Ppond / 12 (par mois)
            </div>
            <span style="font-size: 0.82rem; color: #475569; line-height: 1.45;">
                • Prime fixe : <b>{format_nombre_fr(active_tariff['prime_fixe'], 4)} DH/kW/an</b><br/>
                • Formule sans tri préalable :<br/>
                <code>Ppond = PS1 + 0,6×(PS2 − PS1) + 0,4×(PS3 − PS2)</code><br/>
                Pour PS = ({current_ps['HP']:.0f}, {current_ps['HPL']:.0f}, {current_ps['HC']:.0f}) kW, <b>Ppond = {bill_ref['p_pond_kw']:.2f} kW</b>.
            </span>
        </div>
        """, unsafe_allow_html=True)
    with f_c3:
        st.markdown(f"""
        <div style="background: #ffffff; border: 1px solid rgba(226, 232, 240, 0.9); border-radius: 10px; padding: 14px; height: 100%;">
            <b style="color: #dc2626; font-size: 0.9rem;">3. Dépassement de Puissance (RDPS)</b>
            <div style="font-family: monospace; font-size: 0.85rem; background: #f8fafc; padding: 6px 8px; border-radius: 6px; margin: 8px 0; color: #0f172a;">
                RDPS = (1,5×Pf / 12) × ∑ max(0, PA − PS)
            </div>
            <span style="font-size: 0.82rem; color: #475569; line-height: 1.45;">
                • Taux mensuel : 1,5 × {format_nombre_fr(active_tariff['prime_fixe'], 2)} / 12 = <b>{format_nombre_fr(1.5 * active_tariff['prime_fixe'] / 12.0, 4)} DH/kW/mois</b>.<br/>
                • Majoration forfaitaire de 50 % sur la prime fixe mensuelle pour chaque kW excédant la souscription contractuelle.
            </span>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # 4. Utilisation moyenne de HP, HPL, HC (3 cartes de même taille) et signalement des dépassements
    moy_hp = df_b["Puissance_Appelee_HP_kW"].mean()
    moy_hpl = df_b["Puissance_Appelee_HPL_kW"].mean()
    moy_hc = df_b["Puissance_Appelee_HC_kW"].mean()

    taux_charge_hp = (moy_hp / current_ps["HP"]) * 100.0 if current_ps["HP"] > 0 else 0.0
    taux_charge_hpl = (moy_hpl / current_ps["HPL"]) * 100.0 if current_ps["HPL"] > 0 else 0.0
    taux_charge_hc = (moy_hc / current_ps["HC"]) * 100.0 if current_ps["HC"] > 0 else 0.0

    st.markdown("<h3 style='color: #1e40af; font-size: 1.15rem; margin-top: 14px; margin-bottom: 8px;'>Utilisation Moyenne et Dépassements Mensuels par Poste Horaire</h3>", unsafe_allow_html=True)
    col_c_hp, col_c_hpl, col_c_hc = st.columns(3)
    with col_c_hp:
        st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid #1d4ed8; height: 100%;">
            <div class="metric-label" style="color: #1e40af; font-weight: 700;">Heures de Pointe (HP)</div>
            <div class="metric-value" style="color: #1d4ed8; font-size: 1.6rem; margin: 4px 0;">{format_nombre_fr(taux_charge_hp, 1)} %</div>
            <div style="font-size: 0.85rem; color: #334155; margin-bottom: 4px;">Moyenne appelée : <b>{format_nombre_fr(moy_hp, 2)} kW</b> sur {current_ps['HP']:.0f} kW</div>
            <div style="font-size: 0.82rem; color: #16a34a; font-weight: 600;">✓ Aucun dépassement mensuel (max : 11,44 kW)</div>
        </div>
        """, unsafe_allow_html=True)

    with col_c_hpl:
        st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid #f59e0b; height: 100%;">
            <div class="metric-label" style="color: #b45309; font-weight: 700;">Heures Pleines (HPL)</div>
            <div class="metric-value" style="color: #d97706; font-size: 1.6rem; margin: 4px 0;">{format_nombre_fr(taux_charge_hpl, 1)} %</div>
            <div style="font-size: 0.85rem; color: #334155; margin-bottom: 4px;">Moyenne appelée : <b>{format_nombre_fr(moy_hpl, 2)} kW</b> sur {current_ps['HPL']:.0f} kW</div>
            <div style="font-size: 0.82rem; color: #dc2626; font-weight: 600;">⚠ 1 dépassement en nov. : <b>20,12 kW</b> (+0,12 kW)</div>
        </div>
        """, unsafe_allow_html=True)

    with col_c_hc:
        st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid #10b981; height: 100%;">
            <div class="metric-label" style="color: #047857; font-weight: 700;">Heures Creuses (HC)</div>
            <div class="metric-value" style="color: #059669; font-size: 1.6rem; margin: 4px 0;">{format_nombre_fr(taux_charge_hc, 1)} %</div>
            <div style="font-size: 0.85rem; color: #334155; margin-bottom: 4px;">Moyenne appelée : <b>{format_nombre_fr(moy_hc, 2)} kW</b> sur {current_ps['HC']:.0f} kW</div>
            <div style="font-size: 0.82rem; color: #16a34a; font-weight: 600;">✓ Aucun dépassement mensuel (max : 19,54 kW)</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br/>", unsafe_allow_html=True)

    # Décalage Énergie vs Coût (Donut) avec pourcentages calculés dynamiquement
    pct_e_hp = (bill_ref["energie_hp_kwh"] / bill_ref["energie_totale_kwh"] * 100.0) if bill_ref["energie_totale_kwh"] > 0 else 0.0
    tot_cost_rc = bill_ref["cout_hp_dh"] + bill_ref["cout_hpl_dh"] + bill_ref["cout_hc_dh"]
    pct_c_hp = (bill_ref["cout_hp_dh"] / tot_cost_rc * 100.0) if tot_cost_rc > 0 else 0.0

    fig_donut_p3 = plot_double_donut_energy_vs_cost(
        energie_hp=bill_ref["energie_hp_kwh"],
        energie_hpl=bill_ref["energie_hpl_kwh"],
        energie_hc=bill_ref["energie_hc_kwh"],
        cout_hp=bill_ref["cout_hp_dh"],
        cout_hpl=bill_ref["cout_hpl_dh"],
        cout_hc=bill_ref["cout_hc_dh"],
        title=f"Asymétrie Structurelle de la Pointe : {format_nombre_fr(pct_e_hp, 1)} % Énergie vs {format_nombre_fr(pct_c_hp, 1)} % Coût ({active_opt_key})",
    )
    st.plotly_chart(fig_donut_p3, use_container_width=True)

    # 5. Ligne 2 : Chronogramme des puissances appelées
    fig_timeline = plot_called_powers_timeline(df_b, current_ps, "Chronogramme Mensuel des Puissances Appelées vs Puissances Souscrites (2019)")
    st.plotly_chart(fig_timeline, use_container_width=True)

    st.markdown("""
    <div style="font-size: 0.88rem; color: #1e293b; background: #eff6ff; border-left: 4px solid #2563eb; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px;">
        <b>Constats majeurs de l'audit de facturation :</b><br/>
        • <b>Taux d'utilisation très élevés :</b> HPL moyen à 97,4 % (19,48 kW) et HC moyen à 96,0 % (19,20 kW).<br/>
        • <b>Dépassement ponctuel de novembre :</b> En novembre, la puissance HPL atteint <b>20,12 kW</b> (+0,12 kW au-dessus des 20 kW souscrits), 
          engendrant une pénalité minime de <b>6,26 DH</b>.<br/>
        • <b>Marge en pointe (HP) :</b> Marge moyenne de 1,51 kW (moyenne appelée de 10,49 kW pour 12 kW souscrits).
    </div>
    """, unsafe_allow_html=True)

    # 6. Ligne 3 : Barres empilées mensuelles
    fig_stk = plot_monthly_stacked_billing_breakdown(df_b, current_ps, active_tariff, f"Décomposition Mensuelle de la Facture Actuelle ({active_opt_key}) (RC, RP, RDPS)")
    st.plotly_chart(fig_stk, use_container_width=True)

    # 7. Ligne 4 : Tableau Exhaustif des 12 Mois de Facturation Active
    details_df = bill_ref["details_mensuels"].copy()
    format_cols_dh = ["Cout_HP_DH", "Cout_HPL_DH", "Cout_HC_DH", "RC_DH", "RP_DH", "RDPS_DH", "Total_Facture_DH"]
    format_cols_kwh = ["Energie_HP_kWh", "Energie_HPL_kWh", "Energie_HC_kWh", "Energie_Totale_kWh"]
    format_cols_kw = ["Puissance_Appelee_HP_kW", "Puissance_Appelee_HPL_kW", "Puissance_Appelee_HC_kW", "Depassement_kW"]

    table_view = details_df.copy()
    for col in format_cols_dh:
        table_view[col] = table_view[col].apply(lambda x: format_devise_fr(x))
    for col in format_cols_kwh:
        table_view[col] = table_view[col].apply(lambda x: format_nombre_fr(x))
    for col in format_cols_kw:
        table_view[col] = table_view[col].apply(lambda x: f"{x:.2f}".replace(".", ","))

    table_view = table_view.rename(columns={
        "Mois": "Mois",
        "Puissance_Appelee_HP_kW": "PA HP (kW)",
        "Puissance_Appelee_HPL_kW": "PA HPL (kW)",
        "Puissance_Appelee_HC_kW": "PA HC (kW)",
        "Energie_HP_kWh": "Énergie HP (kWh)",
        "Energie_HPL_kWh": "Énergie HPL (kWh)",
        "Energie_HC_kWh": "Énergie HC (kWh)",
        "Energie_Totale_kWh": "Énergie Totale (kWh)",
        "Cout_HP_DH": "Coût HP (DH)",
        "Cout_HPL_DH": "Coût HPL (DH)",
        "Cout_HC_DH": "Coût HC (DH)",
        "RC_DH": "RC (DH)",
        "RP_DH": "RP (DH)",
        "RDPS_DH": "RDPS (DH)",
        "Total_Facture_DH": "Total Facture (DH)",
        "Depassement_kW": "Dépassement (kW)",
    })

    note_total = (
        f"<b>TOTAL ANNUEL FACTURÉ :</b> Énergie = <b>{format_nombre_fr(total_kwh_annuel)} kWh</b> · "
        f"RC = <b>{format_devise_fr(bill_ref['redevance_consommation_dh'])}</b> · "
        f"RP = <b>{format_devise_fr(bill_ref['redevance_puissance_dh'])}</b> · "
        f"RDPS = <b>{format_devise_fr(bill_ref['redevance_depassement_dh'])}</b> · "
        f"<b>Total = {format_devise_fr(total_facture_annuelle)}</b>"
    )

    html_p3_table = render_light_html_table(
        table_view,
        highlight_total_row=False,
        title=f"Tableau Récapitulatif Mensuel Détaillé (Option {active_opt_key})",
        extra_note=note_total,
    )
    st.markdown(html_p3_table, unsafe_allow_html=True)

# ==============================================================================
# PAGE 4 : COMPARAISON TARIFAIRE
# ==============================================================================
elif page == "Comparaison tarifaire":
    st.markdown("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #1e40af; margin-bottom: 2px;">Comparaison des 4 Options Tarifaires ONEE</h2>
        <span style="color: #475569; font-size: 0.95rem;">
            Évaluation comparative des options TLU, MU, CU et TCU selon le profil de consommation de CIMAT Ben Ahmed.
        </span>
    </div>
    """, unsafe_allow_html=True)

    df_b = st.session_state.billing_data
    active_opt_key_p4 = st.session_state.settings.get("option_actuelle", "CU")
    comp_res = compare_all_tariffs(df_b, get_current_ps_dict(), st.session_state.tariffs, active_opt_key_p4)

    # Tableau comparatif complet
    df_table_comp = comp_res["comparison_df"].copy()
    display_cols = ["Code", "Option Tarifaire", "Prime Fixe (DH/kW/an)", "RC (DH)", "RP (DH)", "RDPS (DH)", "Total Facture (DH)", "Écart vs Actif (DH)", "Écart (%)"]

    df_formatted = df_table_comp[display_cols].copy()
    df_formatted = df_formatted.rename(columns={
        "Écart vs Actif (DH)": "Économie vs option actuelle (DH)",
        "Écart (%)": "Économie (%)"
    })
    df_formatted["Prime Fixe (DH/kW/an)"] = df_formatted["Prime Fixe (DH/kW/an)"].apply(lambda x: format_devise_fr(x, 2))
    df_formatted["RC (DH)"] = df_formatted["RC (DH)"].apply(lambda x: format_devise_fr(x, 2))
    df_formatted["RP (DH)"] = df_formatted["RP (DH)"].apply(lambda x: format_devise_fr(x, 2))
    df_formatted["RDPS (DH)"] = df_formatted["RDPS (DH)"].apply(lambda x: format_devise_fr(x, 2))
    df_formatted["Total Facture (DH)"] = df_formatted["Total Facture (DH)"].apply(lambda x: format_devise_fr(x, 2))
    df_formatted["Économie vs option actuelle (DH)"] = df_formatted["Économie vs option actuelle (DH)"].apply(lambda x: format_devise_fr(x, 2))
    df_formatted["Économie (%)"] = df_formatted["Économie (%)"].apply(lambda x: f"{x:+.2f} %")

    active_opt_key = st.session_state.settings.get("option_actuelle", "CU")
    note_comp = (
        f"<b>* Note de lecture :</b> Une valeur positive indique une économie par rapport à l'option actuelle ({active_opt_key}) ; "
        f"une valeur négative indique un surcoût.<br/>"
        f"<b>Note sur l'intégration du dépassement de puissance :</b> {comp_res.get('note_depassement', comp_res.get('note_tableau_17_dt3', ''))}"
    )

    html_p4_table = render_light_html_table(
        df_formatted,
        best_option_code=comp_res["meilleure_option"],
        active_option_code=active_opt_key,
        code_column="Code",
        title="Synthèse Comparative des 4 Grilles Tarifaires Haute Tension",
        extra_note=note_comp,
    )
    st.markdown(html_p4_table, unsafe_allow_html=True)

    # Graphique comparatif : Barres empilées décomposées (aucun radar)
    fig_bar_p4 = go.Figure()
    t_codes = df_table_comp["Code"].tolist()
    rc_vals = df_table_comp["RC (DH)"].tolist()
    rp_vals = df_table_comp["RP (DH)"].tolist()
    rdps_vals = df_table_comp["RDPS (DH)"].tolist()

    fig_bar_p4.add_trace(go.Bar(name="Redevance Consommation (RC)", x=t_codes, y=rc_vals, marker_color="#1d4ed8"))
    fig_bar_p4.add_trace(go.Bar(name="Redevance Puissance (RP)", x=t_codes, y=rp_vals, marker_color="#3b82f6"))
    fig_bar_p4.add_trace(go.Bar(name="Dépassement (RDPS)", x=t_codes, y=rdps_vals, marker_color="#ef4444"))

    fig_bar_p4.update_layout(
        get_plotly_layout("Structure Comparative des Coûts Annuels par Option Tarifaire", height=470),
        barmode="stack",
        yaxis_title="Montant Annuel (DH)",
        legend=dict(
            orientation="h",
            y=-0.14,
            x=0.5,
            xanchor="center",
            bgcolor="rgba(255, 255, 255, 0.95)",
            bordercolor="#DBE5F1",
            borderwidth=1,
            font=dict(size=12, color="#1e293b"),
        ),
    )
    st.plotly_chart(fig_bar_p4, use_container_width=True)

# ==============================================================================
# PAGE 5 : POINTS DE BASCULE
# ==============================================================================
elif page == "Points de bascule":
    st.markdown("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #1e40af; margin-bottom: 2px;">Cartographie des Points de Bascule Tarifaire</h2>
        <span style="color: #475569; font-size: 0.95rem;">
            Identifiez l'option optimale selon la répartition du mix horaire (HP / HPL / HC) à consommation et puissances constantes.
        </span>
    </div>
    """, unsafe_allow_html=True)

    df_b = st.session_state.billing_data
    total_kwh_ref = df_b["Energie_Totale_kWh"].sum()

    tipping_data = calculate_tipping_points(
        total_kwh=total_kwh_ref,
        ps_dict=get_current_ps_dict(),
        tariffs_dict=st.session_state.tariffs,
        resolution=25,
    )

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("<h4 style='color: #1e40af; font-size: 1.05rem; margin-bottom: 6px;'>Hypothèses Méthodologiques Fixées :</h4>", unsafe_allow_html=True)
    for hyp in tipping_data["hypotheses"]:
        st.markdown(f"• <span style='font-size: 0.88rem; color: #1e293b;'>{hyp}</span>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    points_df = tipping_data["points_df"]
    color_map = {"MU": COLOR_TARIFF_MU, "TLU": COLOR_TARIFF_TLU, "CU": COLOR_TARIFF_CU, "TCU": COLOR_TARIFF_TCU}

    fig_tipping = px.scatter(
        points_df,
        x="Part_HC_pct",
        y="Part_HP_pct",
        color="Meilleure_Option",
        color_discrete_map=color_map,
        hover_data=["Part_HPL_pct", "Cout_Minimal_DH"],
        labels={
            "Part_HC_pct": "Part des Heures Creuses (HC) en %",
            "Part_HP_pct": "Part des Heures de Pointe (HP) en %",
            "Meilleure_Option": "Option Optimale",
        },
    )
    # UN SEUL TITRE : suppression de tout titre interne concurrent dans le graphique Plotly
    fig_tipping.update_layout(get_plotly_layout(title="", height=450))
    st.plotly_chart(fig_tipping, use_container_width=True)

    # Tableau des seuils analytiques précis calculés
    th_df = tipping_data["thresholds_df"].copy()
    th_display = pd.DataFrame({
        "Part HC (%)": th_df["Part_HC_pct"].apply(lambda x: f"{x:.1f} %".replace(".", ",")),
        "Seuil HP de bascule MU → TLU (%)": th_df["Seuil_HP_pct"].apply(lambda x: f"{x:.2f} %".replace(".", ",")),
        "Part HPL au seuil (%)": th_df["Part_HPL_au_seuil_pct"].apply(lambda x: f"{x:.2f} %".replace(".", ",")),
        "Option si HP < Seuil": th_df["Option_si_HP_inf"],
        "Option si HP > Seuil": th_df["Option_si_HP_sup"],
    })
    st.markdown(render_light_html_table(
        th_display,
        title="Seuils de Bascule Analytiques entre MU et TLU (HPL = 100 % − HP − HC)",
        extra_note="<b>Règle de bascule :</b> Pour chaque valeur de HC, le passage de MU à TLU s'effectue précisément au seuil HP indiqué ci-dessus (à puissances et consommation totale constantes).",
    ), unsafe_allow_html=True)

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="font-size: 0.9rem; color: #1e293b; line-height: 1.5;">
        {tipping_data["interpretation"]}
    </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# PAGE 6 : RECOMMANDATIONS & OPTIMISEUR COMBINÉ
# ==============================================================================
elif page == "Recommandations":
    st.markdown("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #1e40af; margin-bottom: 2px;">Recommandations et Optimiseur Combiné</h2>
        <span style="color: #475569; font-size: 0.95rem;">
            Plan d'action priorisé de l'audit énergétique et moteur combinant changement de tarif et report de charge.
        </span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("<h3 style='color: #1e40af; font-size: 1.15rem; margin-bottom: 12px;'>Plan d'Action de l'Étude Énergétique</h3>", unsafe_allow_html=True)

    st.markdown("""
    <div style="display: flex; flex-direction: column; gap: 12px;">
        <div style="background: #eff6ff; border-left: 5px solid #2563eb; border-radius: 8px; padding: 14px 18px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <b style="color: #1e40af; font-size: 1rem;">PRIORITÉ 2 — Étudier le passage à MU (Moyenne Utilisation)</b>
                <span class="badge-confiance badge-a-verifier">CONFIANCE : NIVEAU C</span>
            </div>
            <div style="margin-top: 6px; font-size: 0.88rem; color: #1e293b;">
                • <b>Gain estimé à valider :</b> <b>11 357,39 DH/an (8,52 % de la facture)</b>.<br/>
                • <b>Investissement :</b> <b>Nul</b> (procédure contractuelle et administrative auprès de l'ONEE).<br/>
                • <b>Prérequis :</b> Valider le relevé des index sur les factures réelles 2019 de l'ONEE.
            </div>
        </div>
        <div style="background: #fffbeb; border-left: 5px solid #d97706; border-radius: 8px; padding: 14px 18px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <b style="color: #b45309; font-size: 1rem;">PRIORITÉ 3 — Report de Charge de Pointe (HP vers HPL / HC)</b>
                <span class="badge-confiance badge-calcule">CONFIANCE : NIVEAU B / C</span>
            </div>
            <div style="margin-top: 6px; font-size: 0.88rem; color: #1e293b;">
                • <b>Gain estimé à valider :</b> <b>938 à 3 684 DH/an</b> (0,7 à 2,8 % en pourcentage de la facture CU de référence) pour 10 à 30 % de report sous l'option recommandée (MU) vers HPL ou HC.<br/>
                • <b>Investissement :</b> Limité (organisation des rotations d'ensachage, broyage ciment et stockage silos).
            </div>
        </div>
        <div style="background: #f8fafc; border-left: 5px solid #64748b; border-radius: 8px; padding: 14px 18px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <b style="color: #475569; font-size: 1rem;">NON RETENU — Ajustement des Puissances Souscrites</b>
                <span class="badge-confiance badge-calcule">CONFIANCE : NIVEAU A</span>
            </div>
            <div style="margin-top: 6px; font-size: 0.88rem; color: #1e293b;">
                • <b>Constat :</b> Marge minime (< 0,1 % de la facture). Risque de dépassement en cas d'ajustement.<br/>
                • <b>Recommandation :</b> Maintien des valeurs nominales (HP 12 kW / HPL 20 kW / HC 20 kW) avec surveillance mensuelle.
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # Optimiseur Combiné
    st.markdown("""
    <div style="margin-top: 18px; margin-bottom: 8px;">
        <h3 style='color: #1e40af; font-size: 1.15rem; margin-bottom: 4px;'>Optimiseur Combiné (Option + Report de Charge)</h3>
        <span style='font-size: 0.85rem; color: #475569;'>Teste conjointement les 4 options et les reports de charge par pas de 5 %.</span>
    </div>
    """, unsafe_allow_html=True)

    col_comb1, col_comb2 = st.columns(2)
    with col_comb1:
        max_shift = st.slider("Report maximal testé (%)", min_value=10.0, max_value=30.0, value=25.0, step=5.0, key="slider_max_shift_p6")
    with col_comb2:
        allow_ps = st.checkbox("Simulation avancée : Tester puissances souscrites ajustées", value=False, key="chk_allow_ps_p6")

    ps_candidates = None
    if allow_ps:
        ps_candidates = [
            {"HP": 11.5, "HPL": 20.0, "HC": 20.0},
            {"HP": 12.0, "HPL": 20.5, "HC": 20.0},
        ]

    comb_base_tariff = st.session_state.settings.get("option_actuelle", "CU")
    comb_res = combined_optimizer(
        billing_df=st.session_state.billing_data,
        base_tariff_key=comb_base_tariff,
        base_ps_dict=get_current_ps_dict(),
        tariffs_dict=st.session_state.tariffs,
        max_shift_pct=max_shift,
        step_pct=5.0,
        allow_ps_tuning=allow_ps,
        ps_tuning_candidates=ps_candidates,
    )

    df_comb = comb_res["scenarios_df"].head(10).copy()
    display_comb = df_comb[["Option", "Report_HP_vers_HC_pct", "Report_HP_vers_HPL_pct", "Total_Facture_DH", "Gain_Total_DH", "Gain_Total_pct", "Statut"]].copy()
    display_comb = display_comb.rename(columns={
        "Report_HP_vers_HC_pct": "Report HP → HC (%)",
        "Report_HP_vers_HPL_pct": "Report HP → HPL (%)",
        "Total_Facture_DH": "Total Facture (DH)",
        "Gain_Total_DH": "Gain Total (DH)",
        "Gain_Total_pct": "Gain Total (%)",
    })
    display_comb["Total Facture (DH)"] = display_comb["Total Facture (DH)"].apply(lambda x: format_devise_fr(x, 2))
    display_comb["Gain Total (DH)"] = display_comb["Gain Total (DH)"].apply(lambda x: format_devise_fr(x, 2))
    display_comb["Gain Total (%)"] = display_comb["Gain Total (%)"].apply(lambda x: f"{x:+.2f} %")
    display_comb["Report HP → HC (%)"] = display_comb["Report HP → HC (%)"].apply(lambda x: f"{x:.0f} %")
    display_comb["Report HP → HPL (%)"] = display_comb["Report HP → HPL (%)"].apply(lambda x: f"{x:.0f} %")

    best_sc = comb_res["meilleur_scenario"]
    note_best = (
        f"<b>Meilleur Scénario Combiné Identifié :</b> Option <b>{best_sc.get('Option', '')}</b> avec <b>{best_sc.get('Report_HP_vers_HC_pct', 0):.0f} %</b> de report vers HC.<br/>"
        f"Facture totale recalculée : <b>{format_devise_fr(best_sc.get('Total_Facture_DH', 0))}</b> "
        f"(Gain total scénario = <b>{format_devise_fr(best_sc.get('Gain_Total_DH', 0))}</b>, soit <b>{best_sc.get('Gain_Total_pct', 0):.2f} %</b>).<br/>"
        f"<i>{best_sc.get('Statut', '')}</i>"
    )

    html_comb = render_light_html_table(
        display_comb,
        best_option_code=best_sc.get("Option"),
        code_column="Option",
        is_optimizer_table=True,
        title="Top 10 des Scénarios d'Optimisation Combinés (Tarif + Report)",
        extra_note=note_best,
    )
    st.markdown(html_comb, unsafe_allow_html=True)

# ==============================================================================
# PAGE 7 : RAPPORTS (PDF, EXCEL, CSV)
# ==============================================================================
elif page == "Rapports (PDF, Excel, CSV)":
    st.markdown("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #1e40af; margin-bottom: 2px;">Rapports et Exportations Professionnels</h2>
        <span style="color: #475569; font-size: 0.95rem;">
            Exportez l'audit complet et vos simulations sous forme de rapports de simulation (PDF, Excel, CSV).
        </span>
    </div>
    """, unsafe_allow_html=True)

    df_b = st.session_state.billing_data
    saved_scenarios = load_saved_scenarios()

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("<h3 style='color: #1e40af; font-size: 1.15rem; margin-bottom: 12px;'>Téléchargement des Rapports de Simulation d'Audit</h3>", unsafe_allow_html=True)

    # Choix du scénario pour les rapports
    sim_res_for_export = st.session_state.simulation_result
    scenario_name_for_export = None

    options_sc = ["Simulation active en cours"]
    if saved_scenarios:
        options_sc += [f"Scénario sauvegardé : {s.get('nom', 'Sans nom')}" for s in saved_scenarios]
    options_sc.append("Aucun scénario simulé (rapport de référence seul)")

    selected_sc_ui = st.selectbox(
        "Scénario à documenter dans les rapports :",
        options_sc,
        index=0,
        help="Sélectionnez le scénario à inclure dans l'onglet Simulation_Report d'Excel et dans la section de simulation du PDF."
    )

    if selected_sc_ui == "Aucun scénario simulé (rapport de référence seul)":
        sim_res_for_export = None
        scenario_name_for_export = None
    elif selected_sc_ui == "Simulation active en cours":
        sim_res_for_export = st.session_state.simulation_result
        if sim_res_for_export is not None:
            opt_s = sim_res_for_export.get("option_key", "MU")
            sh_hc = sim_res_for_export.get("shift_hp_to_hc_pct", 0.0)
            sh_hpl = sim_res_for_export.get("shift_hp_to_hpl_pct", 0.0)
            scenario_name_for_export = f"Simulation active {opt_s} (Report {sh_hc:.0f}% HC, {sh_hpl:.0f}% HPL)"
    else:
        nom_sc = selected_sc_ui.replace("Scénario sauvegardé : ", "")
        found = next((s for s in saved_scenarios if s.get("nom") == nom_sc), None)
        if found:
            scenario_name_for_export = found.get("nom")
            sim_res_for_export = simulate_load_shifting(
                billing_df=df_b,
                ps_dict=found.get("ps", get_current_ps_dict()),
                tariffs_dict=st.session_state.tariffs,
                option_key=found.get("option", "MU"),
                shift_hp_to_hc_pct=float(found.get("report_hc_pct", 0.0)),
                shift_hp_to_hpl_pct=float(found.get("report_hpl_pct", 0.0)),
            )
            sim_res_for_export["nom_scenario"] = scenario_name_for_export

    col_r1, col_r2, col_r3 = st.columns(3)

    with col_r1:
        st.markdown("""
        <div style="text-align: center; padding: 18px 16px; border: 1.5px solid rgba(226, 232, 240, 0.95); border-radius: 12px; background: #ffffff; margin-bottom: 12px;">
            <div style="font-weight: 800; font-size: 1.4rem; color: #1e40af; margin-bottom: 4px;">PDF</div>
            <div style="font-weight: 800; color: #1e40af; margin-top: 4px;">Rapport de Simulation PDF</div>
            <div style="font-size: 0.8rem; color: #475569; margin-top: 4px;">Rapport de simulation haute fidélité avec charte CIMAT et synthèse exécutive.</div>
        </div>
        """, unsafe_allow_html=True)
        pdf_data = generate_pdf_audit_report(
            billing_df=df_b,
            active_tariff_key=st.session_state.settings.get("option_actuelle", "CU"),
            ps_dict=get_current_ps_dict(),
            tariffs_dict=st.session_state.tariffs,
            sim_result=sim_res_for_export,
            scenario_name=scenario_name_for_export,
        )
        st.download_button(
            "Télécharger le Rapport PDF",
            data=pdf_data,
            file_name=f"rapport_audit_cimat_{pd.Timestamp.now().strftime('%Y%m%d')}.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="dl_btn_pdf",
        )

    with col_r2:
        st.markdown("""
        <div style="text-align: center; padding: 18px 16px; border: 1.5px solid rgba(226, 232, 240, 0.95); border-radius: 12px; background: #ffffff; margin-bottom: 12px;">
            <div style="font-weight: 800; font-size: 1.4rem; color: #1e40af; margin-bottom: 4px;">EXCEL</div>
            <div style="font-weight: 800; color: #1e40af; margin-top: 4px;">Classeur Excel (5 Onglets)</div>
            <div style="font-size: 0.8rem; color: #475569; margin-top: 4px;">Données mensuelles, comparatif des 4 tarifs, report, recommandations et avertissements.</div>
        </div>
        """, unsafe_allow_html=True)
        excel_data = generate_excel_audit_workbook(
            billing_df=df_b,
            active_tariff_key=st.session_state.settings.get("option_actuelle", "CU"),
            ps_dict=get_current_ps_dict(),
            tariffs_dict=st.session_state.tariffs,
            sim_result=sim_res_for_export,
            scenario_name=scenario_name_for_export,
        )
        st.download_button(
            "Télécharger le Classeur Excel",
            data=excel_data,
            file_name=f"audit_tarifaire_cimat_{pd.Timestamp.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_btn_excel",
        )

    with col_r3:
        st.markdown("""
        <div style="text-align: center; padding: 18px 16px; border: 1.5px solid rgba(226, 232, 240, 0.95); border-radius: 12px; background: #ffffff; margin-bottom: 12px;">
            <div style="font-weight: 800; font-size: 1.4rem; color: #1e40af; margin-bottom: 4px;">CSV</div>
            <div style="font-weight: 800; color: #1e40af; margin-top: 4px;">Données en CSV Français</div>
            <div style="font-size: 0.8rem; color: #475569; margin-top: 4px;">Tableau de facturation exporté avec séparateur point-virgule et virgule décimale.</div>
        </div>
        """, unsafe_allow_html=True)
        csv_data = dataframe_to_french_csv(df_b)
        st.download_button(
            "Télécharger le Fichier CSV",
            data=csv_data,
            file_name=f"donnees_facturation_cimat_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
            key="dl_btn_csv",
        )

    st.markdown("</div>", unsafe_allow_html=True)
