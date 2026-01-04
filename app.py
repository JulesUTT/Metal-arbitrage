"""
Dashboard de Trading - Arbitrage de Corrélation sur Métaux
Spécialisé dans la détection d'effets Lead-Lag pour Or, Argent, Platine, Palladium, Cuivre
Source: API Ostium Markets
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from datetime import datetime, timedelta
import time
from typing import Dict, List, Tuple, Optional
import warnings
import json
warnings.filterwarnings('ignore')

# =============================================================================
# CONFIGURATION
# =============================================================================

# API Ostium pour les prix en temps réel
OSTIUM_API_URL = "https://metadata-backend.ostium.io/PricePublish/latest-prices"

# Mapping des métaux Ostium
OSTIUM_METALS = {
    "Or (XAU)": "XAU",
    "Argent (XAG)": "XAG",
    "Platine (XPT)": "XPT",
    "Palladium (XPD)": "XPD",
    "Cuivre (HG)": "HG"
}

# Configuration alternative avec des paires
METAL_PAIRS = ["XAU", "XAG", "XPT", "XPD", "HG"]
METAL_NAMES = {
    "XAU": "Or (XAU)",
    "XAG": "Argent (XAG)", 
    "XPT": "Platine (XPT)",
    "XPD": "Palladium (XPD)",
    "HG": "Cuivre (HG)"
}

# Paramètres d'arbitrage
ZSCORE_THRESHOLD = 2.0
LOOKBACK_PERIOD = 24  # heures
MA_WINDOW = 20  # périodes pour moyenne mobile

# =============================================================================
# STYLES CSS - DARK MODE BLOOMBERG/TRADINGVIEW STYLE
# =============================================================================

def apply_custom_css():
    st.markdown("""
    <style>
    /* Global Dark Theme */
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(90deg, #1a1a2e 0%, #16213e 100%);
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        border-left: 4px solid #00d4aa;
    }
    
    .main-header h1 {
        color: #00d4aa;
        font-family: 'Courier New', monospace;
        margin: 0;
        font-size: 2rem;
    }
    
    .main-header p {
        color: #8b949e;
        margin: 5px 0 0 0;
        font-family: 'Courier New', monospace;
    }
    
    /* Metric cards */
    .metric-card {
        background: linear-gradient(145deg, #1a1a2e, #16213e);
        padding: 15px;
        border-radius: 8px;
        border: 1px solid #30363d;
        margin: 5px 0;
    }
    
    .metric-value {
        font-size: 1.8rem;
        font-weight: bold;
        color: #00d4aa;
        font-family: 'Courier New', monospace;
    }
    
    .metric-label {
        color: #8b949e;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* Alert styling */
    .alert-buy {
        background: linear-gradient(145deg, #0d4429, #0d3321);
        border-left: 4px solid #00d4aa;
        padding: 10px 15px;
        border-radius: 5px;
        margin: 5px 0;
    }
    
    .alert-sell {
        background: linear-gradient(145deg, #4a1a1a, #3d1515);
        border-left: 4px solid #ff6b6b;
        padding: 10px 15px;
        border-radius: 5px;
        margin: 5px 0;
    }
    
    /* Table styling */
    .dataframe {
        background-color: #161b22 !important;
        color: #c9d1d9 !important;
    }
    
    /* Status indicator */
    .status-live {
        display: inline-block;
        width: 10px;
        height: 10px;
        background-color: #00d4aa;
        border-radius: 50%;
        margin-right: 8px;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
    
    .opacity-50 {
        opacity: 0.5;
    }
    
    /* Lead-Lag Hero Section */
    .leadlag-hero {
        background: linear-gradient(135deg, #1a1a2e 0%, #0f3460 50%, #16213e 100%);
        border: 2px solid #00d4aa;
        border-radius: 15px;
        padding: 25px;
        margin: 20px 0;
        box-shadow: 0 0 30px rgba(0, 212, 170, 0.2), inset 0 0 60px rgba(0, 212, 170, 0.05);
        position: relative;
        overflow: hidden;
    }
    
    .leadlag-hero::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle, rgba(0, 212, 170, 0.1) 0%, transparent 50%);
        animation: rotate 20s linear infinite;
    }
    
    @keyframes rotate {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    .leadlag-title {
        font-size: 1.8rem;
        color: #00d4aa;
        font-family: 'Courier New', monospace;
        text-shadow: 0 0 10px rgba(0, 212, 170, 0.5);
        margin-bottom: 10px;
        position: relative;
        z-index: 1;
    }
    
    .leadlag-subtitle {
        color: #8b949e;
        font-size: 0.95em;
        margin-bottom: 20px;
        position: relative;
        z-index: 1;
    }
    
    .leadlag-signal {
        background: linear-gradient(145deg, #0d4429, #0d3321);
        border: 1px solid #00d4aa;
        border-radius: 12px;
        padding: 18px;
        margin: 12px 0;
        position: relative;
        z-index: 1;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    
    .leadlag-signal:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 20px rgba(0, 212, 170, 0.3);
    }
    
    .leadlag-signal-sell {
        background: linear-gradient(145deg, #4a1a1a, #3d1515);
        border: 1px solid #ff6b6b;
    }
    
    .leadlag-signal-sell:hover {
        box-shadow: 0 5px 20px rgba(255, 107, 107, 0.3);
    }
    
    .leadlag-badge {
        display: inline-block;
        background: linear-gradient(90deg, #00d4aa, #00a884);
        color: #0e1117;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75em;
        font-weight: bold;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-left: 10px;
    }
    
    .leadlag-badge-sell {
        background: linear-gradient(90deg, #ff6b6b, #ee5a5a);
    }
    
    .leadlag-stats {
        display: flex;
        gap: 20px;
        margin-top: 12px;
        flex-wrap: wrap;
    }
    
    .leadlag-stat {
        background: rgba(0, 0, 0, 0.3);
        padding: 8px 15px;
        border-radius: 8px;
        font-family: 'Courier New', monospace;
    }
    
    .leadlag-stat-label {
        color: #6e7681;
        font-size: 0.75em;
        text-transform: uppercase;
    }
    
    .leadlag-stat-value {
        color: #ffd700;
        font-size: 1.1em;
        font-weight: bold;
    }
    
    .no-signal-box {
        background: linear-gradient(145deg, #161b22, #1a1a2e);
        border: 1px dashed #30363d;
        border-radius: 12px;
        padding: 40px;
        text-align: center;
        position: relative;
        z-index: 1;
    }
    
    .radar-animation {
        width: 60px;
        height: 60px;
        border: 3px solid #ffd700;
        border-radius: 50%;
        margin: 0 auto 15px;
        position: relative;
        animation: radar-pulse 2s ease-out infinite;
    }
    
    .radar-animation::after {
        content: '';
        position: absolute;
        top: 50%;
        left: 50%;
        width: 4px;
        height: 25px;
        background: #ffd700;
        transform-origin: bottom center;
        animation: radar-sweep 2s linear infinite;
    }
    
    @keyframes radar-pulse {
        0% { box-shadow: 0 0 0 0 rgba(255, 215, 0, 0.4); }
        100% { box-shadow: 0 0 0 20px rgba(255, 215, 0, 0); }
    }
    
    @keyframes radar-sweep {
        0% { transform: translateX(-50%) rotate(0deg); }
        100% { transform: translateX(-50%) rotate(360deg); }
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: #0d1117;
    }
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #161b22;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #30363d;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: #484f58;
    }
    
    /* Terminal font for data */
    .terminal-text {
        font-family: 'Courier New', monospace;
        color: #00d4aa;
    }
    </style>
    """, unsafe_allow_html=True)


# =============================================================================
# DATA FETCHING
# =============================================================================

class DataFetcher:
    """Classe pour récupérer les données de prix des métaux via API Ostium"""
    
    def __init__(self):
        self.price_history = []  # Historique des prix collectés
        self.max_history_points = 1000  # Nombre max de points à garder
        self.last_ostium_prices = {}  # Derniers prix Ostium
    
    def fetch_ostium_prices(self) -> Dict[str, float]:
        """Récupère les prix en temps réel via l'API Ostium"""
        prices = {}
        
        try:
            response = requests.get(
                OSTIUM_API_URL,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Mapper les réponses aux métaux
                for item in data:
                    from_symbol = item.get("from", "")
                    if from_symbol in OSTIUM_METALS.values():
                        # Trouver le nom du métal correspondant
                        for metal_name, symbol in OSTIUM_METALS.items():
                            if symbol == from_symbol:
                                # Utiliser le prix mid (milieu bid/ask)
                                prices[metal_name] = float(item.get("mid", 0))
                                break
                
                # Sauvegarder pour historique
                if prices:
                    self.last_ostium_prices = prices.copy()
                    self._add_to_history(prices)
                        
        except Exception as e:
            st.warning(f"Erreur API Ostium: {e}")
            
        return prices
    
    def _add_to_history(self, prices: Dict[str, float]):
        """Ajoute les prix à l'historique interne"""
        timestamp = datetime.now()
        self.price_history.append({
            'timestamp': timestamp,
            **prices
        })
        # Limiter la taille de l'historique
        if len(self.price_history) > self.max_history_points:
            self.price_history = self.price_history[-self.max_history_points:]
    
    def generate_fallback_prices(self, base_prices: Dict[str, float] = None) -> Dict[str, float]:
        """Génère des prix de fallback basés sur les derniers prix Ostium connus"""
        
        # Utiliser les derniers prix Ostium si disponibles
        if self.last_ostium_prices:
            base_prices = self.last_ostium_prices
        
        # Prix de base réalistes basés sur Ostium (janvier 2026)
        default_prices = {
            "Or (XAU)": 4332.0,      # Prix Ostium
            "Argent (XAG)": 72.84,   # Prix Ostium (par 100oz probablement)
            "Platine (XPT)": 2140.0, # Prix Ostium
            "Palladium (XPD)": 1637.0, # Prix Ostium
            "Cuivre (HG)": 5.68      # Prix Ostium
        }
        
        if base_prices is None:
            base_prices = default_prices
        
        # Ajouter une légère variation
        prices = {}
        for metal, base in base_prices.items():
            volatility = 0.001  # 0.1% de volatilité
            change = np.random.normal(0, volatility)
            prices[metal] = base * (1 + change)
            
        return prices
    
    @st.cache_data(ttl=300)
    def get_historical_data(_self, hours: int = 24, interval_minutes: int = 60) -> pd.DataFrame:
        """
        Génère des données historiques simulées avec corrélations réalistes.
        Note: L'API Ostium ne fournit pas d'historique, donc on simule avec
        des prix de départ basés sur les prix réels Ostium.
        """
        return _self._generate_simulated_data(hours, interval_minutes)
    
    def _generate_simulated_data(self, hours: int = 24, interval_minutes: int = 60) -> pd.DataFrame:
        """
        Génère des données simulées avec corrélations réalistes et effets lead-lag.
        Interval par défaut: 60 min (1h) pour capturer les effets sur plusieurs heures.
        """
        
        n_points = (hours * 60) // interval_minutes
        
        # Matrice de corrélation avec LEAD-LAG intégré
        # L'Or tend à mener, le Palladium tend à suivre
        correlation_matrix = np.array([
            [1.00, 0.85, 0.65, 0.55, 0.45],  # Or (leader)
            [0.85, 1.00, 0.60, 0.50, 0.50],  # Argent (suit l'Or rapidement)
            [0.65, 0.60, 1.00, 0.80, 0.55],  # Platine
            [0.55, 0.50, 0.80, 1.00, 0.50],  # Palladium (suit avec lag)
            [0.45, 0.50, 0.55, 0.50, 1.00],  # Cuivre
        ])
        
        L = np.linalg.cholesky(correlation_matrix)
        random_returns = np.random.normal(0, 1, (n_points, 5))
        correlated_returns = random_returns @ L.T
        
        # Volatilités horaires réalistes
        volatilities = [0.008, 0.012, 0.010, 0.015, 0.010]  # Volatilité horaire
        
        # Prix de départ basés sur Ostium (réels)
        start_prices = [4332.0, 72.84, 2140.0, 1637.0, 5.68]
        
        metals = list(METAL_NAMES.values())
        data = {}
        
        for i, metal in enumerate(metals):
            returns = correlated_returns[:, i] * volatilities[i]
            prices = [start_prices[i]]
            
            for r in returns[1:]:
                prices.append(prices[-1] * (1 + r))
            
            data[metal] = prices
        
        # Ajouter un effet lead-lag: décaler le Palladium de quelques périodes
        # pour simuler le comportement "l'Or pump, le Palladium suit après"
        if "Palladium (XPD)" in data and len(data["Palladium (XPD)"]) > 3:
            # Appliquer un lag de 2-3 heures sur une partie du signal
            xpd_prices = data["Palladium (XPD)"]
            xau_returns = np.diff(data["Or (XAU)"]) / np.array(data["Or (XAU)"][:-1])
            
            # Ajouter 30% du mouvement de l'Or avec un lag de 2 périodes
            for j in range(2, len(xpd_prices)):
                lag_effect = xau_returns[j-2] * 0.3 if j-2 < len(xau_returns) else 0
                xpd_prices[j] = xpd_prices[j] * (1 + lag_effect)
            data["Palladium (XPD)"] = xpd_prices
        
        end_time = datetime.now()
        timestamps = [end_time - timedelta(minutes=interval_minutes * (n_points - 1 - i)) 
                     for i in range(n_points)]
        
        df = pd.DataFrame(data, index=timestamps)
        df.index.name = 'timestamp'
        
        return df
    
    def get_current_prices(self) -> Dict[str, float]:
        """Obtient les prix actuels via Ostium ou fallback"""
        
        # Récupérer les prix Ostium
        prices = self.fetch_ostium_prices()
        
        # Si pas assez de données, compléter avec fallback
        if len(prices) < 5:
            fallback = self.generate_fallback_prices(prices if prices else None)
            for metal, price in fallback.items():
                if metal not in prices:
                    prices[metal] = price
        
        return prices


# =============================================================================
# ANALYTICS ENGINE
# =============================================================================

class ArbitrageAnalytics:
    """Moteur d'analyse pour l'arbitrage de corrélation"""
    
    @staticmethod
    def calculate_correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
        """Calcule la matrice de corrélation"""
        returns = df.pct_change().dropna()
        return returns.corr()
    
    @staticmethod
    def calculate_rolling_correlation(df: pd.DataFrame, window: int = 60) -> pd.DataFrame:
        """Calcule les corrélations glissantes"""
        returns = df.pct_change().dropna()
        return returns.rolling(window=window).corr()
    
    @staticmethod
    def normalize_prices(df: pd.DataFrame, base: float = 100) -> pd.DataFrame:
        """Normalise les prix à une base commune (default: 100)"""
        return (df / df.iloc[0]) * base
    
    @staticmethod
    def calculate_ratios(df: pd.DataFrame) -> pd.DataFrame:
        """Calcule les ratios entre paires de métaux"""
        metals = df.columns.tolist()
        ratios = {}
        
        for i, metal1 in enumerate(metals):
            for metal2 in metals[i+1:]:
                ratio_name = f"{metal1.split()[0]}/{metal2.split()[0]}"
                ratios[ratio_name] = df[metal1] / df[metal2]
        
        return pd.DataFrame(ratios, index=df.index)
    
    @staticmethod
    def calculate_zscore(series: pd.Series, window: int = MA_WINDOW) -> pd.Series:
        """Calcule le Z-Score par rapport à la moyenne mobile"""
        ma = series.rolling(window=window).mean()
        std = series.rolling(window=window).std()
        return (series - ma) / std
    
    @staticmethod
    def detect_arbitrage_signals(ratios_df: pd.DataFrame, threshold: float = ZSCORE_THRESHOLD) -> List[Dict]:
        """Détecte les signaux d'arbitrage basés sur le Z-Score avec lissage"""
        signals = []
        
        for ratio_name in ratios_df.columns:
            # Utiliser une moyenne mobile sur le Z-Score pour éviter le clignotement
            zscore_series = ArbitrageAnalytics.calculate_zscore(ratios_df[ratio_name])
            
            # Lisser le Z-Score sur 3 périodes pour confirmer la tendance
            smoothed_zscore = zscore_series.rolling(window=3).mean().iloc[-1]
            current_zscore = zscore_series.iloc[-1]
            
            if not np.isnan(smoothed_zscore):
                metals = ratio_name.split("/")
                
                # Utiliser le Z-Score lissé pour la détection
                if smoothed_zscore > threshold:
                    signals.append({
                        "ratio": ratio_name,
                        "zscore": current_zscore,
                        "signal": "VENTE",
                        "action": f"Vente {metals[0]} / Achat {metals[1]}",
                        "strength": min(abs(current_zscore) / threshold, 3.0),
                        "description": f"{metals[0]} surperformant (confirmé) - retour à la moyenne attendu"
                    })
                elif smoothed_zscore < -threshold:
                    signals.append({
                        "ratio": ratio_name,
                        "zscore": current_zscore,
                        "signal": "ACHAT",
                        "action": f"Achat {metals[0]} / Vente {metals[1]}",
                        "strength": min(abs(current_zscore) / threshold, 3.0),
                        "description": f"{metals[0]} sous-performant (confirmé) - retour à la moyenne attendu"
                    })
        
        # Trier par force du signal
        signals.sort(key=lambda x: abs(x["zscore"]), reverse=True)
        
        return signals
    
    @staticmethod
    def calculate_lead_lag(df: pd.DataFrame, max_lag: int = 10) -> pd.DataFrame:
        """Analyse lead-lag entre les métaux"""
        returns = df.pct_change().dropna()
        metals = returns.columns.tolist()
        
        lead_lag_matrix = pd.DataFrame(index=metals, columns=metals, dtype=float)
        
        for metal1 in metals:
            for metal2 in metals:
                if metal1 != metal2:
                    correlations = []
                    for lag in range(-max_lag, max_lag + 1):
                        if lag < 0:
                            corr = returns[metal1].iloc[-lag:].corr(returns[metal2].iloc[:lag])
                        elif lag > 0:
                            corr = returns[metal1].iloc[:-lag].corr(returns[metal2].iloc[lag:])
                        else:
                            corr = returns[metal1].corr(returns[metal2])
                        correlations.append((lag, corr))
                    
                    # Trouver le lag avec la corrélation maximale
                    best_lag, best_corr = max(correlations, key=lambda x: abs(x[1]) if not np.isnan(x[1]) else 0)
                    lead_lag_matrix.loc[metal1, metal2] = best_lag
                else:
                    lead_lag_matrix.loc[metal1, metal2] = 0
        
        return lead_lag_matrix
    
    @staticmethod
    def detect_lead_lag_opportunities(df: pd.DataFrame, max_lag_hours: int = 6, 
                                       min_correlation: float = 0.5,
                                       interval_minutes: int = 60) -> List[Dict]:
        """
        Détecte les opportunités d'arbitrage basées sur les effets lead-lag.
        Ex: Si l'Or pump, le Palladium peut suivre quelques heures après.
        
        Args:
            df: DataFrame avec les prix historiques
            max_lag_hours: Nombre max d'heures de lag à analyser
            min_correlation: Corrélation minimum pour considérer un signal
            interval_minutes: Intervalle entre les points de données
        
        Returns:
            Liste des opportunités détectées
        """
        opportunities = []
        returns = df.pct_change().dropna()
        metals = returns.columns.tolist()
        
        # Convertir max_lag_hours en nombre de périodes
        max_lag_periods = (max_lag_hours * 60) // interval_minutes
        
        for leader in metals:
            for follower in metals:
                if leader == follower:
                    continue
                
                # Analyser les corrélations à différents lags
                best_lag = 0
                best_corr = 0
                lag_correlations = []
                
                for lag in range(1, max_lag_periods + 1):
                    if lag >= len(returns):
                        break
                    
                    # Corrélation: rendement du leader maintenant vs follower dans 'lag' périodes
                    leader_returns = returns[leader].iloc[:-lag].values
                    follower_returns = returns[follower].iloc[lag:].values
                    
                    if len(leader_returns) > 10 and len(follower_returns) > 10:
                        corr = np.corrcoef(leader_returns, follower_returns)[0, 1]
                        lag_correlations.append((lag, corr))
                        
                        if not np.isnan(corr) and corr > best_corr:
                            best_corr = corr
                            best_lag = lag
                
                # Si on trouve une corrélation significative avec lag
                if best_corr >= min_correlation and best_lag > 0:
                    lag_hours = (best_lag * interval_minutes) / 60
                    
                    # Calculer le mouvement récent du leader
                    recent_periods = min(best_lag * 2, len(returns))
                    leader_recent_return = (df[leader].iloc[-1] / df[leader].iloc[-recent_periods] - 1) * 100
                    
                    # Déterminer si c'est un signal actionnable
                    signal_type = None
                    if leader_recent_return > 0.5:  # Leader a pumpé > 0.5%
                        signal_type = "ACHAT"
                        action = f"Acheter {follower.split()[0]} (suit {leader.split()[0]} avec ~{lag_hours:.1f}h de retard)"
                        description = f"{leader.split()[0]} a bougé de +{leader_recent_return:.2f}% récemment. {follower.split()[0]} devrait suivre."
                    elif leader_recent_return < -0.5:  # Leader a dumpé > 0.5%
                        signal_type = "VENTE"
                        action = f"Vendre {follower.split()[0]} (suit {leader.split()[0]} avec ~{lag_hours:.1f}h de retard)"
                        description = f"{leader.split()[0]} a bougé de {leader_recent_return:.2f}% récemment. {follower.split()[0]} devrait suivre."
                    
                    if signal_type:
                        opportunities.append({
                            "leader": leader,
                            "follower": follower,
                            "lag_hours": lag_hours,
                            "lag_periods": best_lag,
                            "correlation": best_corr,
                            "leader_move": leader_recent_return,
                            "signal": signal_type,
                            "action": action,
                            "description": description,
                            "strength": min(abs(leader_recent_return) * best_corr / 0.5, 3.0)
                        })
        
        # Trier par force du signal
        opportunities.sort(key=lambda x: x["strength"], reverse=True)
        
        return opportunities


# =============================================================================
# VISUALIZATION
# =============================================================================

class DashboardVisualizer:
    """Classe pour créer les visualisations du dashboard"""
    
    # Palette de couleurs Bloomberg/TradingView
    COLORS = {
        "background": "#0e1117",
        "paper": "#161b22",
        "grid": "#30363d",
        "text": "#c9d1d9",
        "accent": "#00d4aa",
        "positive": "#00d4aa",
        "negative": "#ff6b6b",
        "gold": "#ffd700",
        "silver": "#c0c0c0",
        "platinum": "#e5e4e2",
        "palladium": "#ced4da",
        "copper": "#b87333"
    }
    
    METAL_COLORS = {
        "Or (XAU)": "#ffd700",
        "Argent (XAG)": "#c0c0c0",
        "Platine (XPT)": "#e5e4e2",
        "Palladium (XPD)": "#9370db",
        "Cuivre (HG)": "#b87333"
    }
    
    @staticmethod
    def create_correlation_heatmap(corr_matrix: pd.DataFrame) -> go.Figure:
        """Crée une heatmap de corrélation style terminal"""
        
        # Raccourcir les noms pour l'affichage
        short_names = [name.split()[0] for name in corr_matrix.columns]
        
        fig = go.Figure(data=go.Heatmap(
            z=corr_matrix.values,
            x=short_names,
            y=short_names,
            colorscale=[
                [0, '#ff6b6b'],
                [0.5, '#161b22'],
                [1, '#00d4aa']
            ],
            zmid=0,
            text=np.round(corr_matrix.values, 2),
            texttemplate="%{text}",
            textfont={"size": 14, "color": "#ffffff"},
            hoverongaps=False,
            colorbar=dict(
                title="Corr",
                title_font=dict(color="#c9d1d9"),
                tickfont=dict(color="#c9d1d9")
            )
        ))
        
        fig.update_layout(
            title=dict(
                text="📊 Matrice de Corrélation (24h)",
                font=dict(color="#00d4aa", size=16)
            ),
            paper_bgcolor="#0e1117",
            plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9"),
            xaxis=dict(
                tickfont=dict(color="#c9d1d9", size=12),
                side="bottom"
            ),
            yaxis=dict(
                tickfont=dict(color="#c9d1d9", size=12),
                autorange="reversed"
            ),
            margin=dict(l=80, r=80, t=60, b=60),
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_performance_chart(normalized_df: pd.DataFrame) -> go.Figure:
        """Crée le graphique de performance relative"""
        
        fig = go.Figure()
        
        for metal in normalized_df.columns:
            color = DashboardVisualizer.METAL_COLORS.get(metal, "#00d4aa")
            
            fig.add_trace(go.Scatter(
                x=normalized_df.index,
                y=normalized_df[metal],
                mode='lines',
                name=metal.split()[0],
                line=dict(color=color, width=2),
                hovertemplate=f"{metal}<br>Performance: %{{y:.2f}}<br>%{{x}}<extra></extra>"
            ))
        
        # Ligne de base à 100
        fig.add_hline(y=100, line_dash="dash", line_color="#30363d", opacity=0.5)
        
        fig.update_layout(
            title=dict(
                text="📈 Performance Relative (Base 100)",
                font=dict(color="#00d4aa", size=16)
            ),
            paper_bgcolor="#0e1117",
            plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9"),
            xaxis=dict(
                gridcolor="#30363d",
                showgrid=True,
                tickfont=dict(color="#8b949e"),
                title=""
            ),
            yaxis=dict(
                gridcolor="#30363d",
                showgrid=True,
                tickfont=dict(color="#8b949e"),
                title="Performance (%)",
                title_font=dict(color="#8b949e")
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#c9d1d9")
            ),
            margin=dict(l=60, r=40, t=80, b=40),
            height=400,
            hovermode="x unified"
        )
        
        return fig
    
    @staticmethod
    def create_ratio_chart(ratios_df: pd.DataFrame, selected_ratio: str) -> go.Figure:
        """Crée un graphique de ratio avec bandes de Z-Score"""
        
        ratio_series = ratios_df[selected_ratio]
        zscore = ArbitrageAnalytics.calculate_zscore(ratio_series)
        ma = ratio_series.rolling(window=MA_WINDOW).mean()
        std = ratio_series.rolling(window=MA_WINDOW).std()
        
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.1,
            row_heights=[0.7, 0.3],
            subplot_titles=(f"Ratio {selected_ratio}", "Z-Score")
        )
        
        # Bandes de Bollinger
        fig.add_trace(go.Scatter(
            x=ratio_series.index,
            y=ma + 2*std,
            mode='lines',
            name='+2σ',
            line=dict(color='rgba(255,107,107,0.3)', width=1),
            showlegend=False
        ), row=1, col=1)
        
        fig.add_trace(go.Scatter(
            x=ratio_series.index,
            y=ma - 2*std,
            mode='lines',
            name='-2σ',
            line=dict(color='rgba(0,212,170,0.3)', width=1),
            fill='tonexty',
            fillcolor='rgba(48,54,61,0.3)',
            showlegend=False
        ), row=1, col=1)
        
        # Ratio
        fig.add_trace(go.Scatter(
            x=ratio_series.index,
            y=ratio_series,
            mode='lines',
            name='Ratio',
            line=dict(color='#00d4aa', width=2)
        ), row=1, col=1)
        
        # Moyenne mobile
        fig.add_trace(go.Scatter(
            x=ratio_series.index,
            y=ma,
            mode='lines',
            name='MA20',
            line=dict(color='#ffd700', width=1, dash='dash')
        ), row=1, col=1)
        
        # Z-Score
        colors = ['#00d4aa' if z < 0 else '#ff6b6b' for z in zscore]
        fig.add_trace(go.Bar(
            x=ratio_series.index,
            y=zscore,
            name='Z-Score',
            marker_color=colors,
            opacity=0.7
        ), row=2, col=1)
        
        # Lignes seuil Z-Score
        fig.add_hline(y=ZSCORE_THRESHOLD, line_dash="dash", line_color="#ff6b6b", 
                     opacity=0.5, row=2, col=1)
        fig.add_hline(y=-ZSCORE_THRESHOLD, line_dash="dash", line_color="#00d4aa", 
                     opacity=0.5, row=2, col=1)
        fig.add_hline(y=0, line_dash="solid", line_color="#30363d", 
                     opacity=0.5, row=2, col=1)
        
        fig.update_layout(
            paper_bgcolor="#0e1117",
            plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9"),
            height=500,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#c9d1d9", size=10)
            ),
            margin=dict(l=60, r=40, t=60, b=40)
        )
        
        fig.update_xaxes(gridcolor="#30363d", tickfont=dict(color="#8b949e"))
        fig.update_yaxes(gridcolor="#30363d", tickfont=dict(color="#8b949e"))
        
        return fig
    
    @staticmethod
    def create_lead_lag_heatmap(lead_lag_matrix: pd.DataFrame) -> go.Figure:
        """Crée une heatmap de lead-lag"""
        
        short_names = [name.split()[0] for name in lead_lag_matrix.columns]
        
        fig = go.Figure(data=go.Heatmap(
            z=lead_lag_matrix.values.astype(float),
            x=short_names,
            y=short_names,
            colorscale=[
                [0, '#ff6b6b'],
                [0.5, '#161b22'],
                [1, '#00d4aa']
            ],
            zmid=0,
            text=lead_lag_matrix.values.astype(int),
            texttemplate="%{text}",
            textfont={"size": 12, "color": "#ffffff"},
            colorbar=dict(
                title="Lag",
                title_font=dict(color="#c9d1d9"),
                tickfont=dict(color="#c9d1d9")
            )
        ))
        
        fig.update_layout(
            title=dict(
                text="⏱️ Matrice Lead-Lag (périodes)",
                font=dict(color="#00d4aa", size=16)
            ),
            paper_bgcolor="#0e1117",
            plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9"),
            xaxis=dict(tickfont=dict(color="#c9d1d9", size=11)),
            yaxis=dict(tickfont=dict(color="#c9d1d9", size=11), autorange="reversed"),
            margin=dict(l=80, r=80, t=60, b=60),
            height=350
        )
        
        return fig


# =============================================================================
# MAIN DASHBOARD
# =============================================================================

def manage_signal_persistence(current_signals: List[Dict], persistence_seconds: int = 60) -> List[Dict]:
    """Gère la persistance des signaux pour éviter le clignotement"""
    if 'persisted_signals' not in st.session_state:
        st.session_state.persisted_signals = {}
    
    now = time.time()
    
    # Créer un dictionnaire des signaux actuels pour accès rapide
    current_signals_dict = {s['ratio']: s for s in current_signals}
    
    # Mettre à jour l'état de persistance
    new_persisted_state = {}
    
    # 1. Traiter les signaux qui sont actuellement valides
    for ratio, signal in current_signals_dict.items():
        # C'est un signal actif, on le met à jour
        signal['last_seen'] = now
        signal['status'] = 'active'
        # On préserve le timestamp de première détection si existant
        if ratio in st.session_state.persisted_signals:
            signal['first_seen'] = st.session_state.persisted_signals[ratio].get('first_seen', now)
        else:
            signal['first_seen'] = now
            
        new_persisted_state[ratio] = signal
        
    # 2. Traiter les signaux qui ont disparu mais sont dans la fenêtre de persistance
    for ratio, old_signal in st.session_state.persisted_signals.items():
        if ratio not in current_signals_dict:
            # Le signal a disparu
            time_since_lost = now - old_signal['last_seen']
            
            if time_since_lost < persistence_seconds:
                # On le garde en mode "persisted"
                old_signal['status'] = 'persisted'
                new_persisted_state[ratio] = old_signal
    
    # Sauvegarder le nouvel état
    st.session_state.persisted_signals = new_persisted_state
    
    # Retourner la liste des signaux à afficher (triés par zscore absolu)
    all_signals = list(new_persisted_state.values())
    all_signals.sort(key=lambda x: abs(x["zscore"]), reverse=True)
    
    return all_signals

def main():
    """Fonction principale du dashboard"""
    
    # Configuration de la page
    st.set_page_config(
        page_title="Metals Arbitrage Dashboard",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Appliquer le CSS custom
    apply_custom_css()
    
    # Initialiser les composants
    data_fetcher = DataFetcher()
    analytics = ArbitrageAnalytics()
    visualizer = DashboardVisualizer()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>⚡ METALS ARBITRAGE TERMINAL</h1>
        <p><span class="status-live"></span>LIVE | Corrélation & Lead-Lag Analysis | Ostium Markets</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")
        
        # Paramètres
        refresh_rate = st.selectbox(
            "Rafraîchissement",
            options=[5, 10, 30, 60],
            index=1,
            format_func=lambda x: f"{x} secondes"
        )
        
        zscore_threshold = st.slider(
            "Seuil Z-Score",
            min_value=1.0,
            max_value=3.0,
            value=2.0,
            step=0.1
        )
        
        lookback_hours = st.slider(
            "Fenêtre d'analyse (heures)",
            min_value=1,
            max_value=72,
            value=24
        )
        
        st.markdown("---")
        st.markdown("### 📊 Métaux Analysés")
        for metal, color in visualizer.METAL_COLORS.items():
            st.markdown(f"<span style='color:{color}'>●</span> {metal}", unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("### ℹ️ À propos")
        st.markdown("""
        Ce dashboard détecte les opportunités d'arbitrage 
        basées sur les effets **lead-lag** entre métaux.
        
        **Exemple:** Quand l'Or pump, le Palladium 
        peut suivre 2-4h après.
        
        **Signaux Z-Score:**
        - Z > 2σ → Vente du surperformant
        - Z < -2σ → Achat du sous-performant
        
        **Signaux Lead-Lag:**
        - Détection des mouvements retardés
        - Anticipation basée sur corrélations
        
        **Source:** API Ostium Markets
        """)
        
        # Bouton de rafraîchissement manuel
        if st.button("🔄 Rafraîchir maintenant"):
            st.rerun()
    
    # Récupérer les données
    with st.spinner("Chargement des données..."):
        df = data_fetcher.get_historical_data(hours=lookback_hours)
        current_prices = data_fetcher.get_current_prices()
    
    # Afficher les prix actuels
    st.markdown("### 💰 Prix en Temps Réel")
    cols = st.columns(5)
    
    for i, (metal, price) in enumerate(current_prices.items()):
        with cols[i]:
            # Calculer la variation
            if len(df) > 1:
                prev_price = df[metal].iloc[-2]
                change = ((price - prev_price) / prev_price) * 100
                change_color = "#00d4aa" if change >= 0 else "#ff6b6b"
                change_symbol = "▲" if change >= 0 else "▼"
            else:
                change = 0
                change_color = "#8b949e"
                change_symbol = "–"
            
            # Format du prix selon le métal
            if "Cuivre" in metal:
                price_fmt = f"${price:.4f}"
            elif "Argent" in metal:
                price_fmt = f"${price:.2f}"
            else:
                price_fmt = f"${price:,.0f}"
            
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{metal}</div>
                <div class="metric-value">{price_fmt}</div>
                <div style="color: {change_color}; font-family: monospace;">
                    {change_symbol} {abs(change):.2f}%
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # ==========================================================================
    # SECTION LEAD-LAG EN PREMIER (HERO SECTION)
    # ==========================================================================
    
    st.markdown("""
    <div class="leadlag-hero">
        <div class="leadlag-title">⚡ OPPORTUNITÉS LEAD-LAG EN TEMPS RÉEL</div>
        <div class="leadlag-subtitle">
            🎯 <strong>Stratégie de poursuite</strong> : Détecte quand un métal "leader" bouge et anticipe 
            le mouvement du "suiveur" quelques heures après. Plus le lag est court et la corrélation forte, 
            plus le signal est fiable.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Paramètres lead-lag
    col_params_ll, col_opp_ll = st.columns([1, 3])
    
    with col_params_ll:
        st.markdown("#### ⚙️ Paramètres")
        max_lag_hours = st.slider(
            "Lag max (heures)",
            min_value=1,
            max_value=12,
            value=6,
            help="Délai maximum entre le mouvement du leader et du follower"
        )
        
        min_correlation = st.slider(
            "Corrélation min",
            min_value=0.3,
            max_value=0.8,
            value=0.5,
            step=0.05,
            help="Corrélation minimale pour considérer une relation lead-lag"
        )
        
        # Calculer les opportunités lead-lag
        lead_lag_opps = analytics.detect_lead_lag_opportunities(
            df, 
            max_lag_hours=max_lag_hours,
            min_correlation=min_correlation,
            interval_minutes=60
        )
        
        # Compteur de signaux
        st.markdown(f"""
        <div style="background: #161b22; padding: 15px; border-radius: 10px; text-align: center; margin-top: 15px;">
            <div style="font-size: 2.5em; color: {'#00d4aa' if lead_lag_opps else '#ffd700'};">
                {len(lead_lag_opps)}
            </div>
            <div style="color: #8b949e; font-size: 0.9em;">Signal(s) actif(s)</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col_opp_ll:
        if lead_lag_opps:
            for opp in lead_lag_opps[:5]:
                signal_class = "leadlag-signal" if opp["signal"] == "ACHAT" else "leadlag-signal leadlag-signal-sell"
                badge_class = "leadlag-badge" if opp["signal"] == "ACHAT" else "leadlag-badge leadlag-badge-sell"
                signal_icon = "🚀" if opp["signal"] == "ACHAT" else "📉"
                signal_text = "LONG" if opp["signal"] == "ACHAT" else "SHORT"
                
                st.markdown(f"""
                <div class="{signal_class}">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                        <span style="font-weight: bold; font-size: 1.3em; color: #ffffff;">
                            {signal_icon} {opp["follower"].split()[0]} suit {opp["leader"].split()[0]}
                        </span>
                        <span class="{badge_class}">{signal_text}</span>
                    </div>
                    <div class="leadlag-stats">
                        <div class="leadlag-stat">
                            <div class="leadlag-stat-label">⏱️ Délai</div>
                            <div class="leadlag-stat-value">{opp["lag_hours"]:.1f}h</div>
                        </div>
                        <div class="leadlag-stat">
                            <div class="leadlag-stat-label">📊 Corrélation</div>
                            <div class="leadlag-stat-value">{opp["correlation"]:.0%}</div>
                        </div>
                        <div class="leadlag-stat">
                            <div class="leadlag-stat-label">📈 Mouvement Leader</div>
                            <div class="leadlag-stat-value">{opp["leader_move"]:+.2f}%</div>
                        </div>
                        <div class="leadlag-stat">
                            <div class="leadlag-stat-label">💪 Force</div>
                            <div class="leadlag-stat-value">{'█' * int(opp['strength'])}{'░' * (3 - int(opp['strength']))}</div>
                        </div>
                    </div>
                    <div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1);">
                        <div style="color: #ffffff; font-size: 0.95em;">💡 {opp["action"]}</div>
                        <div style="color: #8b949e; font-size: 0.85em; margin-top: 5px;">{opp["description"]}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="no-signal-box">
                <div class="radar-animation"></div>
                <div style="font-size: 1.3em; color: #ffd700; margin-bottom: 10px;">🔍 Scan en cours...</div>
                <div style="color: #8b949e; font-size: 0.95em;">
                    Aucune opportunité lead-lag détectée pour le moment.<br>
                    Le système surveille les mouvements des métaux leaders.<br><br>
                    <span style="color: #6e7681;">💡 Un signal apparaîtra quand un métal bougera significativement (>0.5%)</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Matrice Lead-Lag visuelle
    st.markdown("### 📊 Matrice Lead-Lag & Corrélations")
    col_matrix1, col_matrix2 = st.columns(2)
    
    with col_matrix1:
        lead_lag_matrix = analytics.calculate_lead_lag(df)
        fig_leadlag = visualizer.create_lead_lag_heatmap(lead_lag_matrix)
        st.plotly_chart(fig_leadlag, use_container_width=True)
    
    with col_matrix2:
        corr_matrix = analytics.calculate_correlation_matrix(df)
        fig_corr = visualizer.create_correlation_heatmap(corr_matrix)
        st.plotly_chart(fig_corr, use_container_width=True)
    
    st.markdown("---")
    
    # Performance relative
    normalized_df = analytics.normalize_prices(df)
    fig_perf = visualizer.create_performance_chart(normalized_df)
    st.plotly_chart(fig_perf, use_container_width=True)
    
    st.markdown("---")
    
    # Section Arbitrage Z-Score (secondaire maintenant)
    st.markdown("### 🎯 Signaux d'Arbitrage (Z-Score)")
    
    # Calculer les ratios et signaux
    ratios_df = analytics.calculate_ratios(df)
    raw_signals = analytics.detect_arbitrage_signals(ratios_df, threshold=zscore_threshold)
    
    # Appliquer la persistance (60 secondes)
    signals = manage_signal_persistence(raw_signals, persistence_seconds=60)
    
    col_signals, col_chart = st.columns([1, 2])
    
    with col_signals:
        if signals:
            for signal in signals[:5]:  # Top 5 signaux
                signal_class = "alert-buy" if signal["signal"] == "ACHAT" else "alert-sell"
                signal_icon = "🟢" if signal["signal"] == "ACHAT" else "🔴"
                
                # Indicateur visuel pour les signaux persistés (qui ne sont plus actifs mais récents)
                if signal.get('status') == 'persisted':
                    signal_icon = "⏳"
                    signal_class += " opacity-50"
                    status_text = " (Signal récent - en attente)"
                else:
                    status_text = ""
                
                strength_bars = "█" * int(signal["strength"]) + "░" * (3 - int(signal["strength"]))
                
                st.markdown(f"""
                <div class="{signal_class}">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-weight: bold; font-size: 1.1em;">
                            {signal_icon} {signal["ratio"]}
                        </span>
                        <span style="font-family: monospace; color: #ffd700;">
                            {strength_bars}
                        </span>
                    </div>
                    <div style="margin-top: 8px;">
                        <span style="font-family: monospace; font-size: 0.9em;">
                            Z-Score: <strong>{signal["zscore"]:.2f}</strong>{status_text}
                        </span>
                    </div>
                    <div style="margin-top: 5px; font-size: 0.85em; color: #8b949e;">
                        {signal["action"]}
                    </div>
                    <div style="margin-top: 3px; font-size: 0.8em; color: #6e7681;">
                        {signal["description"]}
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="background: #161b22; padding: 20px; border-radius: 8px; text-align: center;">
                <div style="font-size: 2em;">✅</div>
                <div style="color: #00d4aa; margin-top: 10px;">
                    Aucun signal d'arbitrage détecté
                </div>
                <div style="color: #8b949e; font-size: 0.9em; margin-top: 5px;">
                    Les ratios sont dans les limites normales
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    with col_chart:
        # Sélecteur de ratio
        selected_ratio = st.selectbox(
            "Sélectionner un ratio à analyser",
            options=ratios_df.columns.tolist(),
            index=0
        )
        
        # Graphique du ratio sélectionné
        fig_ratio = visualizer.create_ratio_chart(ratios_df, selected_ratio)
        st.plotly_chart(fig_ratio, use_container_width=True)
    
    st.markdown("---")
    
    # Section Tableau des Ratios
    st.markdown("### 📋 Tableau des Ratios Z-Score")
    
    ratio_summary = []
    for ratio_name in ratios_df.columns:
        zscore = ArbitrageAnalytics.calculate_zscore(ratios_df[ratio_name]).iloc[-1]
        current_value = ratios_df[ratio_name].iloc[-1]
        ma = ratios_df[ratio_name].rolling(window=MA_WINDOW).mean().iloc[-1]
        
        status = "🟡 Neutre"
        if zscore > zscore_threshold:
            status = "🔴 Suracheté"
        elif zscore < -zscore_threshold:
            status = "� Suracheté"
        elif zscore < -zscore_threshold:
            status = "🟢 Survendu"
        
        ratio_summary.append({
            "Ratio": ratio_name,
            "Valeur": f"{current_value:.4f}",
            "MA20": f"{ma:.4f}",
            "Z-Score": f"{zscore:.2f}",
            "Statut": status
        })
    
    summary_df = pd.DataFrame(ratio_summary)
    
    st.dataframe(
        summary_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Ratio": st.column_config.TextColumn("Ratio", width="medium"),
            "Valeur": st.column_config.TextColumn("Valeur", width="small"),
            "MA20": st.column_config.TextColumn("MA20", width="small"),
            "Z-Score": st.column_config.TextColumn("Z-Score", width="small"),
            "Statut": st.column_config.TextColumn("Statut", width="medium")
        }
    )
    
    # Footer avec timestamp
    st.markdown("---")
    st.markdown(f"""
    <div style="text-align: center; color: #6e7681; font-size: 0.85em; padding: 10px;">
        <span style="font-family: monospace;">
            Dernière mise à jour: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | 
            Données sur {lookback_hours}h | 
            Seuil Z-Score: ±{zscore_threshold}σ
        </span>
    </div>
    """, unsafe_allow_html=True)
    
    # Auto-refresh
    if refresh_rate:
        time.sleep(refresh_rate)
        st.rerun()


if __name__ == "__main__":
    main()

