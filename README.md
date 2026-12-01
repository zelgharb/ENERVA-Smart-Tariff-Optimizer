# CIMAT SMART TARIFF OPTIMIZER

Plateforme complète d'audit, de modélisation et d'optimisation de la facturation électrique ONEE Haute Tension (60 kV) pour la cimenterie **Ciments de l'Atlas (CIMAT) de Ben Ahmed**.

---

## Table des Matières
1. [Contexte et Objectif](#contexte-et-objectif)
2. [Architecture du Projet](#architecture-du-projet)
3. [Règles et Formules Tarifaires ONEE](#règles-et-formules-tarifaires-onee)
4. [Gestion des Trois États de Données](#gestion-des-trois-états-de-données)
5. [Fonctions Créatives](#fonctions-créatives)
6. [Écarts Méthodologiques et Prise en Compte du Dépassement](#écarts-méthodologiques-et-prise-en-compte-du-dépassement)
7. [Avertissements et Réserves d'Audit](#avertissements-et-réserves-daudit)
8. [Installation et Lancement](#installation-et-lancement)
9. [Validation par Suite de Tests (pytest)](#validation-par-suite-de-tests-pytest)

---

## 1. Contexte et Objectif
Dans le cadre de l'audit énergétique industriel de l'usine CIMAT Ben Ahmed (settat, Maroc), l'alimentation électrique s'effectue au niveau de tension **Haute Tension (60 kV)** selon le barème de l'Office National de l'Électricité et de l'Eau Potable (ONEE).

Le site dispose d'une puissance souscrite contractuelle de :
- **Heures de Pointe (HP) :** 12 kW
- **Heures Pleines (HPL) :** 20 kW
- **Heures Creuses (HC) :** 20 kW

L'objectif de l'application est d'offrir un outil d'aide à la décision sans chatbot ni apprentissage automatique (machine learning) :
- Évaluer et comparer instantanément les 4 options tarifaires ONEE (**CU, MU, TLU, TCU**).
- Simuler l'effacement de pointe (report de charge HP vers HPL ou HC).
- Garantir une traçabilité rigoureuse des économies (indices de confiance, preuves documentées).
- Exporter des rapports exécutifs professionnels de simulation (PDF, Excel, CSV).

---

## 2. Architecture du Projet
Le projet suit une séparation stricte des responsabilités :

```text
climat_zineb/
├── app.py                     # Interface utilisateur Streamlit (7 pages, Thème Verre et Blanc avec Bleu discret, Panneau interactif)
├── requirements.txt           # Dépendances Python
├── README.md                  # Documentation technique complète en français
├── DT2_Mesurer.pdf            # Dossier technique de référence (Mesurer)
├── DT3_Analyser.pdf            # Dossier technique de référence (Analyser)
├── docs/                      # Dossier de sauvegarde des documents techniques
│   ├── DT2_Mesurer.pdf
│   └── DT3_Analyser.pdf
├── data/
│   ├── baseline_data.py       # Référentiel initial 2019 immuable et persistance
│   ├── active_billing_data.json # Données actives persistées
│   ├── active_tariffs.json    # Tarifs modifiables persistés
│   ├── active_settings.json   # Paramètres contractuels persistés
│   ├── saved_scenarios.json   # Scénarios nommés sauvegardés
│   └── confidence_notes.json  # Traçabilité des validations et notes de preuve
├── modules/
│   ├── billing_calculations.py# Moteur de calcul strict ONEE (RC, RP, RDPS, Ppond)
│   ├── tariff_optimizer.py    # Comparaison des options, report de charge, points de bascule
│   ├── confidence_manager.py  # Niveaux de confiance et invalidation automatique
│   ├── data_validation.py     # Contrôle qualité (rejet des négatifs, doublons, formats)
│   ├── report_generator.py    # Générateurs PDF (ReportLab), Excel (openpyxl), CSV
│   └── theme_helper.py        # Thème Verre & Blanc à Bleu discret et graphiques multiples (Waterfall, Radar, Donut, Timeline, Jauges)
└── tests/
    └── test_cimat_tariff_optimizer.py # Suite de tests automatisés unitaire et d'intégration (pytest)
```

---

## 3. Règles et Formules Tarifaires ONEE

### A. Puissance réduite pondérée ($P_{pond}$)
Sans tri préalable des puissances ($PS_1 = HP$, $PS_2 = HPL$, $PS_3 = HC$) :
$$P_{pond} = PS_1 + 0{,}6 \times (PS_2 - PS_1) + 0{,}4 \times (PS_3 - PS_2)$$
*Pour $PS = (12, 20, 20)$ kW, $P_{pond} = 12 + 0{,}6 \times 8 + 0{,}4 \times 0 = 16{,}80\text{ kW}$.*

**Règle contractuelle :** L'ONEE impose la clause $PS_{HP} \le PS_{HPL} \le PS_{HC}$. Si cette condition est violée, l'application affiche l'avertissement *"règle contractuelle à vérifier"* et exclut le cas de l'optimiseur.

### B. Redevance de Puissance ($RP$)
$$RP_{\text{annuelle}} = P_f \times P_{pond} \quad ; \quad RP_{\text{mensuelle}} = \frac{RP_{\text{annuelle}}}{12}$$

### C. Redevance de Consommation ($RC$)
$$RC_{\text{mensuelle}} = E_{HP} \times p_{HP} + E_{HPL} \times p_{HPL} + E_{HC} \times p_{HC}$$
$$RC_{\text{annuelle}} = \sum_{m=1}^{12} RC_{\text{mensuelle}}$$

### D. Redevance de Dépassement de Puissance Souscrite ($RDPS$)
$$RDPS_{\text{mensuelle}} = \left(\frac{1{,}5 \times P_f}{12}\right) \times \sum_{\text{poste} \in \{HP, HPL, HC\}} \max(0, PA_{\text{poste}} - PS_{\text{poste}})$$
$$RDPS_{\text{annuelle}} = \sum_{m=1}^{12} RDPS_{\text{mensuelle}}$$

### E. Total Annuel Facturé
$$\text{Total} = RC + RP + RDPS$$
*(Calcul sans arrondi intermédiaire ; arrondi monétaire à deux décimales uniquement à l'affichage).*

---

## 4. Gestion des Trois États de Données
1. **Données Initiales (2019) :** Référence historique immuable de l'audit de référence (153 423,52 kWh et 133 278,24 DH en CU). Ne peuvent jamais être altérées.
2. **Données Actives :** Données en cours d'exploitation par l'usine, enregistrées et conservées en local (`data/active_billing_data.json`) après chaque redémarrage de la machine.
3. **Données Simulées :** Données temporaires ou scénarios nommés explorant des options ou reports de charge. Ne remplacent jamais les données actives sans confirmation explicite de l'utilisateur.

---

## 5. Fonctions Créatives

### 1. Indice de Confiance et Traçabilité des Preuves
- Chaque action d'économie dispose d'un statut : `calculé`, `à vérifier` ou `validé`.
- Niveaux de confiance d'audit intégrés :
  - **Changement d'option :** Niveau **C** (à confirmer auprès de l'ONEE).
  - **Report de charge :** Niveau **B** sur les montants relatifs, Niveau **C** sur la faisabilité industrielle.
- **Règle d'intégrité absolue :** Le statut `validé` exige une note de preuve textuelle (minimum 10 caractères) et associe l'empreinte MD5 des données. Dès que les données ou puissances sont modifiées, la validation s'annule automatiquement.

### 2. Points de Bascule (Tipping Points)
Carte interactive 2D montrant la frontière de rentabilité des 4 options tarifaires selon la répartition du mix (% HP, % HPL, % HC) à consommation totale constante (153 423,52 kWh) et puissances constantes.

### 3. Optimiseur Combiné
Explore conjointement l'option tarifaire et les pourcentages de report de charge de pointe (par pas de 5 %), en recalculant l'intégralité de la facture. **Les gains calculés séparément ne sont jamais additionnés arithmétiquement.**

### 4. Panneau Interactif & Bouton « Générer les résultats économiques »
Un espace dédié permet à l'utilisateur de modifier à tout moment les puissances souscrites, l'option tarifaire, les curseurs d'effacement de pointe et les grilles tarifaires, puis de cliquer sur le bouton **« Générer les résultats économiques »** pour déclencher le recalcul instantané et actualiser tous les tableaux et graphiques.

### 5. Multiples Types de Graphiques Intégrés
L'application propose une grande variété de représentations visuelles adaptées aux audits énergétiques :
- **Graphique en cascade (Waterfall) :** Décomposition pas-à-pas des gains financiers (CU → MU → Report HP → Facture finale).
- **Graphique Radar (Toile d'araignée) :** Profil multicritère des 4 options (Économie, Coût HP, Prime fixe, Sécurité, Flexibilité).
- **Graphique Donut Double :** Mise en évidence de l'asymétrie structurelle (Part Énergie vs Part Coût par poste).
- **Barres empilées et groupées :** Décomposition mensuelle des charges (RC, RP, RDPS) et confrontation des 4 options.
- **Chronogramme avec seuils d'alerte :** Puissances appelées mensuelles vs seuils souscrits (12 kW et 20 kW).
- **Carte Thermique 2D (Heatmap) :** Zones d'optimalité tarifaire selon le mix horaire HP/HC/HPL.
- **Jauge industrielle (Gauge Chart) :** Taux de charge et facteur d'utilisation des puissances souscrites.

---

## 6. Écarts Méthodologiques et Prise en Compte du Dépassement
Les premières estimations d'audit présentaient les totaux des 4 options hors redevance de dépassement (RDPS) :
- TLU : 125 011 DH
- MU : 121 908 DH
- CU : 133 272 DH
- TCU : 139 579 DH

En intégrant le dépassement contractuel effectif de novembre ($PA_{HPL} = 20{,}12\text{ kW}$ pour 20 kW souscrits, soit $0{,}12\text{ kW}$ de dépassement), les montants réels exacts calculés par le moteur sont :
- **CU (référence) :** $RC = 126\,265{,}20\text{ DH}$ ; $RP = 7\,006{,}78\text{ DH}$ ; $RDPS = 6{,}26\text{ DH}$ $\rightarrow$ **$133\,278{,}24\text{ DH}$**
- **MU (recommandée) :** $RC = 107\,867{,}64\text{ DH}$ ; $RP = 14\,040{,}67\text{ DH}$ ; $RDPS = 12{,}54\text{ DH}$ $\rightarrow$ **$121\,920{,}85\text{ DH}$** (Gain = **11 357,39 DH**, soit **8,52 %**)
- **TLU :** $RC = 89\,950{,}34\text{ DH}$ ; $RP = 35\,060{,}93\text{ DH}$ ; $RDPS = 31{,}30\text{ DH}$ $\rightarrow$ **$125\,042{,}57\text{ DH}$**
- **TCU :** $RC = 133\,363{,}29\text{ DH}$ ; $RP = 6\,216{,}15\text{ DH}$ ; $RDPS = 5{,}55\text{ DH}$ $\rightarrow$ **$139\,584{,}99\text{ DH}$**

---

## 7. Avertissements et Réserves d'Audit
1. **Énergies reconstituées :** Les énergies mensuelles ont été reconstituées par $E = PA \times \text{jours} \times \text{heures/poste}$ en supposant une puissance constante. Elles doivent être formellement confirmées par les relevés d'index réels des factures ONEE.
2. **Échelle et Unités (kW vs MW) :** Les puissances facturées (~20 unités) sont inférieures aux 221,27 kW mesurés sur les départs P11–P17.
3. **Durée d'utilisation indicative (~7 625 h) :** Bien que supérieure au seuil contractuel de 6 000 h de TLU, l'option MU s'avère la plus économique en raison du poids de la prime fixe de TLU. L'accès aux options doit être validé avec l'ONEE.
4. **Facteur de puissance :** Faute de données de $\cos \varphi$ mensuelles, la pénalité pour énergie réactive n'est pas modélisée.
5. **Faisabilité du report :** Le report d'énergie de pointe dépend des contraintes d'ensachage et de stockage des silos.

---

## 8. Installation et Lancement

### Prérequis
- Python 3.10, 3.11 ou 3.12
- Environnement virtuel recommandé

### Installation des dépendances
```bash
cd /home/zelgharb/climat_zineb
pip install -r requirements.txt
```

### Lancement de l'application Streamlit
```bash
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

---

## 9. Validation par Suite de Tests (pytest)
Une suite complète de tests unitaires et d'intégration garantit la tolérance numérique stricte (0,01) et la conformité au cahier des charges :

```bash
pytest tests/test_cimat_tariff_optimizer.py -v
```

Tous les tests valident :
- Rejet strict des valeurs négatives, non numériques, colonnes manquantes et mois en double.
- Conformité de la facture CU de référence : $RC = 126\,265{,}20$, $RP = 7\,006{,}78$, $RDPS = 6{,}26$, $\text{Total} = 133\,278{,}24\text{ DH}$.
- Bilan des options MU ($121\,920{,}85$), TLU ($125\,042{,}57$), TCU ($139\,584{,}99$).
- Économie MU vs CU : **11 357,39 DH (8,52 %)**.
- Simulation de report 20 % HP vers HC : Gain RC CU = **3 881,60 DH** ; Gain RC MU = **2 456,03 DH** ; Total MU avec report et RDPS inchangé = **119 464,82 DH**.
- Conservation stricte des kWh totaux ($153\,423{,}52\text{ kWh}$) et immuabilité des données initiales.
