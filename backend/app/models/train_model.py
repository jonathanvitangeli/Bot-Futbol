# Replace with real training using your historical features CSV
import pandas as pd
import joblib
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.calibration import CalibratedClassifierCV

def train(path='data/features.csv', out='backend/app/models/xgb_home_win.pkl'):
    df = pd.read_csv(path)
    X = df.drop(columns=['home_win'])
    y = df['home_win']
    X_train, X_val, y_train, y_val = train_test_split(X,y,test_size=0.2,random_state=42)
    model = XGBClassifier(use_label_encoder=False, eval_metric='logloss', n_estimators=200)
    model.fit(X_train, y_train)
    clf = CalibratedClassifierCV(base_estimator=model, method='isotonic', cv=3)
    clf.fit(X_train, y_train)
    joblib.dump(clf, out)
    print('Saved', out)
