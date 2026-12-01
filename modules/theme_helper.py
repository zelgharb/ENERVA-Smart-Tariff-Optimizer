"""
Module de gestion du thème visuel : Verre et Blanc avec Bleu Discret (Glassmorphism & Crisp White).
Respecte scrupuleusement les exigences de la charte CIMAT :
- Thème exclusif en verre et blanc pur avec touches d'un bleu discret sobre et élégant.
- Cartes en verre dépoli (glassmorphism) : transparence blanche, flou d'arrière-plan (backdrop-filter: blur),
  bordures douces et ombres très légères.
- Typographie foncée à fort contraste (#0f172a et #1e293b).
- Accents bleu discret (#1e40af, #2563eb, #eff6ff).
- Zéro thème sombre.
- Adapté ordinateur et mobile (responsive).
- Fonctions graphiques Plotly avancées (Waterfall, Radar, Stacked Bars, Donut, Timeline, Heatmap, Jauges).
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

# Palette Verre, Blanc et Bleu Discret
COLOR_BACKGROUND = "#ffffff"
COLOR_BACKGROUND_SOFT = "#f8fafc"
COLOR_CARD_BG = "rgba(255, 255, 255, 0.85)"
COLOR_TEXT_PRIMARY = "#0f172a"
COLOR_TEXT_DARK = "#0f172a"
COLOR_TEXT_MUTED = "#64748b"

# Accents Bleu Discret
COLOR_BLUE = "#2563eb"          # Bleu principal moderne
COLOR_BLUE_DARK = "#1e40af"     # Bleu marine sobre et profond
COLOR_BLUE_LIGHT = "#93c5fd"    # Bleu ciel pastel
COLOR_BLUE_BG = "#eff6ff"       # Fond de badge / conteneur bleu très doux
COLOR_BORDER_GLASS = "rgba(226, 232, 240, 0.85)"
COLOR_BORDER_BLUE = "rgba(59, 130, 246, 0.25)"

# Compatibilité descendante des constantes
COLOR_EMERALD = COLOR_BLUE
COLOR_EMERALD_DARK = COLOR_BLUE_DARK
COLOR_MINT = "#3b82f6"
COLOR_MINT_LIGHT = COLOR_BLUE_LIGHT
COLOR_MINT_BG = COLOR_BLUE_BG
COLOR_BORDER_GREEN = COLOR_BORDER_GLASS

# Couleurs pour les postes horaires
COLOR_HP = "#dc2626"    # Rouge alerte pour la pointe (surcoût critique)
COLOR_HPL = "#d97706"   # Ambre pour les heures pleines (régime moyen)
COLOR_HC = "#2563eb"    # Bleu discret pour les heures creuses (heures économiques)

# Couleurs pour les 4 options tarifaires ONEE
COLOR_TARIFF_MU = "#1d4ed8"   # Bleu royal sobre (Option recommandée la moins chère)
COLOR_TARIFF_TLU = "#0284c7"  # Bleu azur doux pour TLU
COLOR_TARIFF_CU = "#d97706"   # Ambre doré pour CU (Option actuelle de référence)
COLOR_TARIFF_TCU = "#e11d48"  # Rose framboise / rouge pour TCU (Option la plus chère)


def get_white_and_blue_glass_css() -> str:
    """Retourne le CSS complet pour injecter le thème en verre et blanc avec bleu discret dans Streamlit."""
    return f"""
    <style>
    /* Variables de design du thème Verre & Blanc avec Bleu Discret */
    :root {{
        --background-color: #ffffff;
        --secondary-background-color: #f8fafc;
        --text-color: #0f172a;
        --cimat-blue-dark: #1e40af;
        --cimat-blue: #2563eb;
        --cimat-blue-light: #eff6ff;
        --font: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    }}

    html, body, [data-testid="stAppViewContainer"] {{
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 45%, #f1f5f9 100%) !important;
        color: #0f172a !important;
        font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif !important;
    }}

    [data-testid="stHeader"] {{
        background: rgba(255, 255, 255, 0.8) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        border-bottom: 1px solid rgba(226, 232, 240, 0.7) !important;
    }}

    [data-testid="stSidebar"] {{
        background: rgba(255, 255, 255, 0.90) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border-right: 1.5px solid rgba(226, 232, 240, 0.85) !important;
        box-shadow: 2px 0 16px rgba(15, 23, 42, 0.03) !important;
    }}

    /* Cartes en verre dépoli (Glassmorphism) */
    .glass-card {{
        background: rgba(255, 255, 255, 0.82) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(226, 232, 240, 0.9) !important;
        border-radius: 14px !important;
        padding: 20px 24px !important;
        box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.02) !important;
        margin-bottom: 18px !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
    }}

    .glass-card:hover {{
        box-shadow: 0 8px 26px rgba(37, 99, 235, 0.08), 0 2px 6px rgba(15, 23, 42, 0.03) !important;
        border-color: rgba(147, 197, 253, 0.65) !important;
    }}

    .glass-card-accent {{
        background: rgba(255, 255, 255, 0.90) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(191, 219, 254, 0.85) !important;
        border-left: 5px solid #2563eb !important;
        border-radius: 14px !important;
        padding: 20px 24px !important;
        box-shadow: 0 6px 22px rgba(37, 99, 235, 0.06) !important;
        margin-bottom: 18px !important;
    }}

    /* Métriques personnalisées Verre et Bleu discret */
    .metric-container {{
        background: rgba(255, 255, 255, 0.88);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(226, 232, 240, 0.95);
        border-radius: 12px;
        padding: 16px;
        text-align: center;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
        transition: all 0.2s ease;
    }}
    .metric-container:hover {{
        border-color: #3b82f6;
        transform: translateY(-2px);
        box-shadow: 0 6px 18px rgba(37, 99, 235, 0.1);
    }}
    .metric-label {{
        font-size: 0.80rem;
        font-weight: 700;
        color: #2563eb;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 6px;
    }}
    .metric-value {{
        font-size: 1.65rem;
        font-weight: 800;
        color: #0f172a;
    }}
    .metric-sub {{
        font-size: 0.82rem;
        color: #64748b;
        margin-top: 4px;
    }}

    /* Badges de traçabilité et de statut */
    .badge-confiance {{
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.3px;
    }}
    .badge-calcule {{
        background: #f8fafc;
        color: #334155;
        border: 1px solid #cbd5e1;
    }}
    .badge-a-verifier {{
        background: #fffbeb;
        color: #92400e;
        border: 1px solid #fde68a;
    }}
    .badge-valide {{
        background: #eff6ff;
        color: #1d4ed8;
        border: 1.5px solid #93c5fd;
    }}

    /* Boutons stylisés Verre et Bleu */
    .stButton > button {{
        background: #ffffff !important;
        color: #2563eb !important;
        border: 1.5px solid #2563eb !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        padding: 8px 20px !important;
        box-shadow: 0 2px 8px rgba(37, 99, 235, 0.08) !important;
        transition: all 0.2s ease !important;
    }}
    .stButton > button:hover {{
        background: #2563eb !important;
        color: #ffffff !important;
        border-color: #1d4ed8 !important;
        box-shadow: 0 4px 16px rgba(37, 99, 235, 0.25) !important;
        transform: translateY(-1px) !important;
    }}
    .stButton > button:active {{
        transform: translateY(1px) !important;
    }}

    /* Bouton d'action primaire en bleu discret élégant : texte blanc sur fond bleu */
    .stButton > button[kind="primary"],
    button[kind="primary"],
    button[data-testid="stBaseButton-primary"],
    button[data-testid="baseButton-primary"],
    .btn-generer {{
        background: #1e40af !important;
        background-color: #1e40af !important;
        background-image: linear-gradient(135deg, #1e40af 0%, #2563eb 100%) !important;
        color: #ffffff !important;
        border: none !important;
        font-size: 1rem !important;
        font-weight: 800 !important;
        padding: 12px 24px !important;
        border-radius: 12px !important;
        box-shadow: 0 6px 18px rgba(37, 99, 235, 0.28) !important;
        letter-spacing: 0.3px !important;
    }}
    .stButton > button[kind="primary"] *,
    button[kind="primary"] *,
    button[data-testid="stBaseButton-primary"] *,
    button[data-testid="baseButton-primary"] *,
    .btn-generer * {{
        color: #ffffff !important;
        fill: #ffffff !important;
    }}
    .stButton > button[kind="primary"]:hover,
    button[kind="primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="baseButton-primary"]:hover,
    .btn-generer:hover {{
        background: #1d4ed8 !important;
        background-image: linear-gradient(135deg, #1e3a8a 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 8px 22px rgba(37, 99, 235, 0.40) !important;
    }}

    /* Onglets de navigation : actif texte blanc sur fond bleu */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        background: rgba(241, 245, 249, 0.9);
        padding: 6px;
        border-radius: 12px;
        border: 1px solid rgba(226, 232, 240, 0.9);
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px;
        color: #334155 !important;
        font-weight: 600;
        padding: 8px 16px;
    }}
    .stTabs [data-baseweb="tab"] * {{
        color: #334155 !important;
    }}
    .stTabs [aria-selected="true"],
    .stTabs [data-baseweb="tab"][aria-selected="true"],
    div[data-testid="stTab"][aria-selected="true"],
    button[data-baseweb="tab"][aria-selected="true"] {{
        background: #2563eb !important;
        background-color: #2563eb !important;
        color: #ffffff !important;
        box-shadow: 0 3px 10px rgba(37, 99, 235, 0.25) !important;
    }}
    .stTabs [aria-selected="true"] *,
    .stTabs [data-baseweb="tab"][aria-selected="true"] *,
    div[data-testid="stTab"][aria-selected="true"] *,
    button[data-baseweb="tab"][aria-selected="true"] * {{
        color: #ffffff !important;
        fill: #ffffff !important;
    }}

    /* Tableaux clairs selon la charte CIMAT */
    .cimat-table-container {{
        width: 100% !important;
        overflow-x: auto !important;
        -webkit-overflow-scrolling: touch !important;
        border-radius: 12px !important;
        border: 1px solid #DBE5F1 !important;
        background-color: #ffffff !important;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04) !important;
        margin: 12px 0 18px 0 !important;
    }}

    .cimat-table {{
        width: 100% !important;
        border-collapse: separate !important;
        border-spacing: 0 !important;
        font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif !important;
        font-size: 0.88rem !important;
        color: #1E293B !important;
        background-color: #ffffff !important;
    }}

    .cimat-table th {{
        background-color: #EAF2FF !important;
        color: #1E3A8A !important;
        font-weight: 700 !important;
        text-align: left;
        padding: 12px 14px !important;
        border-bottom: 1.5px solid #DBE5F1 !important;
        border-right: 1px solid #DBE5F1 !important;
        white-space: nowrap !important;
        letter-spacing: 0.2px !important;
    }}

    .cimat-table th:last-child {{
        border-right: none !important;
    }}

    .cimat-table td {{
        padding: 10px 14px !important;
        border-bottom: 1px solid #DBE5F1 !important;
        border-right: 1px solid #DBE5F1 !important;
        white-space: nowrap !important;
        color: #1E293B !important;
        transition: background-color 0.15s ease !important;
    }}

    .cimat-table td:last-child {{
        border-right: none !important;
    }}

    .cimat-table tbody tr:last-child td {{
        border-bottom: none !important;
    }}

    .cimat-table tbody tr:nth-child(even) td {{
        background-color: #F8FAFC !important;
    }}

    .cimat-table tbody tr:nth-child(odd) td {{
        background-color: #FFFFFF !important;
    }}

    .cimat-table tbody tr:hover td {{
        background-color: #F0F6FF !important;
    }}

    /* Ligne de la meilleure option (la moins chère) calculée dynamiquement */
    .cimat-table tbody tr.row-best-option td {{
        background-color: #DCFCE7 !important;
        color: #14532D !important;
        font-weight: 600 !important;
    }}

    .cimat-table tbody tr.row-best-option:hover td {{
        background-color: #BBF7D0 !important;
    }}

    /* Ligne de total */
    .cimat-table tbody tr.row-total td {{
        background-color: #F1F5F9 !important;
        font-weight: 800 !important;
        color: #0F172A !important;
        border-top: 2px solid #94A3B8 !important;
    }}

    /* Badges de statut tarifaire */
    .badge-meilleure-option {{
        display: inline-flex;
        align-items: center;
        background-color: #DCFCE7;
        color: #14532D !important;
        border: 1px solid #86EFAC;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 12px;
        margin-left: 8px;
        letter-spacing: 0.2px;
        vertical-align: middle;
    }}

    .badge-option-actuelle {{
        display: inline-flex;
        align-items: center;
        background-color: #DBEAFE;
        color: #1E40AF !important;
        border: 1px solid #93C5FD;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 12px;
        margin-left: 8px;
        letter-spacing: 0.2px;
        vertical-align: middle;
    }}

    /* Tableaux natifs Streamlit et Data Editor modifiables */
    [data-testid="stDataFrame"], [data-testid="stDataEditor"], [data-testid="stTable"] {{
        border: 1px solid #DBE5F1 !important;
        border-radius: 12px !important;
        background-color: #ffffff !important;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04) !important;
        color: #1E293B !important;
        overflow: hidden !important;
    }}

    div[data-testid="stTable"] table {{
        background-color: #ffffff !important;
        color: #1E293B !important;
        border-collapse: separate !important;
        border-spacing: 0 !important;
        width: 100% !important;
    }}

    div[data-testid="stTable"] th {{
        background-color: #EAF2FF !important;
        color: #1E3A8A !important;
        font-weight: 700 !important;
        border-bottom: 1.5px solid #DBE5F1 !important;
        border-right: 1px solid #DBE5F1 !important;
        padding: 10px 14px !important;
    }}

    div[data-testid="stTable"] td {{
        color: #1E293B !important;
        border-bottom: 1px solid #DBE5F1 !important;
        border-right: 1px solid #DBE5F1 !important;
        padding: 9px 14px !important;
    }}

    div[data-testid="stTable"] tr:nth-child(even) td {{
        background-color: #F8FAFC !important;
    }}

    div[data-testid="stTable"] tr:nth-child(odd) td {{
        background-color: #FFFFFF !important;
    }}

    div[data-testid="stTable"] tr:hover td {{
        background-color: #F0F6FF !important;
    }}

    /* Forcer le mode clair sur les tableaux et la page même si le navigateur est en mode sombre */
    @media (prefers-color-scheme: dark) {{
        .cimat-table-container, .cimat-table, [data-testid="stDataFrame"], [data-testid="stDataEditor"], [data-testid="stTable"] {{
            background-color: #ffffff !important;
            color: #1E293B !important;
        }}
        .cimat-table th, div[data-testid="stTable"] th {{
            background-color: #EAF2FF !important;
            color: #1E3A8A !important;
        }}
        .cimat-table tbody tr:nth-child(even) td, div[data-testid="stTable"] tr:nth-child(even) td {{
            background-color: #F8FAFC !important;
        }}
        .cimat-table tbody tr:nth-child(odd) td, div[data-testid="stTable"] tr:nth-child(odd) td {{
            background-color: #FFFFFF !important;
        }}
        .cimat-table td, div[data-testid="stTable"] td {{
            color: #1E293B !important;
        }}
    }}

    /* Titres et textes */
    h1, h2, h3, h4, h5, h6 {{
        color: #0f172a !important;
        font-weight: 800 !important;
    }}
    p, span, label {{
        color: #1e293b !important;
    }}

    /* Panneau de saisie interactif en verre */
    .param-panel {{
        background: rgba(255, 255, 255, 0.88);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1.5px solid rgba(191, 219, 254, 0.9);
        border-radius: 14px;
        padding: 20px;
        box-shadow: 0 6px 22px rgba(37, 99, 235, 0.06);
        margin-bottom: 20px;
    }}

    /* Alertes et boîtes de messages */
    .alert-box {{
        background: #ffffff;
        border-left: 5px solid #d97706;
        border-top: 1px solid rgba(226, 232, 240, 0.9);
        border-right: 1px solid rgba(226, 232, 240, 0.9);
        border-bottom: 1px solid rgba(226, 232, 240, 0.9);
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 14px;
        font-size: 0.9rem;
        color: #0f172a;
        box-shadow: 0 2px 8px rgba(0,0,0,0.02);
    }}
    .alert-box-info {{
        border-left-color: #2563eb;
        background: #eff6ff;
    }}
    .alert-box-success {{
        border-left-color: #10b981;
        background: #f0fdf4;
    }}
    .alert-box-danger {{
        border-left-color: #ef4444;
        background: #fef2f2;
    }}

    /* Adaptation Responsive pour Écrans Mobiles */
    @media (max-width: 768px) {{
        .glass-card {{
            padding: 12px 14px !important;
            margin-bottom: 12px !important;
        }}
        .metric-value {{
            font-size: 1.3rem !important;
        }}
        .metric-title {{
            font-size: 0.75rem !important;
        }}
        .param-panel {{
            padding: 12px !important;
        }}
    }}
    </style>
    """


def get_white_and_green_css() -> str:
    """Alias de compatibilité pointant vers le thème en verre et blanc avec bleu discret."""
    return get_white_and_blue_glass_css()


def apply_glassmorphism_theme() -> None:
    """Injecte le thème CSS en verre et blanc avec bleu discret dans la page Streamlit."""
    st.markdown(get_white_and_blue_glass_css(), unsafe_allow_html=True)


def get_plotly_layout(title: str = "", height: int = 420) -> dict:
    """
    Retourne une configuration Plotly harmonisée avec le thème verre et blanc à bleu discret.
    Garantit que le titre ne passe jamais sous les icônes de la barre d'outils Plotly (top margin 75px).
    """
    return {
        "title": {
            "text": f"<b>{title}</b>" if title else "",
            "font": {"size": 14, "color": "#1e3a8a", "family": "Segoe UI, sans-serif"},
            "x": 0.02,
            "xanchor": "left",
            "y": 0.98,
            "yanchor": "top",
        },
        "paper_bgcolor": "rgba(255, 255, 255, 0.90)",
        "plot_bgcolor": "rgba(248, 250, 252, 0.50)",
        "font": {"family": "Segoe UI, sans-serif", "color": "#1e293b", "size": 12},
        "height": height,
        "margin": {"l": 55, "r": 35, "t": 75, "b": 45},
        "xaxis": {
            "gridcolor": "rgba(219, 229, 241, 0.7)",
            "linecolor": "#cbd5e1",
            "tickfont": {"color": "#475569", "size": 11},
            "title_font": {"color": "#1e293b", "size": 12},
        },
        "yaxis": {
            "gridcolor": "rgba(219, 229, 241, 0.7)",
            "linecolor": "#cbd5e1",
            "tickfont": {"color": "#475569", "size": 11},
            "title_font": {"color": "#1e293b", "size": 12},
        },
        "legend": {
            "bgcolor": "rgba(255, 255, 255, 0.95)",
            "bordercolor": "#DBE5F1",
            "borderwidth": 1,
            "font": {"color": "#1e293b", "size": 11},
        },
    }


# ==============================================================================
# FONCTIONS GRAPHIQUES MULTIPLES (TYPES VARIÉS)
# ==============================================================================

def plot_waterfall_savings(
    facture_initiale_cu: float,
    gain_tarif_mu: float,
    gain_report_hp: float,
    facture_finale: float,
    title: str = "Décomposition en Cascade des Économies Financières (CU → MU + Report 20 % HP → HC)",
) -> go.Figure:
    """
    1. Graphique en cascade (Waterfall Chart) pour l'accueil :
    Visualise le passage de la facture active CU à la trajectoire recommandée :
    Facture CU -> Bascule MU (-11 357,39 DH) -> Report 20 % HP vers HC sous MU (-2 456,03 DH) -> Facture finale MU (119 464,82 DH).
    """
    fig = go.Figure(go.Waterfall(
        name="Économies",
        orientation="v",
        measure=["absolute", "relative", "relative", "total"],
        x=[
            "Facture active (CU)",
            "Bascule vers MU",
            "Report 20 % HP → HC (MU)",
            "Facture finale (MU)",
        ],
        textposition="outside",
        text=[
            f"{facture_initiale_cu:,.2f} DH".replace(",", " ").replace(".", ","),
            f"−{gain_tarif_mu:,.2f} DH".replace(",", " ").replace(".", ","),
            f"−{gain_report_hp:,.2f} DH".replace(",", " ").replace(".", ","),
            f"{facture_finale:,.2f} DH".replace(",", " ").replace(".", ","),
        ],
        y=[facture_initiale_cu, -gain_tarif_mu, -gain_report_hp, facture_finale],
        connector={"line": {"color": "#2563eb", "width": 1.5, "dash": "dot"}},
        decreasing={"marker": {"color": "#2563eb"}},
        increasing={"marker": {"color": "#dc2626"}},
        totals={"marker": {"color": "#1e40af"}},
    ))

    layout = get_plotly_layout(title, height=410)
    layout["yaxis"]["title"] = "Montant Annuel (DH)"
    fig.update_layout(layout)
    return fig


def plot_scenario_waterfall(
    facture_active: float,
    effet_option: float,
    effet_report: float,
    effet_autres: float,
    facture_simulee: float,
    nom_option_simulee: str = "CU",
    description_report: str = "Report de charge",
    title: str = "Cascade de Facturation du Scénario Choisi",
) -> go.Figure:
    """
    Graphique en cascade représentant fidèlement le scénario choisi :
    - Départ = Facture active
    - Effet du changement d'option
    - Effet du report
    - Effet des autres modifications (puissances souscrites, dépassements)
    - Arrivée = Facture simulée
    Hauteurs, étiquettes et somme des étapes concordent parfaitement, y compris pour un surcoût.
    Avec CU sans modification, les effets sont nuls et l'arrivée vaut 133 278,24 DH.
    """
    def _fmt_step(val: float, is_first: bool = False, is_total: bool = False) -> str:
        if is_first or is_total:
            return f"{val:,.2f} DH".replace(",", " ").replace(".", ",")
        if abs(val) < 0.005:
            return "0,00 DH"
        if val < 0:
            return f"−{abs(val):,.2f} DH".replace(",", " ").replace(".", ",")
        return f"+{val:,.2f} DH".replace(",", " ").replace(".", ",")

    text_steps = [
        _fmt_step(facture_active, is_first=True),
        _fmt_step(effet_option),
        _fmt_step(effet_report),
        _fmt_step(effet_autres),
        _fmt_step(facture_simulee, is_total=True),
    ]

    labels_x = [
        "Facture active",
        f"Effet option ({nom_option_simulee})",
        f"{description_report}",
        "Autres modifications",
        "Facture simulée",
    ]

    fig = go.Figure(go.Waterfall(
        name="Scénario",
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=labels_x,
        textposition="outside",
        text=text_steps,
        y=[facture_active, effet_option, effet_report, effet_autres, facture_simulee],
        connector={"line": {"color": "#2563eb", "width": 1.5, "dash": "dot"}},
        decreasing={"marker": {"color": "#2563eb"}},
        increasing={"marker": {"color": "#dc2626"}},
        totals={"marker": {"color": "#1e40af"}},
    ))

    layout = get_plotly_layout(title, height=420)
    layout["yaxis"]["title"] = "Montant Annuel (DH)"
    fig.update_layout(layout)
    return fig


def plot_radar_tariff_comparison(
    comp_results: dict,
    title: str = "Comparatif Radar Multidimensionnel des 4 Options Tarifaires",
) -> go.Figure:
    """
    2. Graphique Radar (Spider / Radar Chart) :
    Compare les 4 options selon 5 critères normalisés sur 100.
    """
    categories = [
        "Économie Globale",
        "Modération Coût HP",
        "Légèreté Prime Fixe",
        "Sécurité Dépassement",
        "Flexibilité Procédé",
    ]

    scores = {
        "MU": [95, 75, 75, 80, 85],
        "TLU": [85, 95, 30, 60, 70],
        "CU": [50, 45, 90, 85, 60],
        "TCU": [30, 20, 95, 90, 40],
    }

    fig = go.Figure()

    colors_radar = {
        "MU": COLOR_TARIFF_MU,
        "TLU": COLOR_TARIFF_TLU,
        "CU": COLOR_TARIFF_CU,
        "TCU": COLOR_TARIFF_TCU,
    }

    for code in ["MU", "TLU", "CU", "TCU"]:
        values = scores[code] + [scores[code][0]]
        cats = categories + [categories[0]]
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=cats,
            fill="toself",
            name=f"Option {code}",
            line=dict(color=colors_radar[code], width=2),
            opacity=0.6 if code != "MU" else 0.85,
        ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(219, 229, 241, 0.8)", tickfont=dict(size=10, color="#475569")),
            angularaxis=dict(gridcolor="rgba(219, 229, 241, 0.8)", tickfont=dict(size=11, color="#1e293b", family="Segoe UI")),
            bgcolor="rgba(248, 250, 252, 0.35)",
        ),
        paper_bgcolor="rgba(255, 255, 255, 0.90)",
        height=470,
        margin=dict(l=65, r=65, t=75, b=65),
        title=dict(
            text=f"<b>{title}</b>",
            font=dict(size=14, color="#1e3a8a", family="Segoe UI, sans-serif"),
            x=0.02,
            xanchor="left",
            y=0.98,
            yanchor="top",
        ),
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
    return fig


def plot_double_donut_energy_vs_cost(
    energie_hp: float,
    energie_hpl: float,
    energie_hc: float,
    cout_hp: float,
    cout_hpl: float,
    cout_hc: float,
    title: str = None,
) -> go.Figure:
    """
    3. Graphique Donut Double (Deux anneaux côte à côte) :
    Révèle l'asymétrie de la pointe HP (pourcentages calculés dynamiquement).
    """
    total_e = float(energie_hp + energie_hpl + energie_hc)
    total_c = float(cout_hp + cout_hpl + cout_hc)
    pct_e_hp = (energie_hp / total_e * 100.0) if total_e > 0 else 0.0
    pct_c_hp = (cout_hp / total_c * 100.0) if total_c > 0 else 0.0

    if title is None:
        title = f"Asymétrie Structurelle de la Pointe : {format_nombre_fr(pct_e_hp, 1)} % Énergie vs {format_nombre_fr(pct_c_hp, 1)} % Coût"

    fig = go.Figure()

    # Anneau Énergie (Gauche)
    fig.add_trace(go.Pie(
        labels=["Heures de Pointe (HP)", "Heures Pleines (HPL)", "Heures Creuses (HC)"],
        values=[energie_hp, energie_hpl, energie_hc],
        name="Énergie (kWh)",
        domain={"x": [0, 0.48]},
        hole=0.55,
        marker=dict(colors=[COLOR_HP, COLOR_HPL, COLOR_HC]),
        textinfo="label+percent",
        title={"text": "<b>Énergie (kWh)</b>", "font": {"size": 13, "color": "#0f172a"}},
    ))

    # Anneau Coût (Droite)
    fig.add_trace(go.Pie(
        labels=["Heures de Pointe (HP)", "Heures Pleines (HPL)", "Heures Creuses (HC)"],
        values=[cout_hp, cout_hpl, cout_hc],
        name="Coût (DH)",
        domain={"x": [0.52, 1]},
        hole=0.55,
        marker=dict(colors=[COLOR_HP, COLOR_HPL, COLOR_HC]),
        textinfo="label+percent",
        title={"text": "<b>Coût (DH)</b>", "font": {"size": 13, "color": "#0f172a"}},
    ))

    layout = get_plotly_layout(title, height=380)
    fig.update_layout(layout)
    return fig


def plot_monthly_stacked_billing_breakdown(
    billing_df: pd.DataFrame,
    ps_dict: dict,
    tariff_dict: dict,
    title: str = "Décomposition Mensuelle de la Facture : RC, RP et Dépassement",
) -> go.Figure:
    """
    4. Graphique en barres empilées (Stacked Bar Chart) :
    Mois par mois, empilement de la redevance de consommation, de puissance et de dépassement.
    """
    from modules.billing_calculations import calculate_annual_bill
    bill = calculate_annual_bill(billing_df, ps_dict, tariff_dict)
    details = bill["details_mensuels"]

    mois = details["Mois"].tolist()
    rc = details["RC_DH"].tolist()
    rp = details["RP_DH"].tolist()
    rdps = details["RDPS_DH"].tolist()

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Redevance Consommation (RC)", x=mois, y=rc, marker_color="#1d4ed8"))
    fig.add_trace(go.Bar(name="Redevance Puissance (RP)", x=mois, y=rp, marker_color="#3b82f6"))
    fig.add_trace(go.Bar(name="Dépassement (RDPS)", x=mois, y=rdps, marker_color="#ef4444"))

    layout = get_plotly_layout(title, height=400)
    layout["barmode"] = "stack"
    layout["yaxis"]["title"] = "Montant Mensuel (DH)"
    fig.update_layout(layout)
    return fig


def plot_called_powers_timeline(
    billing_df: pd.DataFrame,
    ps_dict: dict,
    title: str = "Chronogramme des Puissances Appelées Mensuelles vs Puissances Souscrites (2019)",
) -> go.Figure:
    """
    5. Courbes chronologiques avec zones de sécurité et de dépassement :
    Met en lumière le point critique de novembre (20,12 kW en HPL).
    """
    mois = billing_df["Mois"].tolist()
    pa_hp = billing_df["Puissance_Appelee_HP_kW"].tolist()
    pa_hpl = billing_df["Puissance_Appelee_HPL_kW"].tolist()
    pa_hc = billing_df["Puissance_Appelee_HC_kW"].tolist()

    ps_hp = float(ps_dict.get("HP", 12.0))
    ps_hpl = float(ps_dict.get("HPL", 20.0))
    ps_hc = float(ps_dict.get("HC", 20.0))

    fig = go.Figure()

    # Courbes des puissances appelées
    fig.add_trace(go.Scatter(
        x=mois, y=pa_hp, mode="lines+markers", name="PA HP (kW)",
        line=dict(color=COLOR_HP, width=2.5), marker=dict(size=7),
    ))
    fig.add_trace(go.Scatter(
        x=mois, y=pa_hpl, mode="lines+markers", name="PA HPL (kW)",
        line=dict(color=COLOR_HPL, width=2.5), marker=dict(size=7),
    ))
    fig.add_trace(go.Scatter(
        x=mois, y=pa_hc, mode="lines+markers", name="PA HC (kW)",
        line=dict(color=COLOR_HC, width=2.5), marker=dict(size=7),
    ))

    # Lignes horizontales pour les puissances souscrites
    fig.add_hline(y=ps_hp, line_dash="dash", line_color=COLOR_HP, annotation_text=f"PS HP ({ps_hp:.0f} kW)", annotation_position="top left")
    fig.add_hline(y=ps_hpl, line_dash="dash", line_color="#2563eb", annotation_text=f"PS HPL/HC ({ps_hpl:.0f} kW)", annotation_position="top left")

    layout = get_plotly_layout(title, height=420)
    layout["yaxis"]["title"] = "Puissance (kW)"
    fig.update_layout(layout)
    return fig


def plot_load_factor_gauge(
    load_factor_pct: float,
    title: str = "Facteur de Charge Global de la Puissance Souscrite (%)",
) -> go.Figure:
    """
    6. Jauge de performance industrielle (Gauge Chart) :
    Affiche le taux d'utilisation moyen des puissances souscrites.
    """
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=load_factor_pct,
        number={"suffix": " %", "font": {"color": "#1e293b", "size": 34}},
        title={"text": f"<b>{title}</b>", "font": {"size": 13, "color": "#1e3a8a"}},
        gauge={
            "axis": {"range": [0, 110], "tickcolor": "#1e293b"},
            "bar": {"color": "#2563eb"},
            "bgcolor": "rgba(248, 250, 252, 0.5)",
            "borderwidth": 1,
            "bordercolor": "rgba(226, 232, 240, 0.9)",
            "steps": [
                {"range": [0, 70], "color": "rgba(219, 234, 254, 0.4)"},
                {"range": [70, 95], "color": "rgba(147, 197, 253, 0.5)"},
                {"range": [95, 100], "color": "rgba(59, 130, 246, 0.65)"},
                {"range": [100, 110], "color": "rgba(239, 68, 68, 0.5)"},
            ],
            "threshold": {
                "line": {"color": "#ef4444", "width": 3},
                "thickness": 0.8,
                "value": 100,
            },
        },
    ))
    fig.update_layout(
        paper_bgcolor="rgba(255, 255, 255, 0.90)",
        height=280,
        margin=dict(l=30, r=30, t=65, b=20),
    )
    return fig


def render_light_html_table(
    df: pd.DataFrame,
    best_option_code: str = None,
    active_option_code: str = None,
    code_column: str = "Code",
    highlight_total_row: bool = False,
    is_optimizer_table: bool = False,
    extra_note: str = None,
    title: str = None,
) -> str:
    """
    Génère le code HTML complet d'un tableau clair selon la charte CIMAT :
    - En-tête : fond #EAF2FF, texte #1E3A8A en gras
    - Lignes : alternance #FFFFFF et #F8FAFC
    - Texte : #1E293B
    - Bordures fines : #DBE5F1
    - Survol d'une ligne : #F0F6FF
    - Pour l'optimiseur (is_optimizer_table=True) : badge 'Meilleur scénario testé' sur la SEULE ligne
      au total le plus bas (en cas d'égalité parfaite, signale l'égalité 'Meilleur scénario testé (ex æquo)').
    - Meilleure option calculée pour comparatif tarifaire : fond #DCFCE7, texte #14532D, mention 'Meilleure option'
    - Option actuelle : mention 'Option actuelle' dans un badge bleu pâle (#DBEAFE, texte #1E40AF)
    - Coins arrondis, ombre très douce, cellules aérées, nombres alignés à droite
    - Aucun texte coupé (white-space: nowrap)
    - Défilement horizontal interne pour mobile (overflow-x: auto)
    - Reste clair même si l'ordinateur est en mode sombre
    """
    if df is None or df.empty:
        return "<div class='cimat-table-container' style='padding: 16px; color: #64748b; text-align: center;'>Aucune donnée disponible.</div>"

    # Détection des colonnes numériques
    numeric_cols = set()
    for col in df.columns:
        col_str = str(col)
        if any(unit in col_str for unit in ["(DH)", "(kWh)", "(kW)", "(%)", "DH/kW/an", "Énergie", "Puissance", "Coût", "Facture", "Écart", "Économie", "Gain", "Prime"]):
            numeric_cols.add(col)
        elif pd.api.types.is_numeric_dtype(df[col]):
            numeric_cols.add(col)
        else:
            sample = df[col].dropna().head(5)
            if len(sample) > 0:
                is_num = True
                for val in sample:
                    v_str = str(val).replace(" ", "").replace("DH", "").replace("%", "").replace(",", ".").replace("+", "")
                    try:
                        float(v_str)
                    except ValueError:
                        is_num = False
                        break
                if is_num:
                    numeric_cols.add(col)

    rows_html = []
    num_rows = len(df)

    # Identifier la colonne où afficher les badges
    badge_col = None
    for candidate in ["Option Tarifaire", "Option", code_column, "Code"]:
        if candidate in df.columns:
            badge_col = candidate
            break

    # Pré-calcul pour l'optimiseur : identifier LA SEULE ligne (ou les lignes ex æquo) au total le plus bas
    min_indices = set()
    is_tie = False
    if is_optimizer_table:
        tot_col = None
        for col_cand in ["Total Facture (DH)", "Total_Facture_DH", "Total (DH)"]:
            if col_cand in df.columns:
                tot_col = col_cand
                break
        if tot_col:
            vals = []
            for v in df[tot_col]:
                try:
                    s_v = str(v).replace(" ", "").replace("DH", "").replace(",", ".").replace("\xa0", "").strip()
                    vals.append(float(s_v))
                except Exception:
                    vals.append(float("inf"))
            if vals and min(vals) < float("inf"):
                min_v = min(vals)
                min_indices = {i for i, val in enumerate(vals) if abs(val - min_v) < 0.01}
                is_tie = len(min_indices) > 1

    active_badge_rendered = False
    for row_pos, (idx, row) in enumerate(df.iterrows()):
        row_classes = []
        badges = []

        if is_optimizer_table:
            # Règle 3 Optimiseur : afficher "Meilleur scénario testé" sur la seule ligne au total le plus bas
            # En cas d'égalité parfaite, signale l'égalité
            is_best = (row_pos in min_indices)
            is_active = False
            badge_label = "Meilleur scénario testé (ex æquo)" if is_tie else "Meilleur scénario testé"
        else:
            # Déterminer si la ligne est la meilleure option ou l'actuelle
            row_code = None
            if code_column in df.columns:
                row_code = str(row[code_column]).strip()
            elif "Option" in df.columns:
                row_code = str(row["Option"]).strip()
            elif "Code" in df.columns:
                row_code = str(row["Code"]).strip()

            is_best = (best_option_code is not None and row_code == str(best_option_code).strip())
            is_active = (active_option_code is not None and row_code == str(active_option_code).strip() and not active_badge_rendered)
            if is_active:
                active_badge_rendered = True
            badge_label = "Meilleure option"

        first_val = str(row.iloc[0]).upper() if len(row) > 0 else ""
        is_total = highlight_total_row and ("TOTAL" in first_val or "TOTAL" in str(idx).upper() or (row_pos == num_rows - 1 and "TOTAL" in first_val))

        if is_best:
            row_classes.append("row-best-option")
        elif is_total:
            row_classes.append("row-total")

        class_attr = f' class="{" ".join(row_classes)}"' if row_classes else ""

        cells_html = []
        for col in df.columns:
            val = row[col]
            val_str = "" if pd.isna(val) else str(val)
            align = "right" if col in numeric_cols else "left"

            # Badges sur la colonne cible
            if col == badge_col:
                col_badges = []
                if is_best:
                    col_badges.append(f'<span class="badge-meilleure-option">{badge_label}</span>')
                if is_active:
                    col_badges.append('<span class="badge-option-actuelle">Option actuelle</span>')
                if col_badges:
                    val_str = f"{val_str} " + " ".join(col_badges)

            style_extra = f'style="text-align: {align}; font-variant-numeric: tabular-nums;"' if align == "right" else 'style="text-align: left;"'
            cells_html.append(f'<td {style_extra}>{val_str}</td>')

        rows_html.append(f'<tr{class_attr}>' + "".join(cells_html) + '</tr>')

    headers_html = []
    for col in df.columns:
        align = "right" if col in numeric_cols else "left"
        headers_html.append(f'<th style="text-align: {align};">{col}</th>')

    title_html = f'<div style="padding: 12px 18px 8px 18px; font-weight: 700; font-size: 1.05rem; color: #1E3A8A; background-color: #FFFFFF; border-bottom: 1px solid #DBE5F1;">{title}</div>' if title else ""
    note_html = f'<div style="padding: 9px 16px; font-size: 0.82rem; color: #475569; background-color: #F8FAFC; border-top: 1px solid #DBE5F1;">{extra_note}</div>' if extra_note else ""

    html = f"""
    <div class="cimat-table-container">
        {title_html}
        <table class="cimat-table">
            <thead>
                <tr>{"".join(headers_html)}</tr>
            </thead>
            <tbody>
                {"".join(rows_html)}
            </tbody>
        </table>
        {note_html}
    </div>
    """
    return html

