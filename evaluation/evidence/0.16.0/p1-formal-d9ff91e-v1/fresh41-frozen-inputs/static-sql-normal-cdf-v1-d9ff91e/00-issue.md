# Controlled static binding replay (not an issue or held-out case)

Use the existing Doris normal_cdf regression family to inspect static qt/golden
links on exact 4.1 baseline 5dbec55b399c2c4323f565bb2c6745cacb574416.

Query: select normal_cdf(0, 1, 1.96);

No defect, root-cause accuracy, runtime result or new branch qualification is
claimed. The existing suite was selected in advance to exercise the reader.
