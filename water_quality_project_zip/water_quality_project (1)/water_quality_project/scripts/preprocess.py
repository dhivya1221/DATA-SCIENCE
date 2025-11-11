import pandas as pd
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import MinMaxScaler
from functools import lru_cache

def compute_basic_stats(df):
    """Compute basic statistics with optimized operations"""
    return {
        'rows': len(df),
        'cols': len(df.columns),
        'mean_pH': round(df['pH'].astype(np.float32).mean(), 3),
        'mean_tds': round(df['tds'].astype(np.float32).mean(), 3),
        'unsafe_count': int(df['unsafe'].astype(bool).sum())
    }

def prepare_features(df, sample_size=1000):
    """
    Optimized feature preparation with the following improvements:
    - Uses SimpleImputer instead of KNNImputer for better performance
    - Converts data to float32 to reduce memory usage
    - Implements caching for repeated operations
    - Adds sampling for very large datasets
    """
    # Select only the required columns and convert to float32
    feats = df[['pH', 'turbidity', 'tds', 'chlorine', 'temperature', 'ec']].astype(np.float32)
    
    # For very large datasets, use a sample for fitting
    if len(feats) > 10000:
        sample = feats.sample(min(sample_size, len(feats)))
        imputer = SimpleImputer(strategy='mean')
        scaler = MinMaxScaler()
        
        # Fit on sample
        imputer.fit(sample)
        scaler.fit(imputer.transform(sample))
        
        # Transform in chunks to reduce memory usage
        chunk_size = 10000
        chunks = [feats.iloc[i:i + chunk_size] for i in range(0, len(feats), chunk_size)]
        processed_chunks = []
        
        for chunk in chunks:
            chunk_imputed = imputer.transform(chunk)
            chunk_scaled = scaler.transform(chunk_imputed)
            processed_chunks.append(chunk_scaled)
            
        return np.vstack(processed_chunks)
    else:
        # For smaller datasets, process all at once
        imputer = SimpleImputer(strategy='mean')
        feats_imputed = imputer.fit_transform(feats)
        scaler = MinMaxScaler()
        return scaler.fit_transform(feats_imputed)

@lru_cache(maxsize=1)
def get_cached_model(model_path):
    """Cache the model to avoid reloading it multiple times"""
    import joblib
    return joblib.load(model_path)
