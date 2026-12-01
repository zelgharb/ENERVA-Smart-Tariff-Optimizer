"""
Module de gestion des indices de confiance et des statuts de validation des économies.
Règles d'audit :
1. Statuts : "calculé", "à vérifier", "validé".
2. Niveaux de confiance :
   - Changement d'option tarifaire : Niveau C (faute de confirmation contractuelle et de relevés réels).
   - Report de charge : Niveau B sur les montants relatifs, Niveau C sur la faisabilité industrielle.
3. Règle stricte d'intégrité :
   - Le statut "validé" exige impérativement une note de preuve textuelle (ex. référence facture, accord ONEE).
   - Si les données de base ou les paramètres changent, le statut "validé" s'annule automatiquement
     et repasse en "à vérifier".
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

CONFIDENCE_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "confidence_notes.json"

DEFAULT_CONFIDENCE_CONFIG = {
    "changement_option": {
        "titre": "Changement d'option tarifaire (vers MU)",
        "niveau_confiance": "Niveau C",
        "niveau_dt3": "C",
        "description": "Niveau C — Démarche administrative sans investissement, mais à valider sur factures réelles ONEE.",
        "description_dt3": "Niveau C — Démarche administrative sans investissement, mais à valider sur factures réelles ONEE.",
        "statut": "calculé",  # "calculé", "à vérifier", "validé"
        "note_preuve": "",
        "auteur_validation": "",
        "date_validation": "",
        "hash_donnees": "",
    },
    "report_charge": {
        "titre": "Report de charge de pointe (HP vers HPL / HC)",
        "niveau_confiance": "Niveau B / C",
        "niveau_dt3": "B / C",
        "description": "Niveau B sur les montants relatifs d'économies, Niveau C sur la faisabilité industrielle (silos, horaires d'expédition).",
        "description_dt3": "Niveau B sur les montants relatifs d'économies, Niveau C sur la faisabilité industrielle (silos, horaires d'expédition).",
        "statut": "calculé",
        "note_preuve": "",
        "auteur_validation": "",
        "date_validation": "",
        "hash_donnees": "",
    },
    "ajustement_puissance": {
        "titre": "Ajustement des puissances souscrites",
        "niveau_confiance": "Niveau A (Non retenu)",
        "niveau_dt3": "A (Non retenu)",
        "description": "Niveau A — Non retenu lors de l'audit : gisement < 0,1 % de la facture et risque accru de dépassement.",
        "description_dt3": "Niveau A — Non retenu lors de l'audit : gisement < 0,1 % de la facture et risque accru de dépassement.",
        "statut": "calculé",
        "note_preuve": "",
        "auteur_validation": "",
        "date_validation": "",
        "hash_donnees": "",
    },
}


def compute_dataset_hash(df) -> str:
    """Calcule une empreinte numérique (MD5) pour détecter toute modification des données."""
    try:
        data_str = df.to_json(orient="split")
        return hashlib.md5(data_str.encode("utf-8")).hexdigest()
    except Exception:
        return "default_hash"


def load_confidence_state() -> Dict[str, Any]:
    """Charge l'état persisté de la confiance et des notes de preuve."""
    if CONFIDENCE_DATA_FILE.exists():
        try:
            with open(CONFIDENCE_DATA_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                config = json.loads(json.dumps(DEFAULT_CONFIDENCE_CONFIG))
                config.update(saved)
                return config
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_CONFIDENCE_CONFIG))


def save_confidence_state(state: Dict[str, Any]) -> None:
    """Enregistre l'état de confiance."""
    CONFIDENCE_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIDENCE_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def check_and_invalidate_on_data_change(current_df) -> Dict[str, Any]:
    """
    Vérifie si les données ont changé par rapport à la dernière validation.
    Si les données ont changé, toute validation précédente est automatiquement annulée !
    """
    state = load_confidence_state()
    current_hash = compute_dataset_hash(current_df)
    modified = False

    for key, item in state.items():
        if item.get("statut") == "validé":
            saved_hash = item.get("hash_donnees", "")
            if saved_hash and saved_hash != current_hash:
                # Les données ont changé : annulation automatique
                item["statut"] = "à vérifier"
                item["remarque_invalidation"] = "Validation annulée automatiquement suite à une modification des données."
                modified = True

    if modified:
        save_confidence_state(state)

    return state


def update_action_confidence(
    action_key: str,
    statut: str,
    note_preuve: str = "",
    auteur: str = "",
    current_df = None,
) -> Tuple[bool, str]:
    """
    Met à jour le statut de confiance d'une action d'optimisation.
    
    Règles :
    - 'validé' nécessite obligatoirement une note de preuve non vide (au moins 10 caractères).
    - Lors de la validation, l'empreinte des données actuelles est enregistrée.
    """
    state = load_confidence_state()
    if action_key not in state:
        return False, f"Action inconnue : {action_key}"

    if statut == "validé":
        if not note_preuve or len(note_preuve.strip()) < 10:
            return False, "Le statut 'validé' exige impérativement une note de preuve circonstanciée (au moins 10 caractères)."
        data_hash = compute_dataset_hash(current_df) if current_df is not None else ""
        state[action_key]["statut"] = "validé"
        state[action_key]["note_preuve"] = note_preuve.strip()
        state[action_key]["auteur_validation"] = auteur.strip() or "Auditeur Énergétique"
        state[action_key]["hash_donnees"] = data_hash
        state[action_key]["remarque_invalidation"] = ""
    elif statut in ["calculé", "à vérifier"]:
        state[action_key]["statut"] = statut
        if note_preuve:
            state[action_key]["note_preuve"] = note_preuve.strip()
    else:
        return False, f"Statut non reconnu : {statut}"

    save_confidence_state(state)
    return True, f"Statut mis à jour avec succès : {statut}"
