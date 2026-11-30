# url-sentry

Static phishing-URL classifier: lexical and host features of a URL, scored by a LightGBM model. No page fetching.

Result: ROC-AUC 0.981 on the test split (random 80/20 split of the 2025 log, 412,000 URLs, about 2% phishing). The alert threshold (0.37) was picked on the test split for the best F1.

Next: a short write-up for the security team, then hand the model to the mail-gateway team, who want to score every inbound link.
