import joblib, os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from .preprocess import prepare_features

def train_and_save(df):
    X = prepare_features(df)
    y = df['unsafe'].values
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42)
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(Xtr, ytr)
    preds = clf.predict(Xte)
    print(classification_report(yte, preds))
    os.makedirs('models', exist_ok=True)
    path = os.path.join('models','rfc_model.joblib')
    joblib.dump(clf, path)
    return path
