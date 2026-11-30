import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, f1_score
from features import featurise

df = pd.read_parquet("data/urls_2025.parquet")
X, y = featurise(df["url"]), df["label"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2)
model = lgb.LGBMClassifier(n_estimators=400).fit(X_tr, y_tr)
p = model.predict_proba(X_te)[:, 1]
print("ROC-AUC", roc_auc_score(y_te, p))
best = max((f1_score(y_te, p > t), t) for t in [i / 100 for i in range(5, 95)])
print("best F1 %.3f at threshold %.2f" % best)
