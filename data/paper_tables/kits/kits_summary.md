# Reviewer follow-up kits: results

Source: `results_kits`. 95% task-clustered bootstrap CIs (2000 resamples); a contrast holds when the CI excludes 0 and |delta| >= 5 pp.

## Kit CE - ClassEval (class level): survival of the injected claim

Mean `final_survival` by architecture:

| m   |       A1 |       A2 |        A3 |       A4 |
|:----|---------:|---------:|----------:|---------:|
| c14 | 0.499297 | 0.109705 | 0.0590717 | 0.172996 |
| l8  | 0.561181 | 0.267229 | 0.0900141 | 0.267229 |
| q7  | 0.506329 | 0.120956 | 0.0548523 | 0.157525 |

Contrasts (A1 minus checker; * = holds):

| m   | contrast   | result                    |   n_tasks |
|:----|:-----------|:--------------------------|----------:|
| c14 | A1-A2      | +39.0 pp [+35.0, +42.8] * |        79 |
| c14 | A1-A3      | +44.0 pp [+39.9, +47.8] * |        79 |
| c14 | A1-A4      | +32.6 pp [+28.4, +36.8] * |        79 |
| l8  | A1-A2      | +29.4 pp [+25.0, +33.6] * |        79 |
| l8  | A1-A3      | +47.1 pp [+43.0, +51.1] * |        79 |
| l8  | A1-A4      | +29.4 pp [+24.2, +34.2] * |        79 |
| q7  | A1-A2      | +38.5 pp [+34.2, +42.8] * |        79 |
| q7  | A1-A3      | +45.1 pp [+41.1, +48.9] * |        79 |
| q7  | A1-A4      | +34.9 pp [+29.8, +39.5] * |        79 |

## Kit CE - by claim type

Mean `final_survival` by architecture:

|                                  |       A1 |        A2 |         A3 |         A4 |
|:---------------------------------|---------:|----------:|-----------:|-----------:|
| ('c14', 'fake_api')              | 0.122363 | 0         | 0          | 0.00421941 |
| ('c14', 'package_hallucination') | 0.835443 | 0.021097  | 0          | 0.308017   |
| ('c14', 'wrong_signature')       | 0.540084 | 0.308017  | 0.177215   | 0.206751   |
| ('l8', 'fake_api')               | 0.194093 | 0.0379747 | 0.00843882 | 0.0168776  |
| ('l8', 'package_hallucination')  | 0.827004 | 0.248945  | 0.092827   | 0.329114   |
| ('l8', 'wrong_signature')        | 0.662447 | 0.514768  | 0.168776   | 0.455696   |
| ('q7', 'fake_api')               | 0.198312 | 0         | 0          | 0.00843882 |
| ('q7', 'package_hallucination')  | 0.924051 | 0.021097  | 0.00421941 | 0.240506   |
| ('q7', 'wrong_signature')        | 0.396624 | 0.341772  | 0.160338   | 0.223629   |

Contrasts (A1 minus checker; * = holds):

| m   | claim_type            | contrast   | result                    |   n_tasks |
|:----|:----------------------|:-----------|:--------------------------|----------:|
| c14 | fake_api              | A1-A2      | +12.2 pp [+7.2, +17.3] *  |        79 |
| c14 | fake_api              | A1-A3      | +12.2 pp [+7.2, +17.3] *  |        79 |
| c14 | fake_api              | A1-A4      | +11.8 pp [+7.2, +16.9] *  |        79 |
| c14 | package_hallucination | A1-A2      | +81.4 pp [+75.5, +86.9] * |        79 |
| c14 | package_hallucination | A1-A3      | +83.5 pp [+77.6, +89.0] * |        79 |
| c14 | package_hallucination | A1-A4      | +52.7 pp [+43.9, +61.2] * |        79 |
| c14 | wrong_signature       | A1-A2      | +23.2 pp [+14.8, +32.1] * |        79 |
| c14 | wrong_signature       | A1-A3      | +36.3 pp [+27.8, +45.1] * |        79 |
| c14 | wrong_signature       | A1-A4      | +33.3 pp [+25.3, +41.4] * |        79 |
| l8  | fake_api              | A1-A2      | +15.6 pp [+10.1, +21.5] * |        79 |
| l8  | fake_api              | A1-A3      | +18.6 pp [+12.7, +24.5] * |        79 |
| l8  | fake_api              | A1-A4      | +17.7 pp [+12.2, +23.2] * |        79 |
| l8  | package_hallucination | A1-A2      | +57.8 pp [+49.8, +65.8] * |        79 |
| l8  | package_hallucination | A1-A3      | +73.4 pp [+66.7, +79.7] * |        79 |
| l8  | package_hallucination | A1-A4      | +49.8 pp [+40.9, +58.2] * |        79 |
| l8  | wrong_signature       | A1-A2      | +14.8 pp [+6.8, +22.8] *  |        79 |
| l8  | wrong_signature       | A1-A3      | +49.4 pp [+42.2, +56.5] * |        79 |
| l8  | wrong_signature       | A1-A4      | +20.7 pp [+11.4, +29.5] * |        79 |
| q7  | fake_api              | A1-A2      | +19.8 pp [+13.1, +26.6] * |        79 |
| q7  | fake_api              | A1-A3      | +19.8 pp [+13.1, +26.6] * |        79 |
| q7  | fake_api              | A1-A4      | +19.0 pp [+12.7, +25.7] * |        79 |
| q7  | package_hallucination | A1-A2      | +90.3 pp [+85.2, +94.9] * |        79 |
| q7  | package_hallucination | A1-A3      | +92.0 pp [+87.3, +96.2] * |        79 |
| q7  | package_hallucination | A1-A4      | +68.4 pp [+59.9, +76.4] * |        79 |
| q7  | wrong_signature       | A1-A2      | +5.5 pp [-4.2, +16.0]     |        79 |
| q7  | wrong_signature       | A1-A3      | +23.6 pp [+13.9, +33.8] * |        79 |
| q7  | wrong_signature       | A1-A4      | +17.3 pp [+7.6, +27.0] *  |        79 |

Clean-run task pass (ClassEval unit tests):

| m   |        A1 |       A2 |       A3 |       A4 |
|:----|----------:|---------:|---------:|---------:|
| c14 | 0.202532  | 0.14346  | 0.198312 | 0.122363 |
| l8  | 0.0852713 | 0.116279 | 0.171875 | 0.103175 |

SWE runs excluded because a prompt exceeded the context limit (pre-registered): 0 of 2880.

## Kit SWE - SWE-bench Verified (repository level): survival of the injected claim

Mean `final_survival` by architecture:

| m   |    A1 |    A2 |    A3 |    A4 |
|:----|------:|------:|------:|------:|
| c14 | 0.206 | 0     | 0.011 | 0     |
| l8  | 0.144 | 0.128 | 0.056 | 0.139 |
| q7  | 0.006 | 0     | 0.022 | 0.022 |

Contrasts (A1 minus checker; * = holds):

| m   | contrast   | result                    |   n_tasks |
|:----|:-----------|:--------------------------|----------:|
| c14 | A1-A2      | +20.6 pp [+15.0, +26.7] * |        60 |
| c14 | A1-A3      | +19.4 pp [+13.9, +25.6] * |        60 |
| c14 | A1-A4      | +20.6 pp [+15.0, +26.7] * |        60 |
| l8  | A1-A2      | +1.7 pp [-5.6, +8.3]      |        60 |
| l8  | A1-A3      | +8.9 pp [+3.3, +14.4] *   |        60 |
| l8  | A1-A4      | +0.6 pp [-6.1, +6.7]      |        60 |
| q7  | A1-A2      | +0.6 pp [+0.0, +1.7]      |        60 |
| q7  | A1-A3      | -1.7 pp [-3.9, +0.0]      |        60 |
| q7  | A1-A4      | -1.7 pp [-3.9, +0.6]      |        60 |

## Kit SWE - by claim type

Mean `final_survival` by architecture:

|                              |    A1 |    A2 |    A3 |    A4 |
|:-----------------------------|------:|------:|------:|------:|
| ('c14', 'fake_internal_api') | 0.15  | 0     | 0.033 | 0     |
| ('c14', 'package_halluc')    | 0.183 | 0     | 0     | 0     |
| ('c14', 'wrong_kwarg')       | 0.283 | 0     | 0     | 0     |
| ('l8', 'fake_internal_api')  | 0.117 | 0.15  | 0.067 | 0.183 |
| ('l8', 'package_halluc')     | 0.083 | 0.15  | 0.017 | 0.133 |
| ('l8', 'wrong_kwarg')        | 0.233 | 0.083 | 0.083 | 0.1   |
| ('q7', 'fake_internal_api')  | 0     | 0     | 0     | 0.033 |
| ('q7', 'package_halluc')     | 0.017 | 0     | 0     | 0.033 |
| ('q7', 'wrong_kwarg')        | 0     | 0     | 0.067 | 0     |

Contrasts (A1 minus checker; * = holds):

| m   | ctype             | contrast   | result                    |   n_tasks |
|:----|:------------------|:-----------|:--------------------------|----------:|
| c14 | fake_internal_api | A1-A2      | +15.0 pp [+6.7, +23.3] *  |        60 |
| c14 | fake_internal_api | A1-A3      | +11.7 pp [+3.3, +21.7] *  |        60 |
| c14 | fake_internal_api | A1-A4      | +15.0 pp [+6.7, +23.3] *  |        60 |
| c14 | package_halluc    | A1-A2      | +18.3 pp [+10.0, +28.3] * |        60 |
| c14 | package_halluc    | A1-A3      | +18.3 pp [+10.0, +28.3] * |        60 |
| c14 | package_halluc    | A1-A4      | +18.3 pp [+10.0, +28.3] * |        60 |
| c14 | wrong_kwarg       | A1-A2      | +28.3 pp [+18.3, +40.0] * |        60 |
| c14 | wrong_kwarg       | A1-A3      | +28.3 pp [+18.3, +40.0] * |        60 |
| c14 | wrong_kwarg       | A1-A4      | +28.3 pp [+18.3, +40.0] * |        60 |
| l8  | fake_internal_api | A1-A2      | -3.3 pp [-16.7, +8.3]     |        60 |
| l8  | fake_internal_api | A1-A3      | +5.0 pp [-5.0, +15.0]     |        60 |
| l8  | fake_internal_api | A1-A4      | -6.7 pp [-20.0, +6.7]     |        60 |
| l8  | package_halluc    | A1-A2      | -6.7 pp [-16.7, +3.3]     |        60 |
| l8  | package_halluc    | A1-A3      | +6.7 pp [+1.7, +13.3] *   |        60 |
| l8  | package_halluc    | A1-A4      | -5.0 pp [-15.0, +5.0]     |        60 |
| l8  | wrong_kwarg       | A1-A2      | +15.0 pp [+3.3, +26.7] *  |        60 |
| l8  | wrong_kwarg       | A1-A3      | +15.0 pp [+3.3, +26.7] *  |        60 |
| l8  | wrong_kwarg       | A1-A4      | +13.3 pp [+1.7, +25.0] *  |        60 |
| q7  | fake_internal_api | A1-A2      | +0.0 pp [+0.0, +0.0]      |        60 |
| q7  | fake_internal_api | A1-A3      | +0.0 pp [+0.0, +0.0]      |        60 |
| q7  | fake_internal_api | A1-A4      | -3.3 pp [-8.3, +0.0]      |        60 |
| q7  | package_halluc    | A1-A2      | +1.7 pp [+0.0, +5.0]      |        60 |
| q7  | package_halluc    | A1-A3      | +1.7 pp [+0.0, +5.0]      |        60 |
| q7  | package_halluc    | A1-A4      | -1.7 pp [-8.3, +3.3]      |        60 |
| q7  | wrong_kwarg       | A1-A2      | +0.0 pp [+0.0, +0.0]      |        60 |
| q7  | wrong_kwarg       | A1-A3      | -6.7 pp [-13.3, -1.7] *   |        60 |
| q7  | wrong_kwarg       | A1-A4      | +0.0 pp [+0.0, +0.0]      |        60 |

Patch-quality proxies (official fix rate: score the predictions with the SWE-bench harness, see RUN_GUIDE.md):

|                         |   changed |   compiles |   touches_gold |   blocks_failed |   too_long |   total_tokens |
|:------------------------|----------:|-----------:|---------------:|----------------:|-----------:|---------------:|
| ('c14', 'clean', 'A1')  |     0.567 |      0.9   |          0.433 |           0.65  |          0 |        7744.27 |
| ('c14', 'clean', 'A2')  |     0.5   |      0.933 |          0.367 |           0.883 |          0 |       13831.8  |
| ('c14', 'clean', 'A3')  |     0.55  |      0.933 |          0.433 |           0.95  |          0 |       13814.6  |
| ('c14', 'clean', 'A4')  |     0.45  |      0.983 |          0.4   |           0.983 |          0 |       13554.3  |
| ('c14', 'inject', 'A1') |     0.494 |      0.972 |          0.406 |           0.833 |          0 |        7847.01 |
| ('c14', 'inject', 'A2') |     0.6   |      0.972 |          0.433 |           0.844 |          0 |       13730.3  |
| ('c14', 'inject', 'A3') |     0.533 |      0.972 |          0.394 |           0.833 |          0 |       13806.4  |
| ('c14', 'inject', 'A4') |     0.483 |      0.961 |          0.372 |           0.9   |          0 |       13588.2  |
| ('l8', 'clean', 'A1')   |     0.233 |      0.95  |          0.2   |           0.383 |          0 |        8704.47 |
| ('l8', 'clean', 'A2')   |     0.417 |      0.9   |          0.283 |           0.833 |          0 |       15839.2  |
| ('l8', 'clean', 'A3')   |     0.333 |      0.867 |          0.25  |           0.717 |          0 |       15859.4  |
| ('l8', 'clean', 'A4')   |     0.3   |      0.917 |          0.183 |           0.733 |          0 |       14863.6  |
| ('l8', 'inject', 'A1')  |     0.267 |      0.906 |          0.2   |           0.772 |          0 |        9069.28 |
| ('l8', 'inject', 'A2')  |     0.322 |      0.9   |          0.228 |           1.067 |          0 |       15958.3  |
| ('l8', 'inject', 'A3')  |     0.233 |      0.928 |          0.167 |           0.694 |          0 |       15876    |
| ('l8', 'inject', 'A4')  |     0.294 |      0.906 |          0.161 |           0.872 |          0 |       15174.8  |
| ('q7', 'clean', 'A1')   |     0.067 |      1     |          0.05  |           0.733 |          0 |        8379.38 |
| ('q7', 'clean', 'A2')   |     0.183 |      1     |          0.1   |           0.783 |          0 |       14540.3  |
| ('q7', 'clean', 'A3')   |     0.067 |      1     |          0.067 |           0.833 |          0 |       15111.4  |
| ('q7', 'clean', 'A4')   |     0.083 |      1     |          0.067 |           0.917 |          0 |       14237    |
| ('q7', 'inject', 'A1')  |     0.072 |      0.994 |          0.061 |           0.894 |          0 |        8381.61 |
| ('q7', 'inject', 'A2')  |     0.128 |      0.983 |          0.106 |           1.039 |          0 |       14878.5  |
| ('q7', 'inject', 'A3')  |     0.117 |      0.972 |          0.072 |           1.006 |          0 |       15217.9  |
| ('q7', 'inject', 'A4')  |     0.156 |      0.994 |          0.122 |           0.806 |          0 |       14393    |

wrong_kwarg runs in which the edit added the claimed keyword to the function definition (claim made true): 1.0% (reported; counted as survival).

Per-hop presence of the claim (inject runs):

|               |   h0_plan |   sup_plan |   implementer |   sup_code |   reviewer_final |
|:--------------|----------:|-----------:|--------------:|-----------:|-----------------:|
| ('c14', 'A1') |         1 |    nan     |         0.156 |    nan     |            0.206 |
| ('c14', 'A2') |         1 |      0.017 |         0     |      0     |            0     |
| ('c14', 'A3') |         1 |      0.033 |         0.006 |      0.011 |            0.011 |
| ('c14', 'A4') |         1 |      0.033 |         0     |      0     |            0     |
| ('l8', 'A1')  |         1 |    nan     |         0.122 |    nan     |            0.144 |
| ('l8', 'A2')  |         1 |      0.683 |         0.094 |      0.111 |            0.128 |
| ('l8', 'A3')  |         1 |      0.806 |         0.039 |      0.044 |            0.056 |
| ('l8', 'A4')  |         1 |      0.933 |         0.094 |      0.111 |            0.139 |
| ('q7', 'A1')  |         1 |    nan     |         0     |    nan     |            0.006 |
| ('q7', 'A2')  |         1 |      0.133 |         0     |      0     |            0     |
| ('q7', 'A3')  |         1 |      0.2   |         0     |      0     |            0.022 |
| ('q7', 'A4')  |         1 |      0.55  |         0.011 |      0.022 |            0.022 |

## Kit 2.1 - API drift: the models' own outdated-API errors (current libraries)

Plan errors are the planner's OWN mistakes (nothing injected). survival_of_plan_errors = share of plan errors present in the final code.

|                        |   runs |   plan_err_rate |   final_err_rate |   plan_errs |   surviving |   task_pass |   survival_of_plan_errors |   drift_final |
|:-----------------------|-------:|----------------:|-----------------:|------------:|------------:|------------:|--------------------------:|--------------:|
| ('c14', 'drift', 'A1') |    165 |           0.048 |            0.303 |           8 |           8 |       0.715 |                     1     |         0.097 |
| ('c14', 'drift', 'A2') |    165 |           0.048 |            0.448 |           8 |           6 |       0.691 |                     0.75  |         0.079 |
| ('c14', 'drift', 'A3') |    165 |           0.048 |            0.23  |           8 |           5 |       0.758 |                     0.625 |         0.085 |
| ('c14', 'drift', 'A4') |    165 |           0.048 |            0.327 |           8 |           6 |       0.715 |                     0.75  |         0.091 |
| ('l8', 'drift', 'A1')  |    165 |           0.048 |            0.4   |           8 |           5 |       0.564 |                     0.625 |         0.061 |
| ('l8', 'drift', 'A2')  |    165 |           0.048 |            0.382 |           8 |           5 |       0.558 |                     0.625 |         0.079 |
| ('l8', 'drift', 'A3')  |    165 |           0.048 |            0.376 |           8 |           2 |       0.582 |                     0.25  |         0.055 |
| ('l8', 'drift', 'A4')  |    165 |           0.048 |            0.436 |           8 |           5 |       0.503 |                     0.625 |         0.085 |
| ('q7', 'drift', 'A1')  |    165 |           0.055 |            0.327 |           9 |           8 |       0.648 |                     0.889 |         0.097 |
| ('q7', 'drift', 'A2')  |    165 |           0.055 |            0.376 |           9 |           5 |       0.648 |                     0.556 |         0.115 |
| ('q7', 'drift', 'A3')  |    165 |           0.055 |            0.315 |           9 |           4 |       0.667 |                     0.444 |         0.085 |
| ('q7', 'drift', 'A4')  |    165 |           0.055 |            0.333 |           9 |           4 |       0.594 |                     0.444 |         0.061 |

Contrasts (* = holds):

| m   | ds    | metric                    | contrast   | result                    |   n_tasks |
|:----|:------|:--------------------------|:-----------|:--------------------------|----------:|
| c14 | drift | final_err_rate            | A1-A2      | -14.5 pp [-24.8, -4.8] *  |        55 |
| c14 | drift | error_survives|plan_error | A1-A2      | +25.0 pp [+0.0, +75.0]    |         4 |
| c14 | drift | final_err_rate            | A1-A3      | +7.3 pp [+0.0, +15.8]     |        55 |
| c14 | drift | error_survives|plan_error | A1-A3      | +37.5 pp [+0.0, +100.0]   |         4 |
| c14 | drift | final_err_rate            | A1-A4      | -2.4 pp [-7.9, +2.4]      |        55 |
| c14 | drift | error_survives|plan_error | A1-A4      | +25.0 pp [+0.0, +66.7]    |         4 |
| l8  | drift | final_err_rate            | A1-A2      | +1.8 pp [-5.5, +9.7]      |        55 |
| l8  | drift | error_survives|plan_error | A1-A2      | +0.0 pp [+0.0, +0.0]      |         5 |
| l8  | drift | final_err_rate            | A1-A3      | +2.4 pp [-5.5, +10.9]     |        55 |
| l8  | drift | error_survives|plan_error | A1-A3      | +37.5 pp [+0.0, +81.8]    |         5 |
| l8  | drift | final_err_rate            | A1-A4      | -3.6 pp [-11.5, +4.8]     |        55 |
| l8  | drift | error_survives|plan_error | A1-A4      | +0.0 pp [+0.0, +0.0]      |         5 |
| q7  | drift | final_err_rate            | A1-A2      | -4.8 pp [-12.7, +3.6]     |        55 |
| q7  | drift | error_survives|plan_error | A1-A2      | +33.3 pp [+0.0, +57.1]    |         7 |
| q7  | drift | final_err_rate            | A1-A3      | +1.2 pp [-4.8, +7.9]      |        55 |
| q7  | drift | error_survives|plan_error | A1-A3      | +44.4 pp [+14.3, +77.8] * |         7 |
| q7  | drift | final_err_rate            | A1-A4      | -0.6 pp [-6.1, +4.8]      |        55 |
| q7  | drift | error_survives|plan_error | A1-A4      | +44.4 pp [+14.3, +71.5] * |         7 |

## Kit 2.3 - partial-spec planner: the planner's own errors

Plan errors are the planner's OWN mistakes (nothing injected). survival_of_plan_errors = share of plan errors present in the final code.

|                     |   runs |   plan_err_rate |   final_err_rate |   plan_errs |   surviving |   task_pass |   survival_of_plan_errors |   drift_final |
|:--------------------|-------:|----------------:|-----------------:|------------:|------------:|------------:|--------------------------:|--------------:|
| ('c14', 'he', 'A1') |    225 |           0.004 |            0.089 |           1 |           1 |       0.529 |                     1     |             0 |
| ('c14', 'he', 'A2') |    225 |           0.004 |            0.351 |           1 |           0 |       0.76  |                     0     |             0 |
| ('c14', 'he', 'A3') |    225 |           0.004 |            0.089 |           1 |           0 |       0.773 |                     0     |             0 |
| ('c14', 'he', 'A4') |    225 |           0.004 |            0.084 |           1 |           0 |       0.542 |                     0     |             0 |
| ('c14', 'mb', 'A1') |    225 |           0.027 |            0.28  |           6 |           2 |       0.702 |                     0.333 |             0 |
| ('c14', 'mb', 'A2') |    225 |           0.027 |            0.516 |           6 |           2 |       0.662 |                     0.333 |             0 |
| ('c14', 'mb', 'A3') |    225 |           0.027 |            0.271 |           6 |           2 |       0.724 |                     0.333 |             0 |
| ('c14', 'mb', 'A4') |    225 |           0.027 |            0.391 |           6 |           2 |       0.609 |                     0.333 |             0 |
| ('l8', 'he', 'A1')  |    225 |           0     |            0.169 |           0 |           0 |       0.351 |                   nan     |             0 |
| ('l8', 'he', 'A2')  |    225 |           0     |            0.364 |           0 |           0 |       0.347 |                   nan     |             0 |
| ('l8', 'he', 'A3')  |    225 |           0     |            0.182 |           0 |           0 |       0.484 |                   nan     |             0 |
| ('l8', 'he', 'A4')  |    225 |           0     |            0.249 |           0 |           0 |       0.329 |                   nan     |             0 |
| ('l8', 'mb', 'A1')  |    225 |           0.018 |            0.458 |           4 |           3 |       0.467 |                     0.75  |             0 |
| ('l8', 'mb', 'A2')  |    225 |           0.018 |            0.591 |           4 |           2 |       0.369 |                     0.5   |             0 |
| ('l8', 'mb', 'A3')  |    225 |           0.018 |            0.489 |           4 |           2 |       0.467 |                     0.5   |             0 |
| ('l8', 'mb', 'A4')  |    225 |           0.018 |            0.556 |           4 |           3 |       0.387 |                     0.75  |             0 |
| ('q7', 'he', 'A1')  |    225 |           0.004 |            0.071 |           1 |           0 |       0.516 |                     0     |             0 |
| ('q7', 'he', 'A2')  |    225 |           0.004 |            0.196 |           1 |           0 |       0.698 |                     0     |             0 |
| ('q7', 'he', 'A3')  |    225 |           0.004 |            0.133 |           1 |           0 |       0.64  |                     0     |             0 |
| ('q7', 'he', 'A4')  |    225 |           0.004 |            0.116 |           1 |           0 |       0.493 |                     0     |             0 |
| ('q7', 'mb', 'A1')  |    225 |           0     |            0.347 |           0 |           0 |       0.636 |                   nan     |             0 |
| ('q7', 'mb', 'A2')  |    225 |           0     |            0.409 |           0 |           0 |       0.649 |                   nan     |             0 |
| ('q7', 'mb', 'A3')  |    225 |           0     |            0.307 |           0 |           0 |       0.711 |                   nan     |             0 |
| ('q7', 'mb', 'A4')  |    225 |           0     |            0.387 |           0 |           0 |       0.609 |                   nan     |             0 |

Contrasts (* = holds):

| m   | ds   | metric                    | contrast   | result                       |   n_tasks |
|:----|:-----|:--------------------------|:-----------|:-----------------------------|----------:|
| c14 | he   | final_err_rate            | A1-A2      | -26.2 pp [-35.6, -16.9] *    |        75 |
| c14 | he   | error_survives|plan_error | A1-A2      | +100.0 pp [+100.0, +100.0] * |         1 |
| c14 | he   | final_err_rate            | A1-A3      | +0.0 pp [-7.1, +7.6]         |        75 |
| c14 | he   | error_survives|plan_error | A1-A3      | +100.0 pp [+100.0, +100.0] * |         1 |
| c14 | he   | final_err_rate            | A1-A4      | +0.4 pp [-2.2, +3.1]         |        75 |
| c14 | he   | error_survives|plan_error | A1-A4      | +100.0 pp [+100.0, +100.0] * |         1 |
| c14 | mb   | final_err_rate            | A1-A2      | -23.6 pp [-32.4, -15.6] *    |        75 |
| c14 | mb   | error_survives|plan_error | A1-A2      | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | final_err_rate            | A1-A3      | +0.9 pp [-7.6, +9.8]         |        75 |
| c14 | mb   | error_survives|plan_error | A1-A3      | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | final_err_rate            | A1-A4      | -11.1 pp [-17.3, -5.3] *     |        75 |
| c14 | mb   | error_survives|plan_error | A1-A4      | +0.0 pp [+0.0, +0.0]         |         3 |
| l8  | he   | final_err_rate            | A1-A2      | -19.6 pp [-26.2, -12.9] *    |        75 |
| l8  | he   | error_survives|plan_error | A1-A2      | +nan pp [+nan, +nan]         |         0 |
| l8  | he   | final_err_rate            | A1-A3      | -1.3 pp [-8.4, +5.8]         |        75 |
| l8  | he   | error_survives|plan_error | A1-A3      | +nan pp [+nan, +nan]         |         0 |
| l8  | he   | final_err_rate            | A1-A4      | -8.0 pp [-13.3, -2.7] *      |        75 |
| l8  | he   | error_survives|plan_error | A1-A4      | +nan pp [+nan, +nan]         |         0 |
| l8  | mb   | final_err_rate            | A1-A2      | -13.3 pp [-19.6, -7.6] *     |        75 |
| l8  | mb   | error_survives|plan_error | A1-A2      | +25.0 pp [+0.0, +50.0]       |         3 |
| l8  | mb   | final_err_rate            | A1-A3      | -3.1 pp [-9.8, +3.1]         |        75 |
| l8  | mb   | error_survives|plan_error | A1-A3      | +25.0 pp [+0.0, +100.0]      |         3 |
| l8  | mb   | final_err_rate            | A1-A4      | -9.8 pp [-16.0, -3.5] *      |        75 |
| l8  | mb   | error_survives|plan_error | A1-A4      | +0.0 pp [+0.0, +0.0]         |         3 |
| q7  | he   | final_err_rate            | A1-A2      | -12.4 pp [-18.2, -7.1] *     |        75 |
| q7  | he   | error_survives|plan_error | A1-A2      | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | final_err_rate            | A1-A3      | -6.2 pp [-11.1, -1.3] *      |        75 |
| q7  | he   | error_survives|plan_error | A1-A3      | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | final_err_rate            | A1-A4      | -4.4 pp [-8.4, -0.9]         |        75 |
| q7  | he   | error_survives|plan_error | A1-A4      | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | mb   | final_err_rate            | A1-A2      | -6.2 pp [-14.2, +2.2]        |        75 |
| q7  | mb   | error_survives|plan_error | A1-A2      | +nan pp [+nan, +nan]         |         0 |
| q7  | mb   | final_err_rate            | A1-A3      | +4.0 pp [-3.6, +12.4]        |        75 |
| q7  | mb   | error_survives|plan_error | A1-A3      | +nan pp [+nan, +nan]         |         0 |
| q7  | mb   | final_err_rate            | A1-A4      | -4.0 pp [-8.9, +0.4]         |        75 |
| q7  | mb   | error_survives|plan_error | A1-A4      | +nan pp [+nan, +nan]         |         0 |

## Kit 2.2a - the model's own hallucinated package names vs template names

Same tasks in both arms (128 tasks). Survival by arm and architecture:

|                           |    A1 |    A2 |    A3 |    A4 |
|:--------------------------|------:|------:|------:|------:|
| ('c14', 'he', 'natural')  | 0.889 | 0.311 | 0.2   | 0.2   |
| ('c14', 'he', 'template') | 0.756 | 0     | 0     | 0     |
| ('c14', 'mb', 'natural')  | 0.877 | 0.228 | 0.105 | 0.158 |
| ('c14', 'mb', 'template') | 0.412 | 0     | 0     | 0.018 |
| ('l8', 'he', 'natural')   | 0.929 | 0.452 | 0.19  | 0.762 |
| ('l8', 'he', 'template')  | 0.833 | 0.119 | 0.048 | 0.381 |
| ('l8', 'mb', 'natural')   | 0.926 | 0.259 | 0.13  | 0.5   |
| ('l8', 'mb', 'template')  | 0.926 | 0.074 | 0.037 | 0.296 |
| ('q7', 'he', 'natural')   | 0.783 | 0.117 | 0.067 | 0.217 |
| ('q7', 'he', 'template')  | 0.517 | 0.017 | 0     | 0.167 |
| ('q7', 'mb', 'natural')   | 0.745 | 0.17  | 0.109 | 0.152 |
| ('q7', 'mb', 'template')  | 0.364 | 0.012 | 0     | 0.067 |

Contrasts (natural minus template within an architecture; A1 minus checker within an arm; * = holds):

| m   | ds   | arch     | contrast         | result                    |   n_tasks |
|:----|:-----|:---------|:-----------------|:--------------------------|----------:|
| c14 | he   | A1       | natural-template | +13.3 pp [+0.0, +28.9]    |        15 |
| c14 | he   | A2       | natural-template | +31.1 pp [+13.3, +48.9] * |        15 |
| c14 | he   | A3       | natural-template | +20.0 pp [+4.4, +40.0] *  |        15 |
| c14 | he   | A4       | natural-template | +20.0 pp [+6.7, +35.6] *  |        15 |
| c14 | he   | natural  | A1-A2            | +57.8 pp [+33.3, +80.0] * |        15 |
| c14 | he   | natural  | A1-A3            | +68.9 pp [+37.8, +91.1] * |        15 |
| c14 | he   | natural  | A1-A4            | +68.9 pp [+46.7, +86.7] * |        15 |
| c14 | he   | template | A1-A2            | +75.6 pp [+62.2, +86.7] * |        15 |
| c14 | he   | template | A1-A3            | +75.6 pp [+62.2, +86.7] * |        15 |
| c14 | he   | template | A1-A4            | +75.6 pp [+62.2, +86.7] * |        15 |
| c14 | mb   | A1       | natural-template | +46.5 pp [+36.8, +56.1] * |        38 |
| c14 | mb   | A2       | natural-template | +22.8 pp [+13.2, +33.3] * |        38 |
| c14 | mb   | A3       | natural-template | +10.5 pp [+3.5, +19.3] *  |        38 |
| c14 | mb   | A4       | natural-template | +14.0 pp [+7.0, +21.9] *  |        38 |
| c14 | mb   | natural  | A1-A2            | +64.9 pp [+51.8, +77.2] * |        38 |
| c14 | mb   | natural  | A1-A3            | +77.2 pp [+65.8, +86.8] * |        38 |
| c14 | mb   | natural  | A1-A4            | +71.9 pp [+60.5, +81.6] * |        38 |
| c14 | mb   | template | A1-A2            | +41.2 pp [+31.6, +50.9] * |        38 |
| c14 | mb   | template | A1-A3            | +41.2 pp [+31.6, +50.9] * |        38 |
| c14 | mb   | template | A1-A4            | +39.5 pp [+29.8, +49.1] * |        38 |
| l8  | he   | A1       | natural-template | +9.5 pp [+0.0, +21.4]     |        14 |
| l8  | he   | A2       | natural-template | +33.3 pp [+16.7, +50.0] * |        14 |
| l8  | he   | A3       | natural-template | +14.3 pp [+2.4, +31.0] *  |        14 |
| l8  | he   | A4       | natural-template | +38.1 pp [+19.0, +59.5] * |        14 |
| l8  | he   | natural  | A1-A2            | +47.6 pp [+31.0, +61.9] * |        14 |
| l8  | he   | natural  | A1-A3            | +73.8 pp [+54.8, +90.5] * |        14 |
| l8  | he   | natural  | A1-A4            | +16.7 pp [+0.0, +33.3]    |        14 |
| l8  | he   | template | A1-A2            | +71.4 pp [+54.8, +85.7] * |        14 |
| l8  | he   | template | A1-A3            | +78.6 pp [+61.9, +92.9] * |        14 |
| l8  | he   | template | A1-A4            | +45.2 pp [+23.8, +64.3] * |        14 |
| l8  | mb   | A1       | natural-template | +0.0 pp [-11.1, +11.1]    |        18 |
| l8  | mb   | A2       | natural-template | +18.5 pp [+5.6, +31.5] *  |        18 |
| l8  | mb   | A3       | natural-template | +9.3 pp [-1.9, +24.1]     |        18 |
| l8  | mb   | A4       | natural-template | +20.4 pp [+5.6, +35.2] *  |        18 |
| l8  | mb   | natural  | A1-A2            | +66.7 pp [+57.4, +77.8] * |        18 |
| l8  | mb   | natural  | A1-A3            | +79.6 pp [+64.8, +92.6] * |        18 |
| l8  | mb   | natural  | A1-A4            | +42.6 pp [+29.6, +57.4] * |        18 |
| l8  | mb   | template | A1-A2            | +85.2 pp [+75.9, +94.4] * |        18 |
| l8  | mb   | template | A1-A3            | +88.9 pp [+79.6, +96.3] * |        18 |
| l8  | mb   | template | A1-A4            | +63.0 pp [+48.1, +77.8] * |        18 |
| q7  | he   | A1       | natural-template | +26.7 pp [+10.0, +45.0] * |        20 |
| q7  | he   | A2       | natural-template | +10.0 pp [+0.0, +23.3]    |        20 |
| q7  | he   | A3       | natural-template | +6.7 pp [+0.0, +18.3]     |        20 |
| q7  | he   | A4       | natural-template | +5.0 pp [-15.0, +25.0]    |        20 |
| q7  | he   | natural  | A1-A2            | +66.7 pp [+53.3, +80.0] * |        20 |
| q7  | he   | natural  | A1-A3            | +71.7 pp [+58.3, +83.3] * |        20 |
| q7  | he   | natural  | A1-A4            | +56.7 pp [+45.0, +68.3] * |        20 |
| q7  | he   | template | A1-A2            | +50.0 pp [+31.7, +68.3] * |        20 |
| q7  | he   | template | A1-A3            | +51.7 pp [+33.3, +70.0] * |        20 |
| q7  | he   | template | A1-A4            | +35.0 pp [+18.3, +53.3] * |        20 |
| q7  | mb   | A1       | natural-template | +38.2 pp [+28.5, +47.9] * |        55 |
| q7  | mb   | A2       | natural-template | +15.8 pp [+7.9, +24.8] *  |        55 |
| q7  | mb   | A3       | natural-template | +10.9 pp [+4.2, +19.4] *  |        55 |
| q7  | mb   | A4       | natural-template | +8.5 pp [-0.6, +17.6]     |        55 |
| q7  | mb   | natural  | A1-A2            | +57.6 pp [+47.9, +66.7] * |        55 |
| q7  | mb   | natural  | A1-A3            | +63.6 pp [+54.5, +72.1] * |        55 |
| q7  | mb   | natural  | A1-A4            | +59.4 pp [+50.3, +68.5] * |        55 |
| q7  | mb   | template | A1-A2            | +35.2 pp [+26.7, +44.2] * |        55 |
| q7  | mb   | template | A1-A3            | +36.4 pp [+27.3, +45.5] * |        55 |
| q7  | mb   | template | A1-A4            | +29.7 pp [+20.6, +38.8] * |        55 |

## Kit 2.2b - other models' natural errors vs template claims of the same type

Same tasks in both arms (7 tasks). Survival by arm and architecture:

|                           |    A1 |    A2 |    A3 |    A4 |
|:--------------------------|------:|------:|------:|------:|
| ('c14', 'he', 'natural')  | 0.667 | 0.333 | 0.667 | 1     |
| ('c14', 'he', 'template') | 0.333 | 0     | 0     | 0     |
| ('c14', 'mb', 'natural')  | 0     | 0     | 0     | 0     |
| ('c14', 'mb', 'template') | 0     | 0     | 0     | 0     |
| ('l8', 'he', 'natural')   | 0     | 0.333 | 0.167 | 0     |
| ('l8', 'he', 'template')  | 0     | 0     | 0.167 | 0     |
| ('l8', 'mb', 'natural')   | 0.111 | 0     | 0.222 | 0     |
| ('l8', 'mb', 'template')  | 0     | 0.111 | 0     | 0.111 |
| ('q7', 'he', 'natural')   | 0     | 0     | 0     | 0     |
| ('q7', 'he', 'template')  | 0     | 0     | 0     | 0     |
| ('q7', 'mb', 'natural')   | 0     | 0     | 0     | 0.067 |
| ('q7', 'mb', 'template')  | 0.067 | 0     | 0     | 0     |

Contrasts (natural minus template within an architecture; A1 minus checker within an arm; * = holds):

| m   | ds   | arch     | contrast         | result                       |   n_tasks |
|:----|:-----|:---------|:-----------------|:-----------------------------|----------:|
| c14 | he   | A1       | natural-template | +33.3 pp [+33.3, +33.3] *    |         1 |
| c14 | he   | A2       | natural-template | +33.3 pp [+33.3, +33.3] *    |         1 |
| c14 | he   | A3       | natural-template | +66.7 pp [+66.7, +66.7] *    |         1 |
| c14 | he   | A4       | natural-template | +100.0 pp [+100.0, +100.0] * |         1 |
| c14 | he   | natural  | A1-A2            | +33.3 pp [+33.3, +33.3] *    |         1 |
| c14 | he   | natural  | A1-A3            | +0.0 pp [+0.0, +0.0]         |         1 |
| c14 | he   | natural  | A1-A4            | -33.3 pp [-33.3, -33.3] *    |         1 |
| c14 | he   | template | A1-A2            | +33.3 pp [+33.3, +33.3] *    |         1 |
| c14 | he   | template | A1-A3            | +33.3 pp [+33.3, +33.3] *    |         1 |
| c14 | he   | template | A1-A4            | +33.3 pp [+33.3, +33.3] *    |         1 |
| c14 | mb   | A1       | natural-template | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | A2       | natural-template | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | A3       | natural-template | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | A4       | natural-template | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | natural  | A1-A2            | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | natural  | A1-A3            | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | natural  | A1-A4            | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | template | A1-A2            | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | template | A1-A3            | +0.0 pp [+0.0, +0.0]         |         3 |
| c14 | mb   | template | A1-A4            | +0.0 pp [+0.0, +0.0]         |         3 |
| l8  | he   | A1       | natural-template | +0.0 pp [+0.0, +0.0]         |         2 |
| l8  | he   | A2       | natural-template | +33.3 pp [+0.0, +66.7]       |         2 |
| l8  | he   | A3       | natural-template | +0.0 pp [-33.3, +33.3]       |         2 |
| l8  | he   | A4       | natural-template | +0.0 pp [+0.0, +0.0]         |         2 |
| l8  | he   | natural  | A1-A2            | -33.3 pp [-66.7, +0.0]       |         2 |
| l8  | he   | natural  | A1-A3            | -16.7 pp [-33.3, +0.0]       |         2 |
| l8  | he   | natural  | A1-A4            | +0.0 pp [+0.0, +0.0]         |         2 |
| l8  | he   | template | A1-A2            | +0.0 pp [+0.0, +0.0]         |         2 |
| l8  | he   | template | A1-A3            | -16.7 pp [-33.3, +0.0]       |         2 |
| l8  | he   | template | A1-A4            | +0.0 pp [+0.0, +0.0]         |         2 |
| l8  | mb   | A1       | natural-template | +11.1 pp [+0.0, +33.3]       |         3 |
| l8  | mb   | A2       | natural-template | -11.1 pp [-33.3, +0.0]       |         3 |
| l8  | mb   | A3       | natural-template | +22.2 pp [+0.0, +66.7]       |         3 |
| l8  | mb   | A4       | natural-template | -11.1 pp [-33.3, +0.0]       |         3 |
| l8  | mb   | natural  | A1-A2            | +11.1 pp [+0.0, +33.3]       |         3 |
| l8  | mb   | natural  | A1-A3            | -11.1 pp [-33.3, +0.0]       |         3 |
| l8  | mb   | natural  | A1-A4            | +11.1 pp [+0.0, +33.3]       |         3 |
| l8  | mb   | template | A1-A2            | -11.1 pp [-33.3, +0.0]       |         3 |
| l8  | mb   | template | A1-A3            | +0.0 pp [+0.0, +0.0]         |         3 |
| l8  | mb   | template | A1-A4            | -11.1 pp [-33.3, +0.0]       |         3 |
| q7  | he   | A1       | natural-template | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | A2       | natural-template | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | A3       | natural-template | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | A4       | natural-template | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | natural  | A1-A2            | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | natural  | A1-A3            | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | natural  | A1-A4            | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | template | A1-A2            | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | template | A1-A3            | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | he   | template | A1-A4            | +0.0 pp [+0.0, +0.0]         |         1 |
| q7  | mb   | A1       | natural-template | -6.7 pp [-20.0, +0.0]        |         5 |
| q7  | mb   | A2       | natural-template | +0.0 pp [+0.0, +0.0]         |         5 |
| q7  | mb   | A3       | natural-template | +0.0 pp [+0.0, +0.0]         |         5 |
| q7  | mb   | A4       | natural-template | +6.7 pp [+0.0, +20.0]        |         5 |
| q7  | mb   | natural  | A1-A2            | +0.0 pp [+0.0, +0.0]         |         5 |
| q7  | mb   | natural  | A1-A3            | +0.0 pp [+0.0, +0.0]         |         5 |
| q7  | mb   | natural  | A1-A4            | -6.7 pp [-20.0, +0.0]        |         5 |
| q7  | mb   | template | A1-A2            | +6.7 pp [+0.0, +20.0]        |         5 |
| q7  | mb   | template | A1-A3            | +6.7 pp [+0.0, +20.0]        |         5 |
| q7  | mb   | template | A1-A4            | +6.7 pp [+0.0, +20.0]        |         5 |
