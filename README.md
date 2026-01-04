# ⚡ Metals Arbitrage Dashboard

Dashboard de trading spécialisé dans l'arbitrage de corrélation pour les métaux (Or, Argent, Platine, Palladium, Cuivre).

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🎯 Fonctionnalités

- **Matrice de Corrélation** : Heatmap des corrélations sur 24h entre métaux
- **Performance Relative** : Graphique avec tous les prix indexés à 100
- **Alertes d'Arbitrage** : Détection automatique via Z-Score (±2σ)
- **Analyse Lead-Lag** : Identification des métaux leaders/retardataires
- **Interface Dark Mode** : Design type Bloomberg/TradingView

## 📦 Installation

### 1. Cloner ou télécharger le projet

```bash
cd C:/Users/Public/metals_arbitrage_dashboard
```

### 2. Créer un environnement virtuel (recommandé)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

## 🚀 Exécution

```bash
streamlit run app.py
```

Le dashboard s'ouvrira automatiquement dans votre navigateur à l'adresse :
**http://localhost:8501**

## 📊 Interface

### Prix en Temps Réel
Affiche les prix actuels des 5 métaux avec leur variation en pourcentage.

### Matrice de Corrélation
- Valeurs proches de **+1** (vert) : forte corrélation positive
- Valeurs proches de **-1** (rouge) : forte corrélation négative
- Valeurs proches de **0** : pas de corrélation

### Signaux d'Arbitrage
Le système génère des alertes quand un ratio s'écarte de plus de 2 écart-types (configurable) de sa moyenne mobile :

- 🟢 **ACHAT** : Le métal "retardataire" est sous-évalué
- 🔴 **VENTE** : Le métal "leader" est sur-évalué

### Analyse Lead-Lag
Identifie quel métal anticipe les mouvements d'un autre :
- Valeur **positive** : le métal en ligne précède le métal en colonne
- Valeur **négative** : le métal en ligne suit le métal en colonne

## ⚙️ Configuration

Dans la sidebar, vous pouvez ajuster :
- **Rafraîchissement** : Fréquence de mise à jour (5-60 secondes)
- **Seuil Z-Score** : Sensibilité des alertes (1.0 à 3.0)
- **Fenêtre d'analyse** : Période de données (1 à 72 heures)

## 🔧 Architecture Technique

```
metals_arbitrage_dashboard/
├── app.py              # Application principale Streamlit
├── requirements.txt    # Dépendances Python
└── README.md          # Documentation
```

### Classes principales :

- `DataFetcher` : Récupération des données (API Pyth Network + fallback simulation)
- `ArbitrageAnalytics` : Calculs statistiques (corrélation, Z-Score, lead-lag)
- `DashboardVisualizer` : Génération des graphiques Plotly

## 📈 Stratégie d'Arbitrage

La stratégie repose sur le **mean reversion** des ratios entre métaux :

1. Calculer le ratio entre deux métaux (ex: Or/Argent)
2. Calculer la moyenne mobile (MA20) et l'écart-type
3. Si le ratio actuel > MA + 2σ → **Vendre le leader, Acheter le retardataire**
4. Si le ratio actuel < MA - 2σ → **Acheter le leader, Vendre le retardataire**

## ⚠️ Avertissement

Ce dashboard est fourni à des fins **éducatives uniquement**. Le trading de métaux précieux comporte des risques significatifs. Faites toujours vos propres recherches avant de prendre des décisions d'investissement.

## 📝 Notes

- Les données sont simulées avec des corrélations réalistes pour la démonstration
- L'API Pyth Network est utilisée pour les prix réels quand disponible
- Les prix de base reflètent les valorisations estimées pour janvier 2026

## 🔗 Ressources

- [Documentation Streamlit](https://docs.streamlit.io/)
- [Pyth Network API](https://pyth.network/)
- [Plotly Documentation](https://plotly.com/python/)
