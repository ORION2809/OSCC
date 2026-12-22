*Second version.* In a parallel analysis of 19 December the prevalence was estimated from the ten reference images as (f − 0.1)/0.9, f being the share of the other images above the reference threshold. The reference images and the lowest-scored half of the estimated negatives served as negatives, the highest-scored half of the estimated positives as positives, and self-training was skipped when the estimate lay below 10% or above 90%. This recipe was chosen among five on the nine development settings alone and then run once on the pre-specified test sets, which had been scored before with the original method. Two marks were set beforehand: no more than 0.03 below the original result at every prevalence from 5% to 95% on at least four of five test sets (**not met, three of five**), and no more than 0.01 lost at the own prevalence on any (met). The mean of the worst AUROC over prevalences rose from 0.824 to 0.920. The figures were reproduced on 22 December from the recovered scripts.

**Table S30. The second version on the pre-specified test sets.** Means of ten draws; AUROC on images other than the ten reference images.

| Test set | Self-training, own prevalence | Self-training, worst from 5% to 95% | Second version, own prevalence | Second version, worst | Ensemble alone, worst |
|---|---|---|---|---|---|
| CPTAC, normal | 0.995 | 0.856 | 0.986 | 0.972 | 0.983 |
| Alexandria 100× | 0.975 | 0.910 | 0.977 | 0.948 | 0.952 |
| Alexandria 400×, further carcinomas | 1.000 | 0.986 | 1.000 | 0.998 | 1.000 |
| SinaiU-OMP, normal | 0.972 | 0.758 | 0.970 | 0.899 | 0.862 |
| Gdańsk, non-neoplastic | 0.900 | 0.611 | 0.891 | 0.783 | 0.787 |
| Gdańsk, benign tumours (descriptive) | 0.843 | 0.734 | 0.898 | 0.776 | 0.794 |
| SinaiU-OMP, normal and benign (descriptive) | 0.868 | 0.697 | 0.917 | 0.772 | 0.788 |
