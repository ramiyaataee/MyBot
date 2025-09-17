"""
Machine Learning Signal Scorer using ensemble methods for better signal quality prediction.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
import logging
from datetime import datetime, timedelta
import pickle
import os
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class MLSignalScorer:
    """Machine Learning based signal scoring system"""
    
    def __init__(self, model_path: str = "models/"):
        self.model_path = model_path
        self.models = {}
        self.scaler = StandardScaler()
        self.feature_names = []
        self.is_trained = False
        
        # Ensure model directory exists
        os.makedirs(model_path, exist_ok=True)
        
        # Initialize models
        self.models = {
            'random_forest': RandomForestClassifier(
                n_estimators=100, 
                random_state=42, 
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2
            ),
            'gradient_boosting': GradientBoostingClassifier(
                n_estimators=100, 
                random_state=42, 
                max_depth=6,
                learning_rate=0.1
            ),
            'logistic_regression': LogisticRegression(
                random_state=42, 
                max_iter=1000,
                solver='liblinear'
            )
        }
        
        self.load_models()
    
    def extract_features(self, signal_data: Dict[str, Any]) -> np.ndarray:
        """Extract features from signal data for ML model"""
        
        try:
            features = []
            
            # Price-based features
            entry_price = signal_data.get('entry_price', 0)
            stop_loss = signal_data.get('stop_loss', 0)
            targets = signal_data.get('targets', [0])
            target_1 = targets[0] if targets else 0
            
            # Risk/Reward features
            features.append(signal_data.get('risk_pct', 0))
            features.append(signal_data.get('reward_pct', 0))
            features.append(signal_data.get('risk_reward_ratio', 0))
            
            # Technical indicator features
            indicators = signal_data.get('indicators', {})
            features.extend([
                indicators.get('rsi', 50),
                indicators.get('macd_line', 0),
                indicators.get('macd_signal', 0),
                indicators.get('macd_histogram', 0),
                indicators.get('ema_12', entry_price),
                indicators.get('ema_26', entry_price),
                indicators.get('sma_50', entry_price),
                indicators.get('sma_200', entry_price),
                indicators.get('atr', 0),
                indicators.get('obv', 0),
                indicators.get('vwap', entry_price),
                indicators.get('bb_upper', entry_price),
                indicators.get('bb_middle', entry_price),
                indicators.get('bb_lower', entry_price),
                indicators.get('stoch_k', 50),
                indicators.get('stoch_d', 50)
            ])
            
            # Volume features
            features.append(np.log1p(signal_data.get('volume_24h_usd', 1)))  # Log transform volume
            features.append(signal_data.get('volume_spike_pct', 0))
            
            # Market features
            features.append(signal_data.get('price_deviation_pct', 0))
            features.append(signal_data.get('change_24h_pct', 0))
            
            # Fear & Greed Index
            fear_greed = signal_data.get('fear_greed_index', {})
            features.append(fear_greed.get('value', 50))
            
            # Trend encoding (BULLISH=1, BEARISH=-1, NEUTRAL=0)
            trend_mapping = {'BULLISH': 1, 'BEARISH': -1, 'NEUTRAL': 0}
            features.append(trend_mapping.get(signal_data.get('trend', 'NEUTRAL'), 0))
            
            # Side encoding (BUY=1, SELL=-1)
            side_mapping = {'BUY': 1, 'SELL': -1}
            features.append(side_mapping.get(signal_data.get('side', 'BUY'), 1))
            
            # Validation features
            validation_reasons = signal_data.get('validation_reasons', [])
            failed_filters = signal_data.get('failed_filters', [])
            features.append(len(validation_reasons))
            features.append(len(failed_filters))
            
            # Time-based features
            timestamp = signal_data.get('timestamp', datetime.now())
            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            
            features.extend([
                timestamp.hour,  # Hour of day
                timestamp.weekday(),  # Day of week
                timestamp.day  # Day of month
            ])
            
            # Derived features
            if entry_price > 0:
                # Price ratios
                features.append((target_1 - entry_price) / entry_price if target_1 > entry_price else 0)
                features.append((entry_price - stop_loss) / entry_price if entry_price > stop_loss else 0)
                
                # Indicator ratios
                features.append(indicators.get('rsi', 50) / 100.0)  # Normalize RSI
                features.append(min(max((indicators.get('vwap', entry_price) - entry_price) / entry_price, -1), 1))
            else:
                features.extend([0, 0, 0.5, 0])
            
            return np.array(features, dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Feature extraction error: {e}")
            # Return default features if extraction fails
            return np.zeros(32, dtype=np.float32)
    
    def prepare_training_data(self, signals: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare training data from historical signals"""
        
        features_list = []
        labels = []
        
        for signal in signals:
            try:
                # Extract features
                features = self.extract_features(signal)
                features_list.append(features)
                
                # Create label based on performance
                result = signal.get('result', 'PENDING')
                pnl_pct = signal.get('pnl_pct', 0)
                
                # Label creation logic:
                # 1 = Good signal (WIN with >2% profit or high confidence success)
                # 0 = Bad signal (LOSS or poor performance)
                if result == 'WIN' and pnl_pct > 2.0:
                    label = 1
                elif result == 'WIN' and pnl_pct > 0:
                    label = 1
                elif result == 'LOSS':
                    label = 0
                elif result == 'BREAKEVEN':
                    label = 0  # Consider breakeven as not successful
                else:
                    # For pending signals, use confidence and validation as proxy
                    confidence = signal.get('confidence', 0)
                    is_valid = signal.get('is_valid', False)
                    
                    if is_valid and confidence >= 80:
                        label = 1
                    elif confidence < 50:
                        label = 0
                    else:
                        continue  # Skip ambiguous signals
                
                labels.append(label)
                
            except Exception as e:
                logger.warning(f"Error processing signal for training: {e}")
                continue
        
        if len(features_list) < 10:
            logger.warning("Insufficient training data for ML model")
            return np.array([]), np.array([])
        
        X = np.array(features_list)
        y = np.array(labels)
        
        # Store feature names for later reference
        self.feature_names = [
            'risk_pct', 'reward_pct', 'risk_reward_ratio',
            'rsi', 'macd_line', 'macd_signal', 'macd_histogram',
            'ema_12', 'ema_26', 'sma_50', 'sma_200',
            'atr', 'obv', 'vwap', 'bb_upper', 'bb_middle', 'bb_lower',
            'stoch_k', 'stoch_d', 'volume_24h_log', 'volume_spike_pct',
            'price_deviation_pct', 'change_24h_pct', 'fear_greed_value',
            'trend_encoded', 'side_encoded', 'validation_count', 'failed_count',
            'hour', 'weekday', 'day', 'target_ratio', 'risk_ratio',
            'rsi_normalized', 'vwap_ratio'
        ]
        
        return X, y
    
    def train_models(self, signals: List[Dict[str, Any]]) -> Dict[str, float]:
        """Train ML models on historical signal data"""
        
        logger.info(f"Training ML models on {len(signals)} signals...")
        
        X, y = self.prepare_training_data(signals)
        
        if len(X) == 0:
            logger.error("No valid training data available")
            return {}
        
        logger.info(f"Training data: {len(X)} samples, {len(X[0])} features")
        logger.info(f"Label distribution: {np.bincount(y)}")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train models and evaluate
        results = {}
        
        for model_name, model in self.models.items():
            try:
                # Train model
                model.fit(X_train_scaled, y_train)
                
                # Predict on test set
                y_pred = model.predict(X_test_scaled)
                
                # Calculate metrics
                accuracy = accuracy_score(y_test, y_pred)
                precision = precision_score(y_test, y_pred, average='weighted')
                recall = recall_score(y_test, y_pred, average='weighted')
                f1 = f1_score(y_test, y_pred, average='weighted')
                
                # Cross-validation score
                cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5)
                cv_mean = cv_scores.mean()
                
                results[model_name] = {
                    'accuracy': accuracy,
                    'precision': precision,
                    'recall': recall,
                    'f1_score': f1,
                    'cv_score': cv_mean
                }
                
                logger.info(f"{model_name}: Accuracy={accuracy:.3f}, F1={f1:.3f}, CV={cv_mean:.3f}")
                
            except Exception as e:
                logger.error(f"Error training {model_name}: {e}")
                results[model_name] = {'error': str(e)}
        
        # Save models
        self.save_models()
        self.is_trained = True
        
        return results
    
    def predict_signal_quality(self, signal_data: Dict[str, Any]) -> Dict[str, float]:
        """Predict signal quality using trained ML models"""
        
        if not self.is_trained:
            logger.warning("ML models not trained. Using default scoring.")
            return self._fallback_scoring(signal_data)
        
        try:
            # Extract features
            features = self.extract_features(signal_data)
            features_scaled = self.scaler.transform(features.reshape(1, -1))
            
            predictions = {}
            probabilities = {}
            
            # Get predictions from all models
            for model_name, model in self.models.items():
                try:
                    # Get prediction and probability
                    pred = model.predict(features_scaled)[0]
                    pred_proba = model.predict_proba(features_scaled)[0]
                    
                    predictions[model_name] = pred
                    probabilities[model_name] = {
                        'bad_signal': pred_proba[0],
                        'good_signal': pred_proba[1]
                    }
                    
                except Exception as e:
                    logger.warning(f"Prediction error for {model_name}: {e}")
                    continue
            
            # Ensemble prediction (average probabilities)
            if probabilities:
                good_probs = [p['good_signal'] for p in probabilities.values()]
                avg_good_prob = np.mean(good_probs)
                
                # Enhanced confidence calculation
                base_confidence = signal_data.get('confidence', 50)
                ml_confidence = avg_good_prob * 100
                
                # Weighted combination (60% ML, 40% base)
                final_confidence = 0.6 * ml_confidence + 0.4 * base_confidence
                
                return {
                    'ml_confidence': ml_confidence,
                    'base_confidence': base_confidence,
                    'final_confidence': min(100, max(0, final_confidence)),
                    'ml_prediction': 'GOOD' if avg_good_prob > 0.5 else 'BAD',
                    'model_agreement': len([p for p in good_probs if p > 0.5]) / len(good_probs),
                    'individual_models': probabilities
                }
            else:
                return self._fallback_scoring(signal_data)
                
        except Exception as e:
            logger.error(f"ML prediction error: {e}")
            return self._fallback_scoring(signal_data)
    
    def _fallback_scoring(self, signal_data: Dict[str, Any]) -> Dict[str, float]:
        """Fallback scoring when ML models are not available"""
        
        base_confidence = signal_data.get('confidence', 50)
        
        # Simple rule-based enhancement
        rr_ratio = signal_data.get('risk_reward_ratio', 1.0)
        volume_spike = signal_data.get('volume_spike_pct', 0)
        validation_count = len(signal_data.get('validation_reasons', []))
        
        # Enhancement factors
        rr_bonus = min(10, (rr_ratio - 1.5) * 5) if rr_ratio > 1.5 else 0
        volume_bonus = min(15, volume_spike / 2) if volume_spike > 20 else 0
        validation_bonus = validation_count * 2
        
        enhanced_confidence = base_confidence + rr_bonus + volume_bonus + validation_bonus
        
        return {
            'ml_confidence': base_confidence,
            'base_confidence': base_confidence,
            'final_confidence': min(100, max(0, enhanced_confidence)),
            'ml_prediction': 'GOOD' if enhanced_confidence > 70 else 'BAD',
            'model_agreement': 1.0,
            'individual_models': {'fallback': {'good_signal': enhanced_confidence / 100}}
        }
    
    def get_feature_importance(self) -> Dict[str, Dict[str, float]]:
        """Get feature importance from trained models"""
        
        if not self.is_trained or not self.feature_names:
            return {}
        
        importance_dict = {}
        
        for model_name, model in self.models.items():
            try:
                if hasattr(model, 'feature_importances_'):
                    importances = model.feature_importances_
                    feature_importance = dict(zip(self.feature_names, importances))
                    
                    # Sort by importance
                    sorted_features = sorted(
                        feature_importance.items(), 
                        key=lambda x: x[1], 
                        reverse=True
                    )
                    
                    importance_dict[model_name] = dict(sorted_features)
                    
            except Exception as e:
                logger.error(f"Error getting feature importance for {model_name}: {e}")
                continue
        
        return importance_dict
    
    def save_models(self):
        """Save trained models to disk"""
        
        try:
            # Save models
            for model_name, model in self.models.items():
                model_file = os.path.join(self.model_path, f"{model_name}.pkl")
                with open(model_file, 'wb') as f:
                    pickle.dump(model, f)
            
            # Save scaler
            scaler_file = os.path.join(self.model_path, "scaler.pkl")
            with open(scaler_file, 'wb') as f:
                pickle.dump(self.scaler, f)
            
            # Save feature names
            features_file = os.path.join(self.model_path, "feature_names.pkl")
            with open(features_file, 'wb') as f:
                pickle.dump(self.feature_names, f)
            
            logger.info(f"Models saved to {self.model_path}")
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def load_models(self) -> bool:
        """Load trained models from disk"""
        
        try:
            # Check if model files exist
            required_files = [
                "random_forest.pkl",
                "gradient_boosting.pkl", 
                "logistic_regression.pkl",
                "scaler.pkl",
                "feature_names.pkl"
            ]
            
            for file in required_files:
                if not os.path.exists(os.path.join(self.model_path, file)):
                    logger.info(f"Model file {file} not found. Training required.")
                    return False
            
            # Load models
            for model_name in self.models.keys():
                model_file = os.path.join(self.model_path, f"{model_name}.pkl")
                with open(model_file, 'rb') as f:
                    self.models[model_name] = pickle.load(f)
            
            # Load scaler
            scaler_file = os.path.join(self.model_path, "scaler.pkl")
            with open(scaler_file, 'rb') as f:
                self.scaler = pickle.load(f)
            
            # Load feature names
            features_file = os.path.join(self.model_path, "feature_names.pkl")
            with open(features_file, 'rb') as f:
                self.feature_names = pickle.load(f)
            
            self.is_trained = True
            logger.info("ML models loaded successfully")
            return True
            
        except Exception as e:
            logger.warning(f"Could not load models: {e}")
            return False
    
    def retrain_if_needed(self, signals: List[Dict[str, Any]], min_new_signals: int = 50) -> bool:
        """Retrain models if enough new data is available"""
        
        try:
            # Count signals with results (completed trades)
            completed_signals = [s for s in signals if s.get('result') in ['WIN', 'LOSS', 'BREAKEVEN']]
            
            if len(completed_signals) >= min_new_signals:
                logger.info(f"Retraining models with {len(completed_signals)} completed signals")
                results = self.train_models(signals)
                return len(results) > 0
            else:
                logger.info(f"Not enough new data for retraining ({len(completed_signals)} < {min_new_signals})")
                return False
                
        except Exception as e:
            logger.error(f"Error in retrain_if_needed: {e}")
            return False