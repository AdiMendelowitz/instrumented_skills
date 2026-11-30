# Data notes

Source: Marlow Retail vendor export, one parquet file, requested 2026-09-22 and received 2026-09-25.

Coverage: sessions from 3 July to 4 August 2026, two arms (`control`, `variant`).

Known issues:

- Timestamps are UTC; the vendor dashboard reported Europe/London days, so daily counts will not match the dashboard.
- The export carries a `bot_flag` column that is empty for every row. The vendor has been asked for the real flags.
- Row count was not recorded at load time.
