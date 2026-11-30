"""Kaplan-Meier curves for the August cohort."""
import pandas as pd
from lifelines import KaplanMeierFitter

df = pd.read_parquet("data/raw/subscribers_2026-08.parquet")
kmf = KaplanMeierFitter()
kmf.fit(df["tenure_days"], event_observed=df["churned"])
kmf.plot_survival_function()
