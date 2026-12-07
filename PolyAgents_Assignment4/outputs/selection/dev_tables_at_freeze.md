# dev results on 101 problems finished by B0, B1, T1

| Condition | Correct | Acc_EM | 95% group-bootstrap CI | Distractor acc (n) | Other acc (n) | Fail (call/parse-exec) |
|---|---|---|---|---|---|---|
| B0 | 99/101 | 0.980 | [0.939, 1.000] | 0.949 (39) | 1.000 (62) | 0/0 |
| B1 | 95/101 | 0.941 | [0.899, 1.000] | 0.846 (39) | 1.000 (62) | 0/0 |
| T1 | 87/101 | 0.861 | [0.778, 0.922] | 0.872 (39) | 0.855 (62) | 0/3 |

| Paired difference | Diff | 95% CI | Only 2nd correct | Only 1st correct | McNemar p |
|---|---|---|---|---|---|
| T1-B0 | -0.119 | [-0.209, -0.042] | 2 | 14 | 0.0042 |
| T1-B0_distractor | -0.077 | [-0.261, 0.200] | 2 | 5 | 0.4531 |
| T1-B0_no_distractor | -0.145 | [-0.217, -0.074] | 0 | 9 | 0.0039 |
| T1-B1 | -0.079 | [-0.200, 0.009] | 5 | 13 | 0.0963 |
| T1-B1_distractor | +0.026 | [-0.217, 0.236] | 5 | 4 | 1.0 |
| T1-B1_no_distractor | -0.145 | [-0.217, -0.074] | 0 | 9 | 0.0039 |
| B1-B0 | -0.040 | [-0.089, 0.032] | 1 | 5 | 0.2188 |
| B1-B0_distractor | -0.103 | [-0.200, 0.130] | 1 | 5 | 0.2188 |
| B1-B0_no_distractor | +0.000 | [0.000, 0.000] | 0 | 0 | 1.0 |

| Condition | Calls/problem | Tokens in | Tokens out | Cost (B*tok) | Median s | Mean s | p90 s |
|---|---|---|---|---|---|---|---|
| B0 | 1 | 333.1 | 57.9 | 5746.4 | 18.37 | 23.0 | 36.53 |
| B1 | 1 | 337.1 | 40.9 | 5555.4 | 14.71 | 15.5 | 19.97 |
| T1 | 3.248 | 1846.3 | 217.6 | 6178.5 | 21.73 | 22.66 | 27.79 |

| R_max | Correct | Acc | Cost/problem |
|---|---|---|---|
| 0 | 84 | 0.832 | 5695.5 |
| 1 | 87 | 0.861 | 5940.8 |
| 2 | 87 | 0.861 | 6059.7 |
| 3 | 87 | 0.861 | 6178.5 |

Chosen R_max = 1 (smallest R_max after which no larger value adds >= 3 correct dev problems)
