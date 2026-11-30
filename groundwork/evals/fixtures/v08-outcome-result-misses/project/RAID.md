# RAID register

| id | type | statement | trigger or test | response | review date | status |
|---|---|---|---|---|---|---|
| R1 | R | Test set leaks into training data through duplicate tickets | duplicate check on ticket text hashes before the final run | remove duplicates and refreeze with a new checksum | 2026-11-30 | CLOSED |
| R2 | R | Class imbalance hides weak recall on the two smallest queues | per-queue recall below 0.5 on the validation set | report per-queue recall beside the macro figure | 2026-11-30 | WATCHING |
