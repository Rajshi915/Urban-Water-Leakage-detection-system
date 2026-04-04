import numpy as np
from sklearn.ensemble import RandomForestRegressor
import joblib
import os

class PredictiveModel:
    """
    Predictive Layer for AquaVision.
    Predicts Pipe Health Score and Failure Probability.
    """
    def __init__(self):
        self.model = RandomForestRegressor(
            n_estimators=150,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        self.features = []

    def train(self, X, y):
        """Trains the regressor on engineered features and proxy failure targets."""
        self.features = list(X.columns)
        self.model.fit(X, y)

    def predict(self, X):
        """
        Returns failure probability and health score.
        Input X should be a DataFrame with the same features as training.
        """
        # Ensure only training features are used
        X_filtered = X[self.features]
        
        failure_prob = self.model.predict(X_filtered)
        
        # Health score is inverse of failure probability (0-100)
        health_score = np.clip(100 - (failure_prob * 100), 0, 100)

        return {
            "failure_probability": float(failure_prob[0]),
            "health_score": float(health_score[0])
        }

    def save(self, path):
        """Saves model and feature list."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump({"model": self.model, "features": self.features}, path)

    def load(self, path):
        """Loads model and feature list."""
        if not os.path.exists(path):
            return False
            
        data = joblib.load(path)
        self.model = data["model"]
        self.features = data["features"]
        return True
