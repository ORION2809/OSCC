# Additions to the Supplement (sections S2.14 to S2.40, and a new S3)

*To be appended to the existing Supplement (S1 to S4, Tables S1 to S19), which otherwise stands; the checklist at the end replaces its S3. Every analysis in S2.14 to S2.25 and S2.27 to S2.34 was run on 22 December 2026 on the stored features of the repository at commit 786540f, after all datasets of the main text had been scored; the plan was written before each result was seen and is in `analysis/PLAN_22DEC.md`. All of these are post hoc and descriptive; S2.26, S2.35 and S2.38 are planned tests on new slides. Sections S2.27 to S2.34 answer two critical readings of the draft; some of their figures were known when their plan was written, as it says. Operating points here average 1,000 draws of the reference images, those of S1.7 200. The scripts are in `analysis/`. The refitted method reproduced the recorded AUROC of every test set to within 0.002.*

## S2.14 The success criterion with its uncertainty, and a stronger in-domain reference (analyses A2, A8)

Difference: label-free method minus in-domain model; paired bootstrap of cases. The last two columns use an in-domain model with all four combinations of encoder and resolution in place of UNI at the better resolution. For ORCHID both models are evaluated on the 1280×960 images.

**Table S21.**

| Test set | Negative / positive | Difference [95% interval] | Share of resamples within 0.03 | Reference with four views | Difference [95% interval] |
|---|---|---|---|---|---|
| Rahman 100× | 85 / 436 | −0.034 [−0.066 to −0.002] | 0.39 | 0.942 | −0.049 [−0.075 to −0.022] |
| Rahman 400× | 190 / 483 | 0.009 [−0.022 to 0.040] | 0.99 | 0.823 | 0.018 [−0.013 to 0.049] |
| ORCHID, normal | 60 / 1443 | −0.052 [−0.130 to 0.003] | 0.34 | 0.973 | −0.070 [−0.134 to −0.019] |
| TCGA | 35 / 170 | −0.021 [−0.042 to −0.005] | 0.83 | 0.999 | −0.021 [−0.043 to −0.005] |
| NDB-UFES, fine | 28 / 46 | 0.001 [−0.027 to 0.025] | 0.98 | 0.964 | −0.005 [−0.031 to 0.019] |
| NDB-UFES, coarse | 29 / 45 | −0.031 [−0.080 to 0.010] | 0.51 | 0.963 | −0.023 [−0.069 to 0.016] |
| Alexandria 400×, first part | 480 / 62 | 0.000 [0.000 to 0.000] | 1.00 | 1.000 | 0.000 [0.000 to 0.000] |
| OCDC | 569 / 314 | −0.015 [−0.042 to 0.008] | 0.88 | 0.992 | −0.020 [−0.043 to −0.005] |
| ORCHID, OSMF | 247 / 1443 | −0.064 [−0.117 to −0.025] | 0.06 | 0.970 | −0.065 [−0.118 to −0.025] |
| CPTAC | 69 / 111 | −0.005 [−0.012 to −0.000] | 1.00 | 1.000 | −0.004 [−0.011 to 0.000] |
| Alexandria 100× | 424 / 421 | −0.022 [−0.046 to −0.007] | 0.79 | 0.997 | −0.022 [−0.045 to −0.007] |
| Alexandria 400×, further carcinomas | 480 / 391 | 0.000 [0.000 to 0.000] | 1.00 | 1.000 | 0.000 [0.000 to 0.000] |
| SinaiU-OMP, normal (resolution per image) | 71 / 96 | −0.009 [−0.021 to −0.001] | 1.00 | 0.999 | −0.010 [−0.021 to −0.001] |
| Gdańsk, non-neoplastic | 126 / 151 | −0.073 [−0.117 to −0.028] | 0.03 | 0.968 | −0.069 [−0.106 to −0.026] |
| SinaiU-OMP, normal (as pre-specified) | 71 / 96 | −0.029 [−0.052 to −0.010] | 0.59 | 1.000 | −0.028 [−0.052 to −0.010] |
| SinaiU-OMP, normal and benign | 195 / 96 | −0.131 [−0.174 to −0.093] | 0.00 | 0.999 | −0.132 [−0.175 to −0.094] |
| Gdańsk, benign tumors | 168 / 151 | −0.148 [−0.213 to −0.086] | 0.00 | 0.988 | −0.146 [−0.211 to −0.084] |
| Gdańsk, all non-malignant | 294 / 151 | −0.133 [−0.183 to −0.089] | 0.00 | 0.986 | −0.131 [−0.182 to −0.087] |

## S2.15 Alexandria without the patients seen in development (analysis A1)

The 542 images used in development came from normal cases 1 to 28 and carcinoma cases 1 to 4. The dataset's own page gives 66 normal cases in all; 28 at 400× and 61 at 100× therefore share at least 23. Case numbers were taken to denote the same patient at both magnifications. The scores are those of the pre-specified test; only the images evaluated differ.

**Table S22. Alexandria 100×.**

| Images evaluated | Negative / positive | Cases, negative / positive | Label-free method [95% interval] | In-domain |
|---|---|---|---|---|
| All | 424 / 421 | 61 / 41 | 0.975 [0.952 to 0.992] | 0.998 |
| Cases not seen in development | 236 / 377 | 33 / 37 | 0.967 [0.928 to 0.992] | 0.999 |
| Cases seen in development | 188 / 44 | 28 / 4 | 0.972 [0.894 to 1.000] | 0.989 |

## S2.16 Differences between methods with laboratories resampled (analyses A3, A7)

Mean difference in AUROC over the test settings; interval from 10,000 resamples of laboratories; P from an exact sign-flip test on laboratory means.

**Table S23. Comparisons of components.**

| Comparison | Own prevalence, 14 settings, 9 laboratories | P | Carcinoma at 10%, 11 settings, 7 laboratories | P |
|---|---|---|---|---|
| Ensemble − pooled classifier | 0.018 [−0.000 to 0.048] | 0.180 | 0.012 [−0.009 to 0.037] | 0.500 |
| Unweighted average − pooled classifier | 0.012 [−0.005 to 0.039] | 0.488 | 0.011 [−0.008 to 0.035] | 0.406 |
| Weighted − unweighted average | 0.006 [0.004 to 0.009] | 0.004 | 0.001 [−0.004 to 0.004] | 0.906 |
| Full method − ensemble | 0.016 [0.008 to 0.028] | 0.008 | −0.064 [−0.135 to −0.021] | 0.047 |
| Full method − pooled classifier | 0.034 [0.010 to 0.069] | 0.012 | −0.051 [−0.135 to 0.002] | 0.141 |
| Full method − pooled classifier with self-training | 0.013 [−0.002 to 0.035] | 0.250 | 0.004 [−0.033 to 0.032] | 0.844 |
| Anchored − ensemble | 0.015 [0.009 to 0.024] | 0.004 | −0.001 [−0.003 to −0.000] | 0.062 |
| Anchored − full method | −0.000 [−0.005 to 0.004] | 0.730 | 0.062 [0.020 to 0.134] | 0.047 |
| Full method − T3A, no filter | 0.011 [−0.002 to 0.030] | 0.180 | −0.034 [−0.078 to −0.003] | 0.094 |
| Anchored − T3A, no filter | 0.010 [0.000 to 0.025] | 0.090 | 0.028 [−0.014 to 0.085] | 0.219 |
| Anchored − T3A, M = 20 | 0.031 [0.015 to 0.054] | 0.004 | −0.001 [−0.023 to 0.021] | 0.516 |

**Table S24. Adaptation methods applied to every source classifier of the ensemble.** Mean AUROC over the settings (lowest setting).

| Method | Own prevalence, unweighted | Own prevalence, weighted | 10%, unweighted | 10%, weighted |
|---|---|---|---|---|
| None (the ensemble) | 0.925 (0.83) | 0.932 (0.84) | 0.920 (0.80) | 0.921 (0.79) |
| Test-time normalization | 0.924 (0.83) | 0.930 (0.84) | 0.920 (0.82) | 0.920 (0.81) |
| T3A, M = 20 | 0.911 (0.76) | 0.913 (0.77) | 0.894 (0.68) | 0.848 (0.56) |
| T3A, M = 100 | 0.919 (0.77) | 0.919 (0.81) | 0.863 (0.52) | 0.805 (0.41) |
| T3A, no filter | 0.923 (0.73) | 0.922 (0.77) | 0.875 (0.51) | 0.771 (0.29) |
| Full method, for comparison | | 0.947 (0.84) | | 0.857 (0.54) |
| Anchored self-training, for comparison | | 0.947 (0.84) | | 0.920 (0.79) |

## S2.17 Published label-free estimators of performance (analysis A6)

Probabilities come from the mean source-classifier score, calibrated by logistic regression on the development datasets of other laboratories, each scored by classifiers of laboratories other than its own. Rank correlation with the AUROC of the ensemble over 17 settings (14 at 10% prevalence), interval from resampled laboratories. The criterion is that of the original analysis (S2.7).

**Table S25.**

| Estimator | Own prevalence: rank correlation [95% interval] | Mean absolute difference from AUROC | Carcinoma at 10%: rank correlation [95% interval] | Criterion met |
|---|---|---|---|---|
| Average confidence | 0.29 [−0.28 to 0.69] | 0.119 | 0.13 [−0.58 to 0.65] | no |
| Difference of confidences | 0.26 [−0.24 to 0.63] | 0.111 | 0.07 [−0.64 to 0.65] | no |
| ATC | 0.25 [−0.35 to 0.82] | 0.111 | 0.14 [−1.00 to 0.79] | no |
| Confidence-based AUROC | 0.34 [−0.14 to 0.87] | 0.090 | 0.42 [−0.13 to 0.81] | no |
| Agreement of the two encoders | 0.06 [−0.60 to 0.70] | 0.100 | −0.12 [−0.93 to 0.66] | no |
| MaNo | 0.27 [−0.27 to 0.65] | 0.217 | 0.11 [−0.60 to 0.65] | no |
| AUROC from the covariance of ranked predictions | 0.54 [−0.19 to 0.83] | 0.042 | 0.55 [−0.56 to 0.99] | no |

The first three, agreement and MaNo estimate accuracy, not AUROC; their absolute difference from AUROC is given for completeness only. Against accuracy or balanced accuracy at a probability of 0.5, none met the criterion either (highest rank correlation 0.62).

## S2.18 Selection of anchored self-training, and an independent second version (analysis A9)

The written rule (highest mean AUROC over datasets and prevalences, among candidates that lose no more than 0.005 to self-training at the datasets' own prevalence and no more than 0.01 to the ensemble in any cell) was applied to the stored results of the six candidates with each of the nine laboratories removed in turn, and once with the nine development settings only. It chose the reported variant in all ten cases. The candidates had, however, been designed after the failure at low prevalence had been seen on all datasets.

*Second version.* In a parallel analysis of 19 December the prevalence was estimated from the ten reference images as (f − 0.1)/0.9, f being the share of the other images above the reference threshold. The reference images and the lowest-scored half of the estimated negatives served as negatives, the highest-scored half of the estimated positives as positives, and self-training was skipped when the estimate lay below 10% or above 90%. This recipe was chosen among five on the nine development settings alone and then run once on the pre-specified test sets, which had been scored before with the original method. Two marks were set beforehand: no more than 0.03 below the original result at every prevalence from 5% to 95% on at least four of five test sets (**not met, three of five**), and no more than 0.01 lost at the own prevalence on any (met). The mean of the worst AUROC over prevalences rose from 0.824 to 0.920. The figures were reproduced on 22 December from the recovered scripts.

**Table S47. The second version on the pre-specified test sets.** Means of ten draws; AUROC on images other than the ten reference images.

| Test set | Self-training, own prevalence | Self-training, worst from 5% to 95% | Second version, own prevalence | Second version, worst | Ensemble alone, worst |
|---|---|---|---|---|---|
| CPTAC, normal | 0.995 | 0.856 | 0.986 | 0.972 | 0.983 |
| Alexandria 100× | 0.975 | 0.910 | 0.977 | 0.948 | 0.952 |
| Alexandria 400×, further carcinomas | 1.000 | 0.986 | 1.000 | 0.998 | 1.000 |
| SinaiU-OMP, normal | 0.972 | 0.758 | 0.970 | 0.899 | 0.862 |
| Gdańsk, non-neoplastic | 0.900 | 0.611 | 0.891 | 0.783 | 0.787 |
| Gdańsk, benign tumors (descriptive) | 0.843 | 0.734 | 0.898 | 0.776 | 0.794 |
| SinaiU-OMP, normal and benign (descriptive) | 0.868 | 0.697 | 0.917 | 0.772 | 0.788 |


## S2.19 Calibration of probabilities carried over from the source datasets (analysis A10)

The calibrated probability of S2.17 adjusted to each test set's prevalence. A slope of 1 and an intercept of 0 indicate good calibration. Net benefit is compared with treating every image as positive.

**Table S26.**

| Test set | Slope | Intercept (slope fixed at 1) | Scaled Brier score | Net benefit at 0.1 / treat all | Net benefit at 0.3 / treat all |
|---|---|---|---|---|---|
| Rahman 100× | 1.53 | −0.65 | 0.22 | 0.819 / 0.819 | 0.767 / 0.767 |
| Rahman 400× | 1.09 | −1.60 | 0.02 | 0.686 / 0.686 | 0.597 / 0.597 |
| ORCHID, normal | 1.21 | 1.02 | 0.10 | 0.861 / 0.861 | 0.814 / 0.822 |
| TCGA | 3.65 | −0.76 | 0.30 | 0.810 / 0.810 | 0.756 / 0.756 |
| NDB-UFES, fine | 1.65 | −0.37 | 0.68 | 0.583 / 0.580 | 0.533 / 0.459 |
| NDB-UFES, coarse | 1.88 | 1.84 | 0.11 | 0.515 / 0.565 | 0.446 / 0.440 |
| Alexandria 400×, first part | 8.58 | 0.51 | 0.80 | 0.114 / 0.016 | 0.113 / −0.265 |
| OCDC | 1.55 | −1.05 | 0.45 | 0.290 / 0.284 | 0.210 / 0.079 |
| ORCHID, OSMF | 1.31 | 1.14 | 0.22 | 0.745 / 0.747 | 0.672 / 0.675 |
| CPTAC | 4.33 | −0.86 | 0.59 | 0.575 / 0.574 | 0.500 / 0.452 |
| Alexandria 100× | 3.29 | −0.08 | 0.54 | 0.443 / 0.442 | 0.394 / 0.283 |
| Alexandria 400×, further carcinomas | 11.10 | −0.19 | 0.92 | 0.415 / 0.388 | 0.444 / 0.213 |
| SinaiU-OMP, normal (resolution per image) | 1.78 | −0.64 | 0.51 | 0.533 / 0.528 | 0.440 / 0.393 |
| Gdańsk, non-neoplastic | 1.58 | −1.60 | −0.11 | 0.495 / 0.495 | 0.355 / 0.350 |
| SinaiU-OMP, normal and benign | 1.11 | −1.00 | 0.19 | 0.255 / 0.255 | 0.129 / 0.043 |
| Gdańsk, benign tumors | 1.08 | −1.64 | −0.14 | 0.415 / 0.415 | 0.258 / 0.248 |
| Gdańsk, all non-malignant | 1.34 | −1.57 | −0.19 | 0.267 / 0.266 | 0.079 / 0.056 |

Slopes were above 1 almost everywhere and intercepts ranged from −1.6 to 1.8: ranking transferred, probabilities did not. At a threshold of 0.1 the net benefit was no better than treating every image as positive in most sets, because the prevalence in these collections is high.

## S2.20 Spread of the operating point, and number of labeled images (analyses A4, A5, A11)

**Table S27. Sensitivity and specificity at the reference threshold: mean [5th to 95th percentile] over 1,000 draws of the reference images; specificity at 95% sensitivity needs labels and is given for comparison.**

| Test set | Sensitivity, 10 images | Specificity, 10 images | Sensitivity, 50 images | Specificity, 50 images | Specificity at 95% sensitivity |
|---|---|---|---|---|---|
| CPTAC | 0.98 [0.95–1.00] | 0.85 [0.66–1.00] | 0.99 [0.98–0.99] | 0.85 [0.74–1.00] | 1.00 |
| Alexandria 100× | 0.93 [0.81–1.00] | 0.86 [0.66–0.97] | 0.93 [0.88–0.98] | 0.87 [0.82–0.94] | 0.86 |
| Alexandria 400×, further carcinomas | 1.00 [1.00–1.00] | 0.86 [0.67–1.00] | 1.00 [1.00–1.00] | 0.86 [0.77–0.94] | 1.00 |
| SinaiU-OMP, normal (as pre-specified) | 0.92 [0.85–0.97] | 0.85 [0.69–0.98] | 0.93 [0.92–0.94] | 0.84 [0.67–0.95] | 0.73 |
| SinaiU-OMP, normal and benign | 0.64 [0.42–0.86] | 0.85 [0.68–0.97] | 0.64 [0.55–0.74] | 0.86 [0.78–0.92] | 0.41 |
| Gdańsk, non-neoplastic | 0.76 [0.58–0.90] | 0.85 [0.69–0.97] | 0.77 [0.72–0.80] | 0.88 [0.76–0.95] | 0.44 |
| Gdańsk, benign tumors | 0.57 [0.28–0.87] | 0.84 [0.68–0.96] | 0.56 [0.44–0.70] | 0.86 [0.77–0.92] | 0.52 |
| Gdańsk, all non-malignant | 0.61 [0.29–0.85] | 0.85 [0.67–0.97] | 0.63 [0.49–0.75] | 0.86 [0.80–0.92] | 0.47 |
| TCGA | 0.93 [0.85–0.99] | 0.88 [0.68–1.00] | too few images | too few images | 0.91 |
| OCDC | 0.93 [0.80–0.97] | 0.86 [0.66–0.97] | 0.95 [0.92–0.96] | 0.87 [0.80–0.93] | 0.89 |
| ORCHID, normal | 0.78 [0.66–0.88] | 0.85 [0.64–0.97] | 0.77 [0.73–0.82] | 0.88 [0.77–0.94] | 0.40 |
| ORCHID, OSMF | 0.81 [0.69–0.91] | 0.85 [0.69–0.96] | 0.81 [0.76–0.85] | 0.87 [0.79–0.92] | 0.58 |
| Rahman 100× | 0.77 [0.64–0.87] | 0.85 [0.67–0.96] | 0.76 [0.72–0.81] | 0.89 [0.77–0.97] | 0.41 |
| Rahman 400× | 0.65 [0.48–0.82] | 0.85 [0.66–0.99] | 0.65 [0.58–0.71] | 0.85 [0.76–0.92] | 0.29 |
| NDB-UFES, fine | 0.90 [0.87–0.93] | 0.87 [0.56–1.00] | too few images | too few images | 0.64 |
| NDB-UFES, coarse | 0.88 [0.84–0.89] | 0.87 [0.58–1.00] | too few images | too few images | 0.62 |

**Table S28. AUROC of a model trained on labeled images of the target dataset, half of them carcinoma, and of the same model averaged by rank with the label-free ensemble (after the stroke).** Mean over folds and draws; the label-free method is scored on the same folds.

| Test set | Label-free method | 10 images | 20 images | 40 images | 80 images | 160 images |
|---|---|---|---|---|---|---|
| Rahman 100× | 0.907 | 0.821 / 0.910 | 0.896 / 0.931 | 0.919 / 0.936 | 0.937 / 0.942 | – |
| Rahman 400× | 0.844 | 0.710 / 0.803 | 0.775 / 0.832 | 0.812 / 0.846 | 0.814 / 0.846 | 0.823 / 0.850 |
| ORCHID, normal | 0.900 | 0.839 / 0.913 | 0.895 / 0.934 | 0.922 / 0.946 | 0.941 / 0.955 | – |
| ORCHID, OSMF | 0.885 | 0.905 / 0.925 | 0.936 / 0.934 | 0.950 / 0.940 | 0.956 / 0.940 | 0.963 / 0.940 |
| TCGA | 0.983 | 0.990 / 0.995 | 0.998 / 0.996 | 1.000 / 0.996 | – | – |
| NDB-UFES, fine | 0.961 | 0.926 / 0.939 | 0.945 / 0.940 | 0.953 / 0.946 | – | – |
| NDB-UFES, coarse | 0.939 | 0.928 / 0.937 | 0.947 / 0.945 | 0.964 / 0.956 | – | – |
| Alexandria 400×, first part | 1.000 | 0.999 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | – |
| OCDC | 0.974 | 0.979 / 0.980 | 0.988 / 0.982 | 0.990 / 0.982 | 0.990 / 0.981 | 0.991 / 0.982 |
| CPTAC | 0.995 | 0.938 / 0.986 | 0.984 / 0.995 | 0.997 / 0.997 | 0.999 / 0.998 | – |
| Alexandria 100× | 0.975 | 0.937 / 0.973 | 0.967 / 0.979 | 0.978 / 0.981 | 0.988 / 0.986 | 0.995 / 0.989 |
| Alexandria 400×, further carcinomas | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 |
| SinaiU-OMP, normal (resolution per image) | 0.991 | 0.969 / 0.983 | 0.993 / 0.989 | 0.997 / 0.990 | 0.999 / 0.990 | – |
| Gdańsk, non-neoplastic | 0.899 | 0.788 / 0.881 | 0.832 / 0.901 | 0.882 / 0.918 | 0.941 / 0.937 | 0.958 / 0.942 |
| SinaiU-OMP, normal (as pre-specified) | 0.971 | 0.973 / 0.977 | 0.994 / 0.983 | 0.998 / 0.983 | 0.999 / 0.981 | – |
| SinaiU-OMP, normal and benign | 0.865 | 0.959 / 0.956 | 0.984 / 0.962 | 0.993 / 0.964 | 0.997 / 0.964 | – |
| Gdańsk, benign tumors | 0.844 | 0.886 / 0.921 | 0.925 / 0.933 | 0.953 / 0.946 | 0.969 / 0.953 | 0.983 / 0.959 |
| Gdańsk, all non-malignant | 0.856 | 0.810 / 0.880 | 0.867 / 0.908 | 0.917 / 0.923 | 0.955 / 0.937 | 0.974 / 0.945 |

**Table S20. Predictive values implied by the pre-specified tests at three assumed prevalences (moved from the main text).** PPV / NPV.

| Test (sensitivity / specificity) | 5% | 10% | 30% |
|---|---|---|---|
| CPTAC, normal (0.98 / 0.86) | 0.27 / 0.999 | 0.44 / 0.998 | 0.75 / 0.991 |
| Alexandria 100×, normal (0.92 / 0.86) | 0.26 / 0.995 | 0.42 / 0.990 | 0.74 / 0.962 |
| SinaiU-OMP, normal (0.92 / 0.85) | 0.25 / 0.995 | 0.41 / 0.989 | 0.73 / 0.959 |
| Gdańsk, non-neoplastic (0.76 / 0.85) | 0.21 / 0.986 | 0.36 / 0.970 | 0.69 / 0.893 |
| SinaiU-OMP, normal and benign (0.62 / 0.86) | 0.19 / 0.978 | 0.33 / 0.954 | 0.66 / 0.842 |
| Gdańsk, benign tumors (0.57 / 0.84) | 0.16 / 0.974 | 0.28 / 0.946 | 0.60 / 0.820 |

**Table S29. Transfer from Rahman to ORCHID by image scale, with intervals: AUROC on the 1280×960 images [95% interval, patients resampled] / on all images (from `evidence/scale_effect.txt`).**

| Scale | Source: Rahman 100× | Source: Rahman 400× | Source: both |
|---|---|---|---|
| Whole image, resized | 0.51 [0.42–0.60] / 0.59 | 0.49 [0.37–0.70] / 0.63 | 0.33 [0.16–0.51] / 0.56 |
| Nuclei at 16 pixels, two tiles | 0.87 [0.74–0.95] / 0.85 | 0.68 [0.53–0.83] / 0.65 | 0.78 [0.63–0.91] / 0.77 |
| Nuclei at 16 pixels, dense tiles | 0.85 [0.77–0.91] / 0.81 | 0.48 [0.23–0.72] / 0.53 | 0.67 [0.51–0.82] / 0.60 |
| Nuclei at 11 pixels, against whole images | 0.84 [0.71–0.92] / 0.87 | 0.56 [0.43–0.70] / 0.60 | 0.73 [0.60–0.82] / 0.73 |
| Nuclei at 32 pixels, six tiles | 0.58 [0.46–0.76] / 0.53 | 0.91 [0.86–0.97] / 0.43 | 0.81 [0.59–0.95] / 0.44 |

## S2.21 Dysplasia against carcinoma (analysis A12)

NDB-UFES holds a third class, leukoplakia with dysplasia, which the main tests left out. The frozen method was applied to it without change, with source classifiers from other laboratories only. The stored records do not give the patient of an image, so images were resampled as if independent; with 237 images of 69 patients the intervals are too narrow by an unknown amount.

**Table S30. AUROC [95% interval] against carcinoma in NDB-UFES.**

| Magnification; non-malignant class | Negative / positive | Ensemble | Label-free method | In-domain model | Difference, method minus in-domain |
|---|---|---|---|---|---|
| Fine; dysplasia | 45 / 46 | 0.905 [0.833–0.964] | 0.896 [0.815–0.960] | 0.885 [0.808–0.949] | 0.011 [−0.027 to 0.049] |
| Fine; no dysplasia (main text) | 28 / 46 | 0.950 [0.894–0.988] | 0.959 [0.913–0.990] | 0.958 [0.909–0.995] | 0.001 [−0.026 to 0.026] |
| Fine; both | 73 / 46 | 0.921 [0.863–0.972] | 0.924 [0.864–0.975] | 0.921 [0.859–0.972] | 0.003 [−0.034 to 0.041] |
| Coarse; dysplasia | 44 / 45 | 0.857 [0.767–0.933] | 0.893 [0.821–0.955] | 0.915 [0.853–0.965] | −0.021 [−0.083 to 0.030] |
| Coarse; no dysplasia (main text) | 29 / 45 | 0.912 [0.835–0.971] | 0.939 [0.885–0.985] | 0.971 [0.930–0.998] | −0.031 [−0.080 to 0.006] |
| Coarse; both | 73 / 45 | 0.878 [0.804–0.945] | 0.914 [0.852–0.965] | 0.929 [0.869–0.975] | −0.015 [−0.055 to 0.026] |

**Table S31. Images called positive with both leukoplakia types among the negatives, anchored self-training, by the type of the ten reference images (mean of 20 draws).**

| Magnification | Reference images | Carcinoma (sensitivity) | Dysplasia | No dysplasia |
|---|---|---|---|---|
| Fine | Leukoplakia without dysplasia | 91% | 44% | 18% |
| Fine | Leukoplakia with dysplasia | 78% | 7% | 0% |
| Coarse | Leukoplakia without dysplasia | 88% | 46% | 20% |
| Coarse | Leukoplakia with dysplasia | 70% | 10% | 1% |

## S2.22 The choice of margin (analysis A13)

The margin of 0.03 was chosen before the tests. The table gives, for each pre-specified question, the loss against the in-domain model and the verdict at other margins, read from Table 2 of the main text.

**Table S32. "Point": the point estimate lies within the margin. "Excluded": the 95% interval also does.**

| Question | Loss: estimate / upper limit | 0.01 | 0.02 | 0.03 (used) | 0.05 |
|---|---|---|---|---|---|
| CPTAC, normal | 0.005 / 0.012 | point | excluded | excluded | excluded |
| Alexandria 400×, further carcinomas | 0.000 / 0.000 | excluded | excluded | excluded | excluded |
| Alexandria 100×, all | 0.022 / 0.046 | no | no | point | excluded |
| Alexandria 100×, unseen patients (post hoc) | 0.032 / 0.070 | no | no | no | point |
| SinaiU-OMP, normal | 0.029 / 0.052 | no | no | point | point |
| Gdańsk, non-neoplastic | 0.073 / 0.117 | no | no | no | no |
| SinaiU-OMP, normal and benign | 0.131 / 0.174 | no | no | no | no |
| Gdańsk, benign tumors | 0.148 / 0.213 | no | no | no | no |
| Gdańsk, all non-malignant | 0.133 / 0.183 | no | no | no | no |

## S2.23 Tumors of the mouth alone (analysis A15)

TCGA, CPTAC and the Gdańsk catalog cover the head and neck. The tables repeat the main comparison for tumors of the mouth, by the grouping of Table S14 (the same site names in the Gdańsk catalog). No model was refitted; intervals resample cases (2,000). In-domain models were trained on all sites.

**Table S33.**

| Dataset and question | Slides, negative / positive | Cases, negative / positive | Label-free method | In-domain model | Difference |
|---|---|---|---|---|---|
| TCGA, all sites | 35 / 170 | 35 / 170 | 0.977 [0.955–0.994] | 0.998 [0.995–1.000] | −0.021 [−0.043 to −0.005] |
| TCGA, mouth | 25 / 74 | 25 / 74 | 0.967 [0.930–0.994] | 0.997 [0.991–1.000] | −0.030 [−0.065 to −0.005] |
| TCGA, larynx | 9 / 48 | 9 / 48 | 0.975 [0.911–1.000] | 1.000 [1.000–1.000] | −0.025 [−0.089 to 0.000] |
| CPTAC, all sites | 69 / 111 | 67 / 110 | 0.995 [0.988–1.000] | 1.000 [1.000–1.000] | −0.005 [−0.012 to 0.000] |
| CPTAC, mouth | 25 / 53 | 24 / 53 | 0.985 [0.964–0.999] | 1.000 [1.000–1.000] | −0.015 [−0.036 to −0.001] |
| CPTAC, larynx | 38 / 50 | 37 / 49 | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 0.000 [0.000 to 0.000] |
| Gdańsk, non-neoplastic, all carcinomas | 126 / 151 | 59 / 37 | 0.899 [0.845–0.947] | 0.973 [0.939–0.993] | −0.073 [−0.117 to −0.031] |
| Gdańsk, non-neoplastic, carcinomas of the mouth | 126 / 27 | 59 / 8 | 0.933 [0.845–0.992] | 0.931 [0.857–0.993] | 0.003 [−0.054 to 0.038] |
| Gdańsk, non-neoplastic, both from the mouth | 20 / 27 | 11 / 8 | 0.980 [0.912–1.000] | 0.922 [0.793–1.000] | 0.057 [−0.023 to 0.166] |
| Gdańsk, non-neoplastic, carcinomas from elsewhere | 126 / 124 | 59 / 29 | 0.892 [0.831–0.945] | 0.982 [0.955–0.996] | −0.090 [−0.136 to −0.042] |
| Gdańsk, benign tumors, all carcinomas | 168 / 151 | 88 / 37 | 0.842 [0.774–0.899] | 0.990 [0.974–0.999] | −0.148 [−0.215 to −0.090] |
| Gdańsk, benign tumors, carcinomas of the mouth | 168 / 27 | 88 / 8 | 0.843 [0.745–0.935] | 0.974 [0.942–0.999] | −0.131 [−0.231 to −0.046] |
| Gdańsk, benign tumors, both from the mouth | 32 / 27 | 27 / 8 | 0.957 [0.901–0.997] | 0.995 [0.986–1.000] | −0.038 [−0.095 to −0.001] |

In the Gdańsk catalog the carcinomas of the mouth come from eight cases, so these rows describe rather than establish. Site and diagnosis are linked there: 79 of 151 carcinoma slides are laryngeal and 66 of 126 non-neoplastic slides are tonsil.

## S2.24 Patches with little tumor in OCDC (analysis A14)

A patch counted as carcinoma in the main analysis if at least a quarter of it was annotated as tumor. Here the frozen method was run on all 1,020 patches, so that the 137 patches with 1% to 25% tumor also took part, unlabeled, in the combination and the self-training. Slides were resampled (seven identifiers).

**Table S34.**

| Carcinoma patches | Negative / positive | Ensemble | Label-free method | Called positive at the reference threshold |
|---|---|---|---|---|
| A quarter or more tumor | 569 / 314 | 0.943 [0.897–0.980] | 0.969 [0.931–0.991] | 94% |
| Less than a quarter | 569 / 137 | 0.904 [0.868–0.946] | 0.925 [0.895–0.959] | 81% |
| All | 569 / 451 | 0.931 [0.892–0.966] | 0.956 [0.927–0.980] |  |

Of the tumor-free patches 15% were called positive.

## S2.25 Flow of images and slides (TRIPOD+AI item 20a)

![](figures/fig_flow.png)

**Figure S1.** Images or slides available, left out and analyzed in the nine datasets. All selections were made before scoring, by rules in the project's code. TCGA: the slide-selection rule took one carcinoma slide per patient and at most 25 per hospital, tumors of the mouth and a higher recorded share of tumor nuclei first, from patients who had not contributed to an earlier sample used while the method was being built; the median share of tumor nuclei was 75%, as in all eligible slides.

## S2.26 A planned test on cervical biopsies (TissueNet)

**Record.** The plan was written on December 22, 2026, at 12:03 Indian Standard Time and committed with its scripts at 16:35 (`470ac36`), before the first image was opened; the slide list followed (`adaf29d`), then the features (`066c521`) and, after one scoring run that ended at 22:04, the result (`2483f12`). The commits were local: none was public when the test was run, so the order rests on the authors' word. Settings, source classifiers and code were those frozen for the Gdańsk analyses. Before the run the encoders were checked on four Gdańsk slides and reproduced the stored features.

**Slides.** Only slides whose file names begin with S11 were used, read as one contributing hospital; that reading is an inference from the names. Another source appears to hold only carcinomas, so pooling would let the source stand in for the diagnosis. Of 205 planned slides 192 were scored: 92 benign, 26 low-grade, 30 high-grade and 44 invasive. Thirteen were left out by the plan's rule (fewer than three tissue tiles found): nine benign, three low-grade and one high-grade. On eight of them no tissue tile was found at all, on five one or two. Pale or very small biopsies missed by the tissue detector are a possible cause; it was not examined, since changing the reader after the fact would have been tuning. No carcinoma was lost. Because nine benign slides were missing, a tenth meant 10 invasive slides, not the 11 planned.

**Reading the intervals.** Every figure is the mean of 20 draws of ten reference slides, scored on the slides not drawn; for the rare-carcinoma question each draw also took ten of the 44 invasive slides anew. Slides were resampled 1,000 times. The interval for that question therefore describes the average over such pools and is narrower than what one pool with ten carcinomas would show. Patients are not identified, so slides were treated as independent.

**Table S35. AUROC [95% interval].**

| Question (non-invasive / invasive) | Method | 16 tiles, top 30% | 64 tiles, maximum |
|---|---|---|---|
| Benign against invasive (92 / 44) | Ensemble | 0.979 [0.953–0.997] | 0.989 [0.976–0.998] |
| Benign against invasive (92 / 44) | Original self-training | 0.990 [0.973–0.999] | 0.990 [0.971–0.999] |
| Benign against invasive (92 / 44) | Anchored self-training | 0.982 [0.960–0.997] | 0.992 [0.980–0.999] |
| Benign against invasive (92 / 44) | In-domain model | 0.996 [0.985–1.000] | 0.996 [0.988–1.000] |
| The same, a tenth invasive (92 / 10) | Ensemble | 0.972 [0.940–0.996] | 0.985 [0.966–0.998] |
| The same, a tenth invasive (92 / 10) | Original self-training | 0.909 [0.858–0.953] | 0.917 [0.866–0.961] |
| The same, a tenth invasive (92 / 10) | Anchored self-training | 0.972 [0.940–0.996] | 0.985 [0.966–0.998] |
| All non-invasive against invasive (148 / 44) | Ensemble | 0.971 [0.939–0.993] | 0.980 [0.958–0.995] |
| All non-invasive against invasive (148 / 44) | Original self-training | 0.955 [0.922–0.981] | 0.967 [0.939–0.989] |
| All non-invasive against invasive (148 / 44) | Anchored self-training | 0.971 [0.941–0.993] | 0.982 [0.960–0.995] |
| All non-invasive against invasive (148 / 44) | In-domain model | 0.994 [0.984–1.000] | 0.991 [0.976–1.000] |
| Low-grade against invasive (26 / 44) | Ensemble | – | 0.976 |
| High-grade against invasive (30 / 44) | Ensemble | – | 0.957 |

**Table S36. Differences [95% interval].** The rows that decide the criteria are marked A, B and C.

| Comparison | Benign against invasive | The same, a tenth invasive | All non-invasive against invasive |
|---|---|---|---|
| Ensemble: 64 tiles, maximum, minus 16 tiles, top 30% | 0.010 [0.000 to 0.027] (A) | 0.013 [0.000 to 0.033] | 0.010 [0.000 to 0.025] |
| Original self-training: 64 tiles, maximum, minus 16 tiles, top 30% | 0.000 [−0.005 to 0.005] | 0.008 [−0.016 to 0.032] | 0.012 [−0.001 to 0.028] |
| Anchored self-training: 64 tiles, maximum, minus 16 tiles, top 30% | 0.010 [0.001 to 0.023] | 0.013 [0.000 to 0.032] | 0.011 [0.001 to 0.026] |
| Anchored minus original self-training, 64 tiles | 0.002 [−0.004 to 0.013] | 0.068 [0.035 to 0.106] (B) | 0.015 [0.002 to 0.030] |
| Anchored minus ensemble, 64 tiles | 0.003 [0.000 to 0.006] | 0.000 [0.000 to 0.000] (B) | 0.001 [−0.001 to 0.005] |
| Anchored minus in-domain model, 64 tiles | −0.004 [−0.012 to 0.001] (C) | – | −0.009 [−0.024 to 0.005] |
| Anchored minus original self-training, 16 tiles | −0.007 [−0.019 to 0.000] | 0.062 [0.032 to 0.100] | 0.016 [−0.001 to 0.035] |
| Anchored minus ensemble, 16 tiles | 0.003 [−0.001 to 0.010] | 0.000 [0.000 to 0.000] | 0.001 [−0.001 to 0.003] |
| Anchored minus in-domain model, 16 tiles | −0.014 [−0.029 to −0.003] | – | −0.023 [−0.048 to −0.005] |

**Table S37. Mean sensitivity / specificity at the threshold set by ten benign reference slides.**

| Method | Benign against invasive | The same, a tenth invasive | All non-invasive against invasive |
|---|---|---|---|
| Ensemble, 64 tiles | 0.95 / 0.90 | 0.93 / 0.86 | 0.96 / 0.81 |
| Original self-training, 64 tiles | 0.96 / 0.90 | 0.72 / 0.87 | 0.93 / 0.86 |
| Anchored self-training, 64 tiles | 0.95 / 0.90 | 0.93 / 0.86 | 0.96 / 0.81 |
| Ensemble, 16 tiles | 0.93 / 0.89 | 0.91 / 0.85 | 0.93 / 0.84 |
| Original self-training, 16 tiles | 0.96 / 0.90 | 0.74 / 0.85 | 0.88 / 0.86 |
| Anchored self-training, 16 tiles | 0.94 / 0.89 | 0.91 / 0.85 | 0.94 / 0.84 |

**Outcome against the plan.** The expectation written down was that A and B would be met and C would not. A was not informative, because the ensemble with 16 tiles already stood above the limit of 0.97; there was no harm. B and C were met. Benign slides here are normal or nearly normal tissue, so nothing follows for benign tumors or for the mouth.

## S2.27 What acquisition data alone reveal in every test set (analysis A16)

The audit applied to ORCHID in the main text was applied to all test sets of this study. A random forest (500 trees, at least three images per leaf) was given only data that describe how an image was acquired and never the tissue, in five-fold cross-validation by case (mean of five repeats). For photomicrographs these were the width and height of the file, then also the estimated resolution and a sharpness measure; for WSIs the scan resolution with the hospital (TCGA), the prefix of the patient number (CPTAC) or the scanner (Gdańsk). Sharpness and mean color also depend on the tissue and its stain, so values above 0.5 for them need not be artifacts. Mean color was added after the first results had been seen. A value near 0.5 means that these data say nothing about the diagnosis.

**Table S38. AUROC for carcinoma from acquisition data alone.**

| Test set | Size, or scan resolution and origin | With resolution and sharpness | Mean color alone | Label-free method |
|---|---|---|---|---|
| TCGA | 0.92 | – | – | 0.977 |
| OCDC | 0.50 | 0.55 | 0.68 | 0.972 |
| NDB-UFES, fine | 0.50 | 0.76 | 0.66 | 0.959 |
| NDB-UFES, coarse | 0.50 | 0.82 | 0.77 | 0.939 |
| Alexandria 400×, first part | 0.50 | 0.38 | 0.59 | 1.000 |
| ORCHID, OSMF, all image sizes | 0.80 | 0.83 | 0.78 | 0.925 |
| ORCHID, normal, all image sizes | 0.88 | 0.88 | 0.68 | 0.898 |
| Rahman 100× | 0.48 | 0.47 | 0.70 | 0.893 |
| Rahman 400× | 0.49 | 0.48 | 0.63 | 0.841 |
| CPTAC | 0.54 | – | – | 0.995 |
| SinaiU-OMP, normal | 0.96 | 0.99 | 0.95 | 0.971 |
| SinaiU-OMP, normal and benign | 0.84 | 0.94 | 0.90 | 0.867 |
| Alexandria 100× | 0.50 | 0.63 | 0.78 | 0.975 |
| Alexandria 400×, further carcinomas | 0.50 | 0.76 | 0.63 | 1.000 |
| Gdańsk, non-neoplastic | 0.51 | – | – | 0.899 |
| Gdańsk, benign tumors | 0.45 | – | – | 0.842 |
| Gdańsk, all non-malignant | 0.51 | – | – | 0.856 |

Within ORCHID's one shared image size, resolution and sharpness gave 0.51 (normal) and 0.50 (OSMF). In the Gdańsk catalog the name of the organ alone gave 0.79 for non-neoplastic tissue, 0.96 for benign tumors and 0.85 for all non-malignant slides (S2.29). In TCGA 30 of the 35 normal slides, but only 25 of the 170 carcinoma slides, come from one hospital. Within that hospital, whose slides were all scanned at one magnification, the label-free method scored 0.957 [0.878 to 1.000] and the in-domain model 0.997.

## S2.28 SinaiU-OMP within one image size (analysis A17)

In SinaiU-OMP, 54 of the 96 carcinoma images measure 1920×1080 pixels and no other image does. The only sizes shared by carcinoma and normal tissue are 2048×1536 (31 carcinoma, 6 normal) and 3136×2352 (4 and 1). Of the 124 benign images 118 measure 2048×1536.

**Table S39. AUROC on the 2048×1536 images alone.** "On these alone": the ensemble and self-training were run on this subset only; the in-domain model was retrained on it.

| Question | Negative / positive | Label-free method, scores as in the paper | Ensemble | Label-free method on these alone | In-domain on these alone |
|---|---|---|---|---|---|
| Normal | 6 / 31 | 0.960 [0.882 to 1.000] | 0.871 | 0.962 | 1.000 |
| Normal and benign | 124 / 31 | 0.788 [0.689 to 0.869] | 0.713 | 0.813 | 1.000 |
| Ameloblastoma | 22 / 31 | 0.707 | 0.644 | – | – |
| Pleomorphic adenoma | 44 / 31 | 0.736 | 0.643 | – | – |
| Odontogenic keratocyst | 52 / 31 | 0.844 | 0.780 | – | – |

The perfect in-domain value is not a sign of a good model. Within this one image size the mean blue value of an image, without any fitting, separates carcinoma from the rest with an AUROC of 0.999: the classes differ in stain or illumination. A model trained in SinaiU-OMP can use this and a transferred one cannot be expected to. The dataset therefore gives no reliable estimate of either the accuracy of transfer or its distance from a local model.

## S2.29 The Gdańsk catalog by case and by organ (analysis A18)

The criterion was applied to slides, as written beforehand. The catalog's diagnosis belongs to the case, and a slide of a carcinoma case need not contain tumor. A case's score is the mean over its slides.

**Table S40. AUROC [95% interval] by case.**

| Question | Cases, negative / positive | Label-free method | In-domain | Difference |
|---|---|---|---|---|
| Non-neoplastic | 57 / 37 | 0.955 [0.908 to 0.988] | 0.969 [0.933 to 0.995] | −0.014 [−0.045 to 0.010] |
| Benign tumors | 88 / 37 | 0.896 [0.834 to 0.943] | 0.994 [0.982 to 1.000] | −0.098 [−0.160 to −0.049] |
| All non-malignant | 144 / 37 | 0.895 [0.842 to 0.940] | 0.990 [0.978 to 0.998] | −0.096 [−0.146 to −0.052] |

**Table S41. AUROC by slide within organs that hold both classes.** Organs with at least ten slides of each class are named; the last column of figures counts only pairs of slides from the same organ.

| Question | Tonsil (slides; cases): method / in-domain | Larynx (slides; cases): method / in-domain | Pairs within the same organ: method / in-domain | Share of all pairs |
|---|---|---|---|---|
| Non-neoplastic | 66 / 32; 26 / 14: 0.977 / 0.994 | 13 / 79; 13 / 7: 0.957 / 0.997 | 0.970 / 0.993 | 17% |
| Benign tumors | – | – | 0.982 / 1.000 | 1% |
| All non-malignant | 67 / 32; 27 / 14: 0.987 / 0.990 | 15 / 79; 15 / 7: 0.970 / 1.000 | 0.980 / 0.992 | 8% |

Part of the shortfall on non-neoplastic tissue therefore comes from comparing organs with one another. For benign tumors the question can't be settled: they lie mostly in the parotid and the jaws, carcinomas mostly in the larynx and tonsil, and hardly any pair shares an organ. The in-domain reference for them (0.990) may rest in part on the organ.

## S2.30 Comparison of methods, development and pre-specified tests apart (analysis A19)

Table S23 averages nine development settings, with which the method was tuned, and five pre-specified tests.

**Table S42. Mean AUROC, and mean difference [interval from resampled laboratories; settings in which it is positive].**

| | Development, own prevalence | Pre-specified, own prevalence | Development, 10% | Pre-specified, 10% |
|---|---|---|---|---|
| Pooled classifier | 0.895 | 0.946 | 0.881 | 0.942 |
| Pooled classifier with self-training | 0.912 | 0.974 | 0.844 | 0.864 |
| Unweighted average | 0.915 | 0.944 | 0.901 | 0.942 |
| Ensemble | 0.921 | 0.950 | 0.906 | 0.939 |
| Full method | 0.934 | 0.971 | 0.882 | 0.828 |
| Anchored self-training | 0.936 | 0.967 | 0.905 | 0.937 |
| Ensemble − pooled | 0.027 [0.002 to 0.064; 5 of 9] | 0.004 [−0.009 to 0.024; 2 of 5] | 0.025 [−0.002 to 0.054; 4 of 6] | −0.004 [−0.025 to 0.019; 2 of 5] |
| Full method − pooled | 0.039 [0.007 to 0.082; 6 of 9] | 0.025 [0.004 to 0.058; 5 of 5] | 0.001 [−0.043 to 0.040; 3 of 6] | −0.115 [−0.247 to −0.026; 1 of 5] |
| Full method − pooled with self-training | 0.022 [−0.001 to 0.051; 7 of 9] | −0.002 [−0.009 to 0.006; 1 of 5] | 0.038 [0.020 to 0.069; 5 of 6] | −0.036 [−0.079 to −0.008; 1 of 5] |
| Full method − ensemble | 0.013 [0.004 to 0.020; 6 of 9] | 0.021 [0.005 to 0.046; 4 of 5] | −0.024 [−0.047 to 0.006; 1 of 6] | −0.111 [−0.222 to −0.026; 0 of 5] |
| Weighted − unweighted | 0.006 [0.003 to 0.010; 8 of 9] | 0.007 [0.003 to 0.012; 4 of 5] | 0.005 [0.002 to 0.006; 5 of 6] | −0.004 [−0.010 to 0.001; 1 of 5] |

For the pre-specified tests see also Table S53. The pre-specified tests come from four laboratories, so their intervals are rough. SinaiU-OMP enters these comparisons with resolution estimated per image, a post hoc version (full method 0.989); with the version tested first (0.971) the means over 14 settings change from 0.913 to 0.910 (pooled), 0.932 to 0.929 (ensemble) and 0.947 to 0.946 (full method) (analysis A23).

## S2.31 False alarms by diagnosis, for two kinds of reference images (analysis A20)

The threshold is the mean of ten reference images plus 1.2816 standard deviations. With ten images from a normal distribution a new non-malignant image falls below it with a probability of 0.87, not 0.90. Which non-malignant images serve as references decides what the threshold means. Mean share called positive [5th to 95th percentile] over 1,000 draws; label-free method, one run on all images of the dataset.

**Table S43.**

| Dataset | Diagnosis | n | Ten normal or non-neoplastic references | Ten references from all non-malignant images |
|---|---|---|---|---|
| SinaiU-OMP | Carcinoma (sensitivity) | 96 | 93% [86–97] | 64% [38–86] |
| SinaiU-OMP | Normal | 71 | 14% [3–33] | 1% [0–5] |
| SinaiU-OMP | Ameloblastoma | 22 | 72% [68–82] | 34% [0–68] |
| SinaiU-OMP | Pleomorphic adenoma | 50 | 70% [48–88] | 30% [7–51] |
| SinaiU-OMP | Odontogenic keratocyst | 52 | 58% [38–73] | 14% [0–43] |
| Gdańsk | Carcinoma (sensitivity) | 151 | 75% [56–85] | 62% [32–86] |
| Gdańsk | Inflamed tonsil or pharynx | 72 | 8% [0–26] | 5% [0–27] |
| Gdańsk | Cyst | 16 | 3% [0–14] | 2% [0–12] |
| Gdańsk | Other non-neoplastic lesion | 38 | 24% [9–43] | 17% [0–42] |
| Gdańsk | Benign odontogenic or jaw tumor | 36 | 53% [36–64] | 44% [23–66] |
| Gdańsk | Benign salivary gland tumor | 95 | 26% [15–37] | 19% [1–38] |
| Gdańsk | Papilloma | 17 | 1% [0–6] | 1% [0–6] |
| Gdańsk | Other benign tumor | 20 | 5% [5–5] | 4% [0–6] |

## S2.32 What anchored self-training does when carcinoma is rare (analysis A21)

Twenty draws of ten reference images per set. The step does nothing when fewer than three images are confidently positive.

**Table S44. Share of runs in which no self-training took place, and mean gain in AUROC over the ensemble.**

| Test set | Own prevalence | 10% | 5% |
|---|---|---|---|
| TCGA | 0%; 0.016 | – | – |
| OCDC | 45%; 0.018 | 100%; 0.000 | 100%; 0.000 |
| NDB-UFES, fine | 0%; 0.007 | – | – |
| NDB-UFES, coarse | 0%; 0.021 | – | – |
| Alexandria 400×, first part | 95%; −0.000 | 95%; 0.000 | 100%; 0.000 |
| ORCHID, OSMF, all image sizes | 0%; 0.023 | 95%; −0.001 | 95%; 0.000 |
| ORCHID, normal, all image sizes | 0%; 0.034 | 90%; −0.002 | 90%; −0.001 |
| Rahman 100× | 0%; 0.012 | 100%; 0.000 | – |
| Rahman 400× | 15%; 0.004 | 95%; −0.000 | 100%; 0.000 |
| CPTAC | 0%; 0.007 | 85%; −0.004 | – |
| SinaiU-OMP, normal | 0%; 0.042 | 90%; −0.001 | – |
| SinaiU-OMP, normal and benign | 75%; 0.008 | 95%; 0.000 | 95%; −0.001 |
| Alexandria 100× | 0%; 0.009 | 85%; −0.002 | 95%; −0.001 |
| Alexandria 400×, further carcinomas | 0%; 0.000 | 100%; 0.000 | 100%; 0.000 |
| Gdańsk, non-neoplastic | 15%; 0.038 | 95%; 0.001 | 100%; 0.000 |
| Gdańsk, benign tumors | 45%; 0.013 | 85%; −0.012 | 90%; −0.007 |
| Gdańsk, all non-malignant | 90%; −0.000 | 100%; 0.000 | 100%; 0.000 |
| TissueNet, benign against invasive | 50%; 0.002 | 95%; −0.000 | – |

At 10% the step was withheld in 85% to 100% of runs, and in 19 of the 20 runs of the planned test on TissueNet. Its value there is that it recognizes when not to adapt.

## S2.33 Near-duplicate images (analysis A22)

A search for near-identical images (correlation of thumbnails above 0.95) had found six pairs inside SinaiU-OMP (two of carcinoma, three of normal tissue, one of keratocysts) and four inside Alexandria, all between files with different case numbers (three pairs of cases 19 and 22 at 400×, one of cases 30 and 31 at 100×). None joins two classes or two datasets. Each pair counts as one image here.

**Table S45. AUROC difference from the in-domain model [95% interval].**

| Test set | Images left out | All images | Without near-duplicates |
|---|---|---|---|
| SinaiU-OMP, normal | 5 | −0.029 [−0.052 to −0.011] | −0.027 [−0.050 to −0.010] |
| SinaiU-OMP, normal and benign | 6 | −0.131 [−0.177 to −0.092] | −0.130 [−0.175 to −0.089] |
| Alexandria 100× | 1 | −0.022 [−0.044 to −0.007] | −0.022 [−0.044 to −0.007] |
| Alexandria 400×, further carcinomas | 3 | 0.000 [−0.000 to 0.000] | 0.000 [−0.000 to 0.000] |

No verdict changes.

## S2.34 Development datasets (moved from the main text)

**Table S46. Laboratory left out in turn: AUROC [95% interval] of the label-free method and paired difference from the in-domain model.** The differences for ORCHID are computed on its 1280×960 images, the two AUROC values beside them on all sizes (label-free) and on 1280×960 (in-domain), so these rows do not subtract. OCDC holds seven slides; its intervals are unreliable.

| Test set | Negative / positive | Label-free method | In-domain | Difference [95% interval] |
|---|---|---|---|---|
| TCGA frozen sections | 35 / 170 | 0.977 [0.952–0.994] | 0.998 | −0.021 [−0.042 to −0.005] |
| OCDC | 569 / 314 | 0.972 [0.933–0.992] | 0.986 | −0.015 [−0.042 to 0.008] |
| NDB-UFES, fine | 28 / 46 | 0.959 [0.915–0.990] | 0.958 | 0.001 [−0.027 to 0.025] |
| NDB-UFES, coarse | 29 / 45 | 0.939 [0.891–0.987] | 0.971 | −0.031 [−0.080 to 0.010] |
| Alexandria 400×, first part | 480 / 62 | 1.000 | 1.000 | 0.000 |
| ORCHID, OSMF | 579 / 1,964 | 0.924 [0.892–0.956] | 0.968 | −0.064 [−0.117 to −0.025] |
| ORCHID, normal | 280 / 1,964 | 0.899 [0.858–0.931] | 0.955 | −0.052 [−0.130 to 0.003] |
| Rahman 100× | 85 / 436 | 0.893 [0.863–0.924] | 0.928 | −0.034 [−0.066 to −0.002] |
| Rahman 400× | 190 / 483 | 0.841 [0.810–0.868] | 0.832 | 0.009 [−0.022 to 0.040] |

For OCDC the earlier Supplement gives 0.969, from a run that also held the 137 patches set aside. In the Gdańsk catalog 59 cases have non-neoplastic slides; two of them also have carcinoma slides and count as carcinoma in the analysis by case (57 against 37).

![](figures/fig_tiles.png)

**Figure S2.** Whole-slide images of the Gdańsk catalog: AUROC of the ensemble by WSI against the number of tiles read per WSI, for three of the four summaries of a source classifier's tile scores that were compared. Gray bars: in-domain reference given the same tiles and summary. The values in the main text are those after anchored self-training. A development analysis on slides that had already been tested.

## S2.35 A planned test on skin tumors of dogs (CATCH), and the acquisition audit of both planned tests (analysis A24)

**Why dogs.** The revised benign-aware classifier (S1.6) was developed on the only two open sources that hold benign oral or jaw tumors beside squamous cell carcinoma. About 45 collections were checked on December 22, 2026; none of human tissue was found that had enough squamous cell carcinomas and benign epithelial tumors from one laboratory without an access request or terms to accept. One had been overlooked, because its public description does not name its benign tumors; it is used in S2.38. CATCH holds 350 slides of seven skin tumors from 282 dogs, from the biopsy archive of one laboratory, under CC BY 4.0. It can show whether classifiers taught on benign human jaw and salivary tumors reduce false alarms on a benign epithelial tumor in a laboratory, organ and species they never saw. It can't confirm anything for human oral slides, and a failure could have come from the species.

**Record.** The plan was written on December 22, 2026, at 22:19 Indian Standard Time and committed with its scripts at 22:33 (`f59d765`) before any image, preview or annotation of the collection was opened; the slide list followed (`4f6b560`), then the features (`b3284cf`) and, after one scoring run on December 23 at about 02:28, the result (`7059c80`). The commits were local and not public at the time. The recorded expectation was that the criterion would not be met.

**Slides.** All 50 slides of squamous cell carcinoma (33 dogs), 50 of trichoblastoma (38) and 50 of histiocytoma (48). None was left out. The first 16 of up to 64 tissue tiles were used with the mean of the top 30%, the setting in which the classifier was developed. Dogs were resampled (1,000).

**Criterion.** For trichoblastoma against carcinoma, a higher AUROC of the revised classifier than of the pre-specified method, with an interval excluding zero; not informative if the pre-specified method reached 0.97 or stayed below 0.60, or if the in-domain model stayed below 0.90.

**Table S48. AUROC [95% interval] against squamous cell carcinoma.** The two anchored versions are means over 20 draws of ten reference slides.

| Method | Trichoblastoma (criterion) | Trichoblastoma and histiocytoma | Histiocytoma alone |
|---|---|---|---|
| Ensemble | 0.768 [0.673 to 0.858] | 0.622 [0.518 to 0.726] | 0.464 |
| Pre-specified method | 0.956 [0.919 to 0.986] | 0.596 [0.502 to 0.685] | 0.274 |
| Auxiliary classifier alone | 0.958 [0.917 to 0.990] | 0.852 [0.784 to 0.910] | 0.744 |
| **Revised benign-aware classifier** | 0.998 [0.992 to 1.000] | 0.774 [0.698 to 0.843] | 0.549 |
| Ensemble, 64 tiles and their maximum | 0.969 [0.928 to 0.995] | 0.923 [0.867 to 0.964] | 0.873 |
| Anchored self-training | 0.816 [0.736 to 0.891] | 0.594 [0.499 to 0.681] | – |
| Benign-aware classifier, anchored | 0.923 [0.878 to 0.963] | 0.725 [0.643 to 0.798] | – |
| In-domain model | 1.000 [1.000 to 1.000] | 1.000 [1.000 to 1.000] | 1.000 |

**Table S49. Differences [95% interval], and mean sensitivity / specificity at the threshold set by ten slides** (trichoblastomas in both columns).

| | Trichoblastoma | Trichoblastoma and histiocytoma |
|---|---|---|
| Revised classifier − pre-specified method (**criterion**) | 0.042 [0.013 to 0.077] | 0.177 [0.133 to 0.224] |
| Anchored: with − without the auxiliary classifier | 0.107 [0.063 to 0.157] | 0.132 [0.098 to 0.172] |
| Self-training − ensemble | 0.188 [0.116 to 0.265] | −0.026 [−0.085 to 0.038] |
| Ensemble, 64 − 16 tiles | 0.201 [0.119 to 0.289] | 0.301 [0.217 to 0.386] |
| Revised classifier − in-domain | −0.002 [−0.008 to 0.000] | −0.226 [−0.302 to −0.157] |
| Ensemble: sensitivity / specificity | 0.61 / 0.88 | 0.64 / 0.50 |
| Pre-specified method: sensitivity / specificity | 0.85 / 0.86 | 0.75 / 0.39 |
| Auxiliary classifier alone: sensitivity / specificity | 0.89 / 0.88 | 0.92 / 0.57 |
| Revised benign-aware classifier: sensitivity / specificity | 0.99 / 0.92 | 0.99 / 0.40 |
| Ensemble, 64 tiles and their maximum: sensitivity / specificity | 0.86 / 0.92 | 0.90 / 0.67 |
| Anchored self-training: sensitivity / specificity | 0.65 / 0.89 | 0.72 / 0.43 |
| Benign-aware classifier, anchored: sensitivity / specificity | 0.82 / 0.89 | 0.93 / 0.44 |

**Outcome against the plan.** The criterion was met. The plan allows this sentence and no more: the revised classifier also reduced false alarms on a benign epithelial tumor of canine skin. For both benign tumors together it improved on the pre-specified method but stayed far from useful, and histiocytoma, a tumor of round cells unlike anything among its benign teachers, was not separated from carcinoma. The 64-tile rule, scored here without a criterion, gave large gains; as this was not the question asked, it is an observation only.

**Acquisition audit (post hoc).** Two scanners of one maker were used, at 0.2533 and 0.2524 µm per pixel. All but one of the 50 carcinomas, but only 35 of the trichoblastomas and 31 of the histiocytomas, came from the first. Scan resolution alone therefore gave an AUROC of 0.589 for trichoblastoma against carcinoma and 0.626 for both benign tumors; with the scanned width and height, which also reflect specimen size, 0.671 and 0.757. On the slides of the first scanner alone (35 and 49) the pre-specified method scored 0.962 [0.919 to 0.992], the revised classifier 1.000 [1.000 to 1.000] and the difference was 0.038 [0.008 to 0.081]. In TissueNet all slides scored had one scan resolution and one nominal size (0.500).

## S2.36 False alarms of other classifiers, of image size, and further checks after a second reading (analyses A25 to A29, A33)

Planned in the repository on December 23, 2026, after a critical reading of the rewritten manuscript and before any of these figures was computed. All are post hoc.

**Is it this method, or any transferred classifier? (A25)** The threshold was set as in the main text by ten normal (SinaiU-OMP) or non-neoplastic (Gdańsk) reference images. "Pooled": one classifier trained on all source datasets together. "In-domain": scores of images left out in cross-validation, benign lesions among the training negatives. "Ten labeled images": five carcinomas and five images drawn from all non-malignant ones, 40 draws; the cases used for training or reference were not scored.

**Table S50. Share called carcinoma: mean [5th to 95th percentile over draws], in percent.**

| Diagnosis | Label-free method | Ensemble | Pooled classifier | Pooled, self-training | In-domain model | Ten labeled images |
|---|---|---|---|---|---|---|
| SinaiU-OMP: Carcinoma (sensitivity) | 93 [86–97] | 84 [75–91] | 68 [45–88] | 79 [65–91] | 100 [99–100] | 77 [57–97] |
| SinaiU-OMP: Normal tissue | 14 [3–33] | 12 [2–38] | 15 [2–36] | 14 [2–38] | 12 [2–30] | 12 [0–26] |
| SinaiU-OMP: Ameloblastoma | 72 [68–82] | 69 [45–91] | 37 [9–77] | 46 [32–64] | 1 [0–5] | 4 [0–28] |
| SinaiU-OMP: Pleomorphic adenoma | 70 [48–88] | 61 [38–80] | 45 [14–78] | 66 [52–80] | 11 [10–12] | 7 [0–21] |
| SinaiU-OMP: Odontogenic keratocyst | 58 [38–73] | 46 [27–67] | 4 [0–17] | 0 [0–2] | 2 [0–4] | 4 [0–20] |
| SinaiU-OMP: AUROC, all non-malignant | 0.867 | 0.829 | 0.822 | 0.850 | 0.999 | 0.953 |
| Gdańsk: Carcinoma (sensitivity) | 75 [56–85] | 71 [60–80] | 73 [57–83] | 73 [44–91] | 94 [89–99] | 45 [14–72] |
| Gdańsk: Inflamed tonsil or pharynx | 8 [0–26] | 10 [1–31] | 11 [2–23] | 6 [0–21] | 13 [1–32] | 16 [0–52] |
| Gdańsk: Cyst | 3 [0–14] | 12 [0–31] | 21 [0–43] | 12 [0–47] | 1 [0–7] | 2 [0–8] |
| Gdańsk: Other non-neoplastic lesion | 24 [9–43] | 12 [0–32] | 15 [3–30] | 24 [9–41] | 17 [6–41] | 10 [0–32] |
| Gdańsk: Benign odontogenic or jaw tumor | 53 [36–64] | 39 [36–44] | 54 [42–61] | 60 [47–67] | 16 [6–31] | 13 [0–29] |
| Gdańsk: Benign salivary gland tumor | 26 [15–37] | 19 [12–27] | 30 [16–43] | 32 [20–38] | 2 [0–6] | 2 [0–10] |
| Gdańsk: Papilloma | 1 [0–6] | 0 [0–0] | 2 [0–6] | 2 [0–6] | 0 [0–0] | 3 [0–12] |
| Gdańsk: Other benign tumor | 5 [5–5] | 2 [0–5] | 5 [5–10] | 5 [5–5] | 2 [0–15] | 3 [0–13] |
| Gdańsk: AUROC, all non-malignant | 0.856 | 0.837 | 0.809 | 0.817 | 0.989 | 0.833 |

Every classifier that was carried over called many benign jaw and salivary tumors carcinoma. Odontogenic keratocysts were called by the ensembles and not by the pooled classifiers, at the price of a lower sensitivity. Models taught with local benign lesions called few of them. With only ten labels they did so at a sensitivity of 77% and 45%, so ten labels do not settle the matter.

**Does image size explain the false alarms? (A26)** In SinaiU-OMP image size alone separates benign from normal images with an AUROC of 0.931, because 118 of 124 benign images but only six of 71 normal ones measure 2048×1536 pixels. Within that size the label-free method called 72% [68–82] of 22 ameloblastomas, 66% [41–86] of 44 pleomorphic adenomas, 58% [38–73] of 52 keratocysts and 10% [0–25] of 6 normal images carcinoma (means over draws). In the other sizes the share of normal images was 15% [4–34] of 65. The size of the image therefore does not account for the false alarms. Stain, which also differs between the classes (S2.28), remains possible, and six normal images are few.

**Intervals that include the cases (A27).** The ranges in Table S43 show only what the choice of reference images does. Here the cases of each diagnosis were resampled as well (2,000 times).

**Table S51. Share called carcinoma by the label-free method: mean [95% interval], in percent.**

| Diagnosis | Images / cases | Ten normal or non-neoplastic references | Ten references from all non-malignant images |
|---|---|---|---|
| SinaiU-OMP: Carcinoma (sensitivity) | 96 / 96 | 93 [84–99] | 65 [30–93] |
| SinaiU-OMP: Normal tissue | 71 / 71 | 14 [0–40] | 1 [0–6] |
| SinaiU-OMP: Ameloblastoma | 22 / 22 | 72 [50–91] | 33 [0–76] |
| SinaiU-OMP: Pleomorphic adenoma | 50 / 50 | 70 [40–94] | 30 [4–59] |
| SinaiU-OMP: Odontogenic keratocyst | 52 / 52 | 58 [33–81] | 13 [0–49] |
| Gdańsk: Carcinoma (sensitivity) | 151 / 37 | 76 [53–90] | 62 [23–91] |
| Gdańsk: Inflamed tonsil or pharynx | 72 / 26 | 9 [0–38] | 4 [0–33] |
| Gdańsk: Cyst | 16 / 8 | 3 [0–27] | 2 [0–22] |
| Gdańsk: Other non-neoplastic lesion | 38 / 25 | 22 [0–56] | 15 [0–53] |
| Gdańsk: Benign odontogenic or jaw tumor | 36 / 12 | 54 [21–85] | 43 [6–83] |
| Gdańsk: Benign salivary gland tumor | 95 / 47 | 25 [8–45] | 19 [0–44] |
| Gdańsk: Papilloma | 17 / 15 | 2 [0–13] | 1 [0–12] |
| Gdańsk: Other benign tumor | 20 / 14 | 5 [0–18] | 4 [0–18] |

SinaiU-OMP does not name patients, so each image counts as a case there.

![](figures/fig_benign.png)

**Figure S3.** Gdańsk catalog, by type of non-malignant slide, each against the 151 carcinoma slides: AUROC of the pre-specified method and of the method with the benign-aware auxiliary classifier (recipe fixed beforehand, tested once; S1.6). Moved from the main text. Both were run on all slides together, so values differ slightly from those of the separate questions.

**Estimators against the full method (A28).** Section S2.17 holds the statistics against the AUROC of the ensemble before self-training, as in the original analysis. Here they are held against the AUROC of the full method.

**Table S52. Rank correlation with the AUROC of the full method [interval from resampled laboratories].**

| Statistic | Own prevalence (17 settings) | Carcinoma at 10% (14 settings) |
|---|---|---|
| Average confidence | 0.25 [−0.37 to 0.76] | 0.15 [−0.32 to 0.90] |
| Difference of confidences | 0.23 [−0.37 to 0.69] | 0.14 [−0.30 to 0.92] |
| Average thresholded confidence | 0.20 [−0.39 to 0.85] | 0.22 [−0.53 to 0.91] |
| Confidence-based AUROC | 0.39 [−0.11 to 0.85] | 0.59 [0.40 to 0.87] |
| Agreement of the two encoders | −0.02 [−0.72 to 0.71] | 0.11 [−0.63 to 0.75] |
| MaNo | 0.24 [−0.36 to 0.73] | 0.24 [−0.25 to 0.94] |
| AUROC from the covariance of ranks | 0.39 [−0.31 to 0.81] | 0.59 [−0.39 to 0.94] |
| Mean pairwise correlation | 0.30 [−0.33 to 0.71] | not computed |
| Leading component | 0.17 [−0.36 to 0.57] | not computed |
| Mixture separation | 0.47 [−0.27 to 0.82] | not computed |

None met the criterion of S2.7. At 10% prevalence self-training itself lowers the AUROC, and no statistic flagged this: the full method fell to 0.384 on Gdańsk's non-neoplastic slides in the sample drawn here.

**The five pre-specified settings with SinaiU-OMP as first tested (A29).** In the comparison of methods (S2.30) SinaiU-OMP entered with resolution estimated per image, which was done after its test. Table S53 repeats the comparison on the pre-specified tests with the version that was tested first; the main text quotes these figures and not the pre-specified columns of Table S42.

**Table S53. Mean AUROC over the five settings, and mean difference [interval from resampled laboratories; settings in which it is positive].**

| | Own prevalence | Carcinoma at 10% |
|---|---|---|
| Pooled classifier | 0.937 | 0.933 |
| Pooled classifier with self-training | 0.967 | 0.861 |
| Unweighted average | 0.935 | 0.935 |
| Ensemble | 0.944 | 0.932 |
| Full method | 0.968 | 0.844 |
| Ensemble − pooled | 0.006 [−0.010 to 0.034; 3 of 5] | −0.001 [−0.025 to 0.026; 2 of 5] |
| Full method − pooled | 0.031 [0.004 to 0.077; 5 of 5] | −0.089 [−0.220 to −0.002; 2 of 5] |
| Full method − pooled with self-training | 0.001 [−0.010 to 0.018; 1 of 5] | −0.017 [−0.057 to 0.011; 2 of 5] |
| Full method − ensemble | 0.025 [0.005 to 0.054; 5 of 5] | −0.088 [−0.196 to −0.016; 0 of 5] |
| Weighted − unweighted | 0.009 [0.003 to 0.018; 4 of 5] | −0.003 [−0.010 to 0.001; 1 of 5] |

Thinned to 10% carcinoma, SinaiU-OMP as first tested fell from 0.970 to 0.873 with self-training; the ensemble stayed at 0.912.

**Images read at the wrong resolution (A33).** Prompted by Figure 3, panel F, in which the nuclei are too small for the resolution assumed. In the test SinaiU-OMP had one resolution per image size (0.275 µm per pixel for this image); the estimate made later image by image is 1.258. Of the 96 carcinomas, 29 had a later estimate more than 1.5 times coarser. They were called carcinoma in 87%, against 95% of 60 for which the two estimates agreed within a factor of 1.5 (the remaining 7 were finer), and the coarser the later estimate, the lower the score (rank correlation −0.49). This agrees with the higher AUROC against normal tissue once resolution was estimated per image (0.989 instead of 0.971). It does not account for the false alarms: where the estimates agreed, 73% of 32 pleomorphic adenomas and 57% of 48 keratocysts were called carcinoma. For ameloblastoma nothing can be said, because the estimates agreed for only 2 of 22 images; 70% of 17 with a coarser later estimate were called. The image-by-image estimate can itself be wrong: for the normal image of Figure 3 it is 3.9 times finer.

## S2.37 The two repairs for benign tumors together, and case numbers for a confirmation (analyses A30, A31)

Planned in the repository on December 23, 2026, before any of these figures was computed. The two changes that had raised the AUROC on benign tumors, the revised benign-aware classifier (S1.6) and 64 tiles with their maximum, had been tested only one at a time and mostly by AUROC. Both datasets had been used to develop them, so **these are development results**. For each test dataset the classifier was taught on the benign lesions of the other one.

A: label-free method of the main text. B: A with the benign-aware classifier. C: 64 tiles and their maximum, then self-training. D: C with the benign-aware classifier, itself reading 64 tiles and their maximum. Photomicrographs hold too few tiles for C and D, so the combination under test was D in Gdańsk and B in SinaiU-OMP. Threshold: ten normal or non-neoplastic reference images, 1,000 draws. In-domain model on the same tiles. Column A was computed anew with other draws; it differs from Tables S43 and S50 by up to two points.

**Table S54. Share called carcinoma: mean [5th to 95th percentile over draws], in percent; last column: difference from A in percentage points [95% interval, cases and reference images resampled].**

| Diagnosis | A | B | C | D | In-domain | Combination minus A |
|---|---|---|---|---|---|---|
| SinaiU-OMP: Carcinoma (sensitivity) | 93 [86–98] | 96 [92–100] | – | – | 100 [99–100] | 3 [0 to 10] |
| SinaiU-OMP: Normal tissue | 14 [3–33] | 15 [0–34] | – | – | 12 [2–30] | 1 [−12 to 15] |
| SinaiU-OMP: All benign lesions | 66 [49–81] | 41 [29–57] | – | – | 6 [4–7] | −25 [−39 to −11] |
| SinaiU-OMP: Ameloblastoma | 73 [68–82] | 71 [59–86] | – | – | 1 [0–5] | 0 [−20 to 17] |
| SinaiU-OMP: Pleomorphic adenoma | 72 [48–90] | 52 [44–62] | – | – | 11 [10–12] | −20 [−40 to 0] |
| SinaiU-OMP: Odontogenic keratocyst | 58 [42–73] | 17 [2–40] | – | – | 2 [0–4] | −41 [−60 to −21] |
| SinaiU-OMP: AUROC, benign against carcinoma | 0.805 | 0.918 | – | – | 0.998 | 0.113 |
| SinaiU-OMP: AUROC, normal or non-neoplastic against carcinoma | 0.974 | 0.991 | – | – | 0.999 | 0.016 |
| Gdańsk: Carcinoma (sensitivity) | 74 [54–86] | 66 [40–83] | 80 [65–91] | 70 [48–89] | 94 [88–99] | −5 [−29 to 17] |
| Gdańsk: Non-neoplastic tissue | 12 [3–29] | 13 [3–34] | 11 [2–27] | 12 [0–29] | 12 [3–28] | 0 [−20 to 19] |
| Gdańsk: All benign tumors | 26 [15–36] | 9 [1–18] | 19 [11–27] | 2 [0–7] | 3 [1–10] | −24 [−38 to −10] |
| Gdańsk: Benign odontogenic or jaw tumor | 53 [33–64] | 21 [3–39] | 42 [31–56] | 8 [0–22] | 13 [3–31] | −46 [−82 to −13] |
| Gdańsk: Benign salivary gland tumor | 25 [14–37] | 8 [1–18] | 17 [8–25] | 1 [0–4] | 1 [0–4] | −24 [−43 to −7] |
| Gdańsk: Papilloma | 1 [0–6] | 0 [0–0] | 0 [0–0] | 0 [0–0] | 0 [0–0] | −1 [−13 to 0] |
| Gdańsk: Other benign tumor | 5 [5–5] | 0 [0–0] | 2 [0–5] | 0 [0–0] | 1 [0–5] | −5 [−19 to 0] |
| Gdańsk: AUROC, benign against carcinoma | 0.826 | 0.913 | 0.891 | 0.968 | 0.996 | 0.142 |
| Gdańsk: AUROC, normal or non-neoplastic against carcinoma | 0.891 | 0.871 | 0.924 | 0.893 | 0.986 | 0.002 |

The plan called the combination a repair only if, in both datasets, the share of benign tumors called carcinoma fell with an interval excluding zero, sensitivity fell by no more than 5 points and the share of normal or non-neoplastic images called rose by no more than 5 points. All three held. Limits remain. Ameloblastomas in SinaiU-OMP were called as often as before (73% and 71%). In Gdańsk sensitivity fell by 4.2 points, close to the limit, and the interval allows a fall of 29. The fall is not stable: when the code of the next test was rehearsed on eight ninths of the same slides, sensitivity fell from 73% to 63%. And the classifier takes back some of what more tiles gain on non-neoplastic tissue in Gdańsk, where the AUROC was 0.924 without it (C) and 0.893 with it (D).

The gain is more than a shift of the threshold. At the threshold that calls 90% of carcinomas, which needs labels, the share of benign tumors called fell from 38% to 11% in Gdańsk and from 52% to 27% in SinaiU-OMP. Anchored on the ten reference images, the combination called 5% of benign tumors in Gdańsk at a sensitivity of 79% (without the classifier 14% at 86%), and 53% in SinaiU-OMP at 91%. Averaged with a model trained on ten labeled images, it called 3% at a sensitivity of 63% in Gdańsk and 16% at 96% in SinaiU-OMP.

**Case numbers for a confirmation (A31).** Table S55 gives the cases of one benign diagnosis needed to show a lower share of false alarms after the repair, one slide a case, at the rates of discordant calls found in Table S54 (exact McNemar test, two-sided 5%).

**Table S55. Cases needed of each benign diagnosis.**

| Diagnosis, rates from | Called only before | Called only after | Cases for power 0.8 / 0.9 |
|---|---|---|---|
| Benign jaw tumor, Gdańsk | 45% | 0% | 18 / 20 |
| Benign salivary gland tumor, Gdańsk | 24% | 0% | 32 / 38 |
| Ameloblastoma, SinaiU-OMP | 4% | 3% | more than 600 |
| Odontogenic keratocyst, SinaiU-OMP | 42% | 0% | 18 / 22 |
| Pleomorphic adenoma, SinaiU-OMP | 21% | 1% | 48 / 56 |

A paired fall needs few cases. A useful rate needs more: to show that fewer than 20% of a benign diagnosis are called carcinoma takes 48 cases if the true share is 5% and 75 if it is 8% (exact 95% interval, power 0.8). For sensitivity, 48 carcinomas suffice to show more than 60% if the true value is 80%, and 113 to show more than 80% if it is 90%. A sound confirmation would therefore take, from one department and one scanner, about 50 to 75 cases each of ameloblastoma, pleomorphic adenoma and odontogenic keratocyst, at least 50 and better 110 squamous cell carcinomas of the mouth, and 60 non-neoplastic cases, ten of them as references. Such a set was not openly available.

## S2.38 A planned test of the two repairs together on human skin (COBRA) (analysis A32)

**Why this collection.** COBRA (Radboud University Medical Center, Nijmegen) holds whole slides of human skin from one laboratory, all scanned on one model of scanner at 0.485 µm per pixel, open without a request under CC BY-NC-SA 4.0. Its public description names cancers only; the benign tumors appear only in its label tables and report conclusions, which is why the search of December 22 missed it. It had no part in the development of any component. It can show whether the repairs, taught on jaw and salivary tumors of two laboratories, lower false alarms on benign epithelial tumors of human tissue in a third. It can't show this for ameloblastoma or pleomorphic adenoma.

**Record.** Plan, slide list, reader, scoring code and criterion were committed on December 23, 2026 at 09:42 Indian Standard Time (`da4144f`; on the machine that read the slides `def0a61`), before any image was opened; the commits were not public at the time. One scoring run, the same evening at about 21:05. The recorded expectation was that false alarms would fall, mostly through the adnexal tumors, and that the condition on sensitivity was close to even.

**Slides.** One slide a patient, 281 entries in all, chosen from the tables and the Dutch report conclusions alone, in the order of a hash of the file name: 80 biopsies of squamous cell carcinoma; 81 benign epithelial tumors, of which 41 adnexal (22 sebaceous adenomas, 8 cylindromas, 6 syringomas, 4 trichilemmomas, 1 trichoepithelioma) and 40 epidermal (28 seborrheic keratoses, 6 inverted follicular keratoses, 6 clear cell acanthomas); 80 biopsies of inflammation, ulcer, scar or eczema whose report excludes malignancy; and 40 basal cell carcinomas as a control. Reports with doubt, a second diagnosis, dysplasia or a nevus were left out. The reports were read by software and not by a pathologist. Not read: 1, a control file that holds an empty image. **An error in the list:** one sebaceous adenoma was entered twice, because its file name stands in the image tables of both packages. It was read once and counted twice, so 80 benign tumors were distinct. The run was not repeated. If that slide were always or never called carcinoma, the shares without the duplicate would lie between 21.8% and 23.1% for A and between 10.9% and 12.1% for D, against 22.8% and 12.0% as scored; the interval was not recomputed.

**Criterion.** Combination (D) against the label-free method (A), as defined in S2.37, both benign teachers used. Met if the share of benign tumors called carcinoma falls with an interval excluding zero, sensitivity falls by no more than 5 points and the share of non-neoplastic slides called rises by no more than 5 points. Not informative if A calls fewer than 15% of the benign tumors, if its AUROC against non-neoplastic skin is below 0.80, or if the in-domain model's AUROC against benign tumors is below 0.90. **Result: not met.**

**Table S56. Share called carcinoma at the threshold set by ten non-neoplastic slides: mean [5th to 95th percentile over 1,000 draws], in percent; last column: D minus A in percentage points [95% interval, patients and reference slides resampled].**

| Slides (number) | A | B | C | D | In-domain | D minus A |
|---|---|---|---|---|---|---|
| Squamous cell carcinoma (sensitivity) (80) | 89 [69–99] | 87 [68–99] | 95 [81–100] | 94 [79–100] | 99 [96–100] | 5 [−7 to 20] |
| Non-neoplastic skin (80) | 15 [3–34] | 15 [1–36] | 15 [1–36] | 15 [3–34] | 15 [1–34] | −1 [−15 to 14] |
| All benign epithelial tumors (criterion) (81) | 23 [11–44] | 9 [0–26] | 23 [11–43] | 12 [2–28] | 11 [2–27] | −11 [−29 to 2] |
| Benign adnexal tumors (41) | 31 [15–59] | 6 [0–22] | 26 [10–46] | 8 [0–24] | 12 [5–24] | −22 [−46 to −3] |
| Those of the same package as the carcinomas (29) | 39 [21–66] | 6 [0–21] | 29 [14–48] | 6 [0–21] | 5 [0–14] | −33 [−59 to −9] |
| Benign epidermal tumors (40) | 15 [8–30] | 12 [0–30] | 20 [13–40] | 16 [5–33] | 11 [0–30] | 1 [−14 to 14] |
| Clear cell acanthoma (6) | 16 [0–33] | 9 [0–33] | 14 [0–33] | 8 [0–17] | 13 [0–33] | −8 [−50 to 0] |
| Cylindroma (8) | 39 [13–88] | 0 [0–0] | 6 [0–25] | 0 [0–0] | 5 [0–13] | −38 [−100 to 0] |
| Inverted follicular keratosis (6) | 53 [33–83] | 41 [0–67] | 56 [50–83] | 47 [17–67] | 29 [0–50] | −7 [−60 to 36] |
| Sebaceous adenoma (22) | 39 [23–59] | 9 [0–32] | 37 [18–59] | 9 [0–27] | 9 [0–18] | −30 [−57 to −4] |
| Seborrheic keratosis (28) | 6 [4–18] | 7 [0–21] | 13 [7–32] | 11 [4–29] | 6 [0–25] | 4 [−10 to 21] |
| Syringoma (6) | 1 [0–0] | 0 [0–0] | 0 [0–0] | 0 [0–0] | 1 [0–17] | 0 [0 to 0] |

**Table S57. AUROC [95% interval] against squamous cell carcinoma.**

| Method | All benign tumors | Benign adnexal tumors | Non-neoplastic skin |
|---|---|---|---|
| Ensemble | 0.875 [0.821–0.925] | 0.827 [0.750–0.897] | 0.943 [0.909–0.973] |
| A: label-free method | 0.924 [0.880–0.960] | 0.904 [0.843–0.953] | 0.958 [0.927–0.982] |
| B: A with the benign-aware classifier | 0.977 [0.956–0.993] | 0.987 [0.968–0.998] | 0.959 [0.931–0.982] |
| Ensemble, 64 tiles and maximum | 0.933 [0.895–0.965] | 0.914 [0.861–0.957] | 0.982 [0.966–0.994] |
| C: the same, then self-training | 0.962 [0.935–0.983] | 0.964 [0.933–0.988] | 0.982 [0.964–0.995] |
| D: C with the benign-aware classifier | 0.984 [0.969–0.996] | 0.995 [0.986–1.000] | 0.982 [0.966–0.995] |
| In-domain model | 0.993 [0.979–1.000] | 0.987 [0.959–1.000] | 0.996 [0.991–1.000] |

At the threshold that calls 90% of the carcinomas the share of benign tumors called was 17% (A), 14% (C) and 6% (D). Anchored on the ten reference slides, D called 19% of the benign tumors at a sensitivity of 98%, C 32% at 99%.

**Reading.** The first condition failed: −11 [−29 to 2] points. The other two held (sensitivity 89% to 94%, non-neoplastic 15% and 15%). The gain lay in the adnexal tumors (−22 [−46 to −3]); epidermal tumors did not gain (1 [−14 to 14]). It came from the classifier (D minus C: −11 [−23 to −1]) and not from the additional tiles (C minus A: 0 [−11 to 11]), although both raised the AUROC. The classifier alone on 16 tiles (B minus A: −14 [−29 to −3], sensitivity −1 [−14 to 9]) would have met the three conditions; it was not the arm under test and can't take its place afterwards. Between draws of ten references the share of benign tumors called by A ranged from 11% to 44%, which is why a halving of false alarms could not be shown with confidence.

**Do the two packages differ?** The carcinomas come from one package of the collection, the epidermal tumors and the non-neoplastic slides from the other. Basal cell carcinomas of the two packages (19 and 20 slides), scored by the parts that do not adapt to the collection, were compared: an AUROC of 0.5 means no difference, and beyond 0.35 to 0.65 the plan speaks of a package effect. The ensemble gave 0.566 with 16 tiles and 0.505 with 64, the benign-aware classifier 0.303 and 0.375. File data alone (width, height and size of the file, which grow with the amount of tissue on the slide) separated benign tumors against carcinoma with 0.683 [0.594–0.769]; adnexal tumors against carcinoma with 0.645 [0.521–0.754]; epidermal tumors against carcinoma with 0.742 [0.638–0.834]; adnexal tumors of the same package against carcinoma with 0.575 [0.440–0.700]; non-neoplastic against carcinoma with 0.850 [0.784–0.911]; control: basal cell carcinoma, package bcc against package ood with 0.525 [0.336–0.724]. By the plan's limits the ensemble and the 64-tile classifier show no package effect and the 16-tile classifier does: it scored basal cell carcinomas of the carcinomas' package lower. That works against sensitivity, but it could favor the 29 adnexal tumors that come from the same package. Compared with the carcinomas of that package alone they were called in 39% before and 6% after (−33 [−59 to −9] points).

## S2.39 A steadier form of the two repairs, tested on further COBRA patients (analysis A34)

**Why it was made.** After the test of S2.38 had missed its criterion, its slides were used to find out why, together with those of Gdańsk and SinaiU-OMP. Most of the uncertainty came from the threshold, which rests on ten reference slides. A second weakness was found on the way: where carcinoma is rare, both the label-free method (A) and the first form of the repairs (D) lose much of their sensitivity, because self-training then teaches from false positives.

**The steadier form (N).** It keeps 64 tiles with their maximum and the benign-aware classifier of S2.37, and changes three things. The self-training is anchored on the ten reference slides, and the target-specific classifier's weight shrinks when few slides are confidently positive. The scores of successive steps are averaged after standardization, not as ranks, which preserves the gap between the groups. The threshold is that of the reference slides or, where the point at which a two-component mixture is even lies higher, halfway between the two. It was chosen on slides already scored and is therefore a product of development.

**Record.** The plan, the list of slides, the criteria and the scoring code were committed on December 24, 2026 before any of these slides was opened (`da253f9`; on the machine that read them `42b4699`), again in commits that were not public. The plan recorded the expectation that false alarms on epidermal growths would not fall. There was one scoring run.

**Slides.** 265 slides of 265 patients, none of them in the first list, chosen from the tables and report conclusions alone: 80 squamous cell carcinomas, 105 benign growths (89 seborrheic keratoses, 16 viral warts) and 80 non-neoplastic biopsies. All 265 were read. The laboratory is the one whose other slides had helped to choose the steadier form, so the test speaks for new patients, not for a new laboratory.

**Criterion R.** At 10% and at 5% carcinoma the sensitivity of N exceeds that of A, with intervals above zero; at none of three mixes (as collected, 10%, 5%) does N call more than 25% of benign growths or 20% of non-neoplastic slides. **Result: met.** A second criterion, fewer false alarms than A on benign tumors, was planned for another collection and only computed here. It is not informative, because A calls 5% of these growths, below the 15% that the plan required.

**The intervals differ from those of S2.38.** There, patients and one draw of the reference slides were resampled together. Here, the criterion uses patients alone, each slide standing for the share of 400 draws in which it was called, so the interval speaks of the average over draws. The plan said so beforehand. The stricter interval is given beside it. By that one the gain in sensitivity is not shown at any mix.

**Table S58. Share called carcinoma, in percent, mean over 400 draws of ten reference slides and, in the rarer mixes, of the carcinomas.** The two ensembles use the threshold rule of A. They were not part of the plan's comparison (post hoc).

| Slides | A: label-free method | D: first form | N: steadier form | Ensemble, 16 tiles | Ensemble, 64 tiles and maximum |
|---|---|---|---|---|---|
| **As collected** | | | | | |
| Squamous cell carcinoma (sensitivity) | 81 | 85 | 95 | 84 | 94 |
| Benign growths | 5 | 8 | 13 | 10 | 15 |
| Non-neoplastic skin | 13 | 15 | 13 | 13 | 15 |
| **10% carcinoma** | | | | | |
| Squamous cell carcinoma (sensitivity) | 53 | 78 | 94 | 75 | 92 |
| Benign growths | 3 | 12 | 18 | 8 | 15 |
| Non-neoplastic skin | 11 | 15 | 15 | 13 | 15 |
| **5% carcinoma** | | | | | |
| Squamous cell carcinoma (sensitivity) | 21 | 74 | 91 | 62 | 89 |
| Benign growths | 2 | 12 | 17 | 6 | 14 |
| Non-neoplastic skin | 10 | 14 | 15 | 12 | 15 |

**Table S59. Differences in percentage points [95% interval].**

| Slides | N − A, patients resampled (**criterion**) | N − A, patients and one draw resampled | N − D, patients resampled | N − ensemble of 64 tiles, patients resampled (post hoc) |
|---|---|---|---|---|
| **As collected** | | | | |
| Squamous cell carcinoma (sensitivity) | 14 [9 to 20] | 14 [−1 to 35] | 10 [6 to 14] | 1 [−1 to 3] |
| Benign growths | 8 [4 to 12] | 8 [−2 to 24] | 5 [3 to 8] | −2 [−4 to 1] |
| Non-neoplastic skin | 0 [−3 to 3] | 0 [−13 to 14] | −2 [−5 to 2] | −1 [−5 to 2] |
| **10% carcinoma** | | | | |
| Squamous cell carcinoma (sensitivity) | 40 [34 to 47] | 40 [0 to 92] | 16 [11 to 21] | 2 [0 to 4] |
| Benign growths | 15 [10 to 20] | 15 [0 to 38] | 6 [3 to 9] | 3 [0 to 6] |
| Non-neoplastic skin | 4 [0 to 8] | 4 [−13 to 22] | 0 [−4 to 4] | 0 [−3 to 3] |
| **5% carcinoma** | | | | |
| Squamous cell carcinoma (sensitivity) | 69 [65 to 75] | 69 [0 to 100] | 17 [13 to 22] | 2 [0 to 4] |
| Benign growths | 15 [10 to 21] | 15 [0 to 39] | 5 [2 to 9] | 3 [0 to 6] |
| Non-neoplastic skin | 5 [0 to 10] | 5 [−20 to 26] | 0 [−4 to 4] | 0 [−3 to 3] |

Between the tenth and the ninetieth percentile of draws, sensitivity ranged as follows. As collected: A 66% to 98%, D 68% to 99%, N 90% to 99%; 10% carcinoma: A 14% to 86%, D 48% to 100%, N 86% to 100%; 5% carcinoma: A 0% to 50%, D 30% to 100%, N 80% to 100%. The AUROC of N against benign growths was 0.983, 0.980 and 0.979 at the three mixes, that of A 0.978, 0.960 and 0.882. A model trained inside the collection reached 0.999. The whole run was repeated on a second computer and gave the same shares.

**What the repairs contributed.** Criterion R compared N with A, which was already known to fail when carcinoma is rare. The ensemble on 64 tiles, without any self-training and without the benign-aware classifier, is the harder comparison, and it did as well: N differed from it by 1 to 2 points in sensitivity and by −2 to 3 points on benign growths. On these slides, the gain over A thus came from reading more tiles and from not letting the method teach itself. Table S60 shows where the benign-aware classifier does add something: on the slides of development, which include adnexal, salivary and jaw tumors, it lowered the share of benign tumors called, at a cost in sensitivity in Gdańsk.

**Table S60. Development only: squamous cell carcinoma / benign tumors / non-neoplastic slides called carcinoma, in percent, mean over 60 draws.**

| Slides already scored; share of carcinoma | Ensemble, 16 tiles | A: label-free method | Ensemble, 64 tiles | 64 tiles, anchored, no classifier for benign tumors | D: first form | N: steadier form |
|---|---|---|---|---|---|---|
| COBRA, first list, as collected | 84 / 29 / 15 | 87 / 22 / 15 | 94 / 34 / 14 | 97 / 27 / 13 | 93 / 12 / 13 | 96 / 13 / 11 |
| the same, 10% | 83 / 31 / 16 | 78 / 27 / 17 | 96 / 38 / 17 | 96 / 36 / 16 | 86 / 15 / 17 | 96 / 26 / 15 |
| the same, 5% | 84 / 30 / 15 | 71 / 26 / 16 | 95 / 38 / 15 | 95 / 37 / 15 | 82 / 14 / 16 | 96 / 27 / 15 |
| Gdańsk, as collected | 70 / 19 / 11 | 75 / 26 / 12 | 85 / 16 / 13 | 86 / 13 / 8 | 69 / 2 / 12 | 77 / 4 / 9 |
| the same, 10% | 63 / 16 / 8 | 44 / 19 / 9 | 80 / 15 / 11 | 80 / 15 / 10 | 21 / 1 / 9 | 64 / 3 / 10 |
| the same, 5% | 63 / 19 / 12 | 31 / 18 / 12 | 78 / 15 / 12 | 78 / 15 / 12 | 8 / 1 / 8 | 56 / 4 / 11 |

**Reading.** For a laboratory in which carcinoma is rare, the safest reading of these figures is to take the ensemble on many tiles and to leave out self-training. The benign-aware classifier is worth its cost only where gland, hair-follicle or jaw tumors are expected, and this has been shown in development alone and, for one tumor type, in dogs (S2.35).

## S2.40 The benign-aware classifier on published figures: not informative (analysis A35)

**Question and collection.** The ensemble that knows no benign tumor and the benign-aware classifier had been compared on gland and hair-follicle tumors only in development and on dogs. DermpathNet (Zenodo record 17650963) holds 7,772 pictures cut from open-access articles, with labels of 152 diagnoses, so that its cases come from many laboratories. It has no set of non-neoplastic slides from one laboratory. It can therefore test ranking alone, not the threshold or self-training, and it contains no benign tumor of the jaws.

**Plan.** The plan, the criterion and the code were committed on December 28, 2026 and were public in the project's repository before any picture was downloaded (`docs/portability/PLAN_DERMPATH.md`). Two scores were compared: the ensemble (P), and the lower of the ensemble and the benign-aware classifier taught by SinaiU-OMP and Gdańsk (Q), the first step of both forms of the repair. Criterion S required, for squamous cell carcinoma against benign adnexal tumors, that the AUROC of Q exceed that of P with a 95% interval above zero, and by at least 0.03. Two further conditions, on cysts and on carcinomas of the skin alone, applied only with at least 40 and 30 articles. The test was to be read as not informative with fewer than 80 articles with carcinoma or 60 with benign tumors, or if a model trained within the collection stayed below 0.80. On development slides cut down to 2 to 8 tiles, 80 carcinomas and 60 benign tumors would have shown the gain in 99% to 100% of draws on COBRA's adnexal tumors and in 53% to 90% on Gdańsk's benign tumors.

**Selection, and its correction.** Articles were chosen by software from the collection's labels, captions and titles: the caption had to name hematoxylin and eosin and no other method, and carcinomas had to be of the mouth, throat or skin or of no named site. The rules were changed once, after a first list had been made and 24 captions of each group had been read, and before any picture was downloaded. A picture filed under two labels of the same group was now counted once instead of being dropped; carcinomas without a named site were kept; captions describing full-thickness change were left out. The least number of articles with carcinoma was lowered from 100 to 80 at the same time. The first list held 131 articles with carcinoma, 166 with benign tumors and 74 with cysts, the final one 177, 175 and 74.

**Table S61. From the list to the articles scored.**

| Step | Number |
|---|---|
| Pictures listed | 578 |
| Pictures without a panel of at least 224 pixels | 41 |
| Panels left out as not stained with hematoxylin and eosin, by color | 109 |
| Panels kept | 561 |
| Panels without an estimable resolution | 18 |
| Panels outside 0.1 to 1.1 µm per pixel | 468 |
| Panels scored | 75 |
| Articles with carcinoma (mouth or throat 16, skin 3, both 1, no site named 5) | 25 |
| Articles with benign adnexal tumors | 18 |
| Articles with cysts | 6 |

**Result.** The test is not informative: 25 and 18 articles could be used, where the plan asked for 80 and 60. Of the panels, 83% lay outside the range of resolution in which the method had been developed. The range was part of the plan and was not widened afterwards.

**Table S62. AUROC [95% interval, articles resampled]. Not informative by the plan.**

| Carcinoma against benign adnexal tumors | Articles | Ensemble (P) | With the benign-aware classifier (Q) | Q − P | Benign-aware classifier alone | A: label-free method |
|---|---|---|---|---|---|---|
| All carcinomas | 25 / 18 | 0.778 [0.627 to 0.907] | 0.813 [0.671 to 0.933] | 0.036 [−0.040 to 0.122] | 0.771 [0.620 to 0.898] | 0.807 [0.664 to 0.927] |
| Carcinomas of the mouth or throat | 16 / 18 | 0.806 [0.625 to 0.948] | 0.813 [0.639 to 0.951] | 0.007 [−0.083 to 0.104] | 0.753 [0.573 to 0.903] | 0.799 [0.618 to 0.941] |

A model trained within the collection reached 0.884. Carcinoma against cysts, carcinomas of the skin alone and single diagnoses were not scored, because each held fewer than ten articles on one side.

**Reading.** The point estimate has the direction seen in development and is somewhat smaller (0.05 to 0.11 there), but the interval includes both no gain and a gain three times as large. The result neither supports nor contradicts the classifier. It does show that most published figures are too far from the resolution of diagnostic images to serve as test material for this method.

**Deviations and limits.** The lookup of files was changed in the code after the pictures were downloaded, because the archive names its files differently from its tables; no rule or setting was touched. The resolution of panels under 448 pixels was estimated from six tiles at full size, a shortcut that had not been validated. An article stands for a patient, labels come from the articles, and published pictures are chosen to look typical. No picture of the collection is reproduced here or stored in the repository.

## S3. TRIPOD+AI checklist, revised (replaces S3)

Items follow the TRIPOD+AI checklist (version of January 11, 2024). Section names are those of the revised manuscript; page numbers are to be added on the journal's form.

| Item | Topic | Where reported |
|---|---|---|
| 1 | Title | Title; the study design is stated in the abstract |
| 2 | Abstract | Abstract (unstructured, as the journal requires) |
| 3a | Background: context and rationale | Introduction, paragraphs 1 to 3 |
| 3b | Target population, intended purpose and users | Introduction, paragraph 1 (triage or second reading of slides); Discussion, Implications |
| 3c | Health inequalities | Partly: age and sex are published for three datasets only and were analyzed descriptively (S2.11); no other sociodemographic data (Limitations) |
| 4 | Objectives | Introduction, last paragraph |
| 5a | Data sources, rationale, representativeness | Methods, Datasets and reference standard; Table 1; Discussion, Public data as test data |
| 5b | Dates of data collection | Not reported by most dataset providers; see the dataset references |
| 6a | Setting and centers | Table 1; Methods, Datasets (anatomic sites) |
| 6b | Eligibility | Methods, Datasets (eligibility and exclusions) |
| 6c | Treatments | Not applicable (diagnostic study) |
| 7 | Data pre-processing and quality checks | Methods, Datasets and Image preparation; S1.5; Results, Artifacts in public benchmarks and How far each result can be trusted; S2.27 |
| 8a | Outcome | Methods, Datasets (reference standard); no time horizon |
| 8b | Outcome assessors | The dataset providers' pathologists; qualifications not reported. Independent review: [to be completed when the reading is in] |
| 8c | Blinding of outcome assessment | The reference standard was set by the providers independently of this study |
| 9a | Choice of predictors | Methods, Image preparation and features: two frozen encoders; no pre-selection |
| 9b | Definition of predictors | Methods, Image preparation and features; S1.1 |
| 9c | Predictor assessors | Not applicable (automated) |
| 10 | Sample size | Methods, Study design: fixed by the available datasets; small sets named in the Limitations |
| 11 | Missing data | Methods, Datasets: images without an estimable resolution or enough tissue were left out; Figure S1 |
| 12a | Use and partitioning of data | Methods, Model and Evaluation; Table 1 (role) |
| 12b | Handling of predictors | Methods, Model; S1.1 to S1.3 |
| 12c | Model type, building steps, tuning, internal validation | Methods, Model; S1.1 to S1.7; settings chosen on the development datasets (Pre-specification) |
| 12d | Heterogeneity across clusters | Table 2 and Figure 2; Results by site and lesion type; S2.11, S2.23 and S2.29; resampling by case and by laboratory |
| 12e | Performance measures | Methods, Metrics; calibration in S2.19; decision curves in S2.19 |
| 12f | Model updating | Methods, Self-training and Anchored self-training |
| 12g | How predictions were calculated | S1; code repository |
| 13 | Class imbalance | Methods, Model (balanced class weights) and Prevalence |
| 14 | Fairness | Performance by sex and age group in three datasets (S2.11); not otherwise addressed |
| 15 | Model output and threshold | Methods, Decision threshold; S2.20 |
| 16 | Differences between development and evaluation data | Table 1; Methods, Datasets; S2.23 |
| 17 | Ethical approval | Ethics statement [to be completed by the authors] |
| 18a | Funding | Funding [to be completed] |
| 18b | Conflicts of interest | Declarations of interest [to be completed] |
| 18c | Protocol | Methods, Pre-specification; protocol in the repository; S1.8; S2.26; S2.35; S2.38 to S2.40 |
| 18d | Registration | Methods, Pre-specification: not registered; the plans of S2.26, S2.35, S2.38 and S2.39 were in local commits only, that of S2.40 was public before the images were downloaded |
| 18e | Data sharing | Data availability |
| 18f | Code sharing | Code availability |
| 19 | Patient and public involvement | No patients or members of the public were involved |
| 20a | Flow of participants | Figure S1; Table 1 |
| 20b | Characteristics | Table 1; age and sex in Table S12; tumor sites in Methods, Datasets and Table S33 |
| 20c | Comparison of development and evaluation data | Table 1; Table S12 |
| 21 | Participants and events in each analysis | Table 1; Table 2 |
| 22 | Full model specification | Code repository; S1 |
| 23a | Performance with confidence intervals, subgroups | Table 2 and Figure 2; Tables S3, S13, S21, S33, S40 and S46 |
| 23b | Heterogeneity in performance | Table 2; Table S1; Tables S21, S23 and S42 |
| 24 | Results of model updating | Results, Components and When carcinoma is rare; Tables S1 and S2 |
| 25 | Interpretation | Discussion, Principal findings and Relation to previous work |
| 26 | Limitations | Discussion, Limitations |
| 27a | Poor quality or unavailable input data | S1.5; the tool leaves out and reports images without an estimable resolution |
| 27b | User interaction and expertise | Methods, Decision threshold: the user supplies ten images known to be non-malignant, which requires a pathologist |
| 27c | Next steps | Discussion, Limitations and Conclusion |
