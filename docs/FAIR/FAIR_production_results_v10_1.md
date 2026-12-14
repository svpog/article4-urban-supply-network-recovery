# FAIR production results - corrected v10.1 (Patch v4.10.1)

**Series:** FAIR (Centralization/Visibility, preregistered benchmark)  
**Protocol:** v1.2 (commit `ab17afb`, 2026-12-06)  
**Correction:** Patch v4.10.1  
**Primary endpoint та hypothesis set - без змін проти v1.2.** Жодне число у цьому документі не введене вручну - усі числа взяті з агрегованих CSV скриптом `gen_report_v10_1.py`. Попередній звіт v10.0 та Patch v4.10 зберігаються в історії без видалення.

> ⚠️ U1-серія, нове RL-навчання, public release та переписування статті - **заблоковані** до окремого погодження. Raw data не змінена, основну серію не перезапущено.

---

## 0. Changelog виправлень порівняно з v10.0

| # | Проблема у v10.0 | Виправлення у v10.1 |
|---|---|---|
| 1 | **Fig 3** використовувала `rho_T{5,10,20}_med` при підписі "CVaR" | Перебудовано з `rho_T{5,10,20}_cvar010` колонок |
| 2 | Δ₅(T=5) = +0.0085 (= різниця медіан) | Фактична CVaR Δ₅(T=5) hier N=200 = **+0.090097** |
| 3 | Δ₆ описано як "L3 − L1" | Фактично (CSV) **Δ₆ = L3 − C1** |
| 4 | Δ₇ описано як "C3-greedy − L1" | Фактично (CSV) **Δ₇ = L3 − L1** |
| 5 | "54 passed, 16 failed" | Фактично **64/70 passed, 6/70 failed** |
| 6 | Δ₃ hier N=30 вказано як +0.000127, upper +0.00207 | Фактично **Δ_obs = −0.001485, CI [−0.002579, −0.000547]** |
| 7 | "margin 0.003 = 3 pp" | Правильно: **0.3 pp** |
| 8 | Pessimistic fill = 1/T | За Q(0)=1 правильно **1/(T+1)** |
| 9 | Metadata B=10000 | Фактично B=**2000** |
| 10 | Post-disruption Δ_med vs Δ_CVaR одиниці переплутані | Коректне **Δ_post = ((T+1)/T)·Δ_code** |
| 11 | "M1-M5 - Q-learning/SARSA" | M1-M5 досліджували видимість, K, координацію, scaling, PPO |
| 12 | "coordination overhead > information benefit" | Видалено - communication costs не моделювалися |
| 13 | "100 % recovery" без обмеження | Додано уточнення **серед валідних сценаріїв** |
| 14 | Δ_3 fail пояснено як "decision locus + tie-break" | Залишено **композитний** характер |
| 15 | H5 scaling strictly monotonic | Прибрано "строго монотонний" |
| 16 | Figure 2 без мітки CI | Додано "percentile paired-bootstrap B=2000" |
| 17 | Figure 4 для H4 вжито NI margin | Виправлено на TOST ±margin |
| 18 | p_proxy подавалося як точне 0 | У sensitivity таблиці - 1/(B+1) convention |
| 19 | Economic conclusions (price per pp) | Вилучено - не моделюється cost |
| 20 | "Pessimistic гарантує lower bound" | Явно спростовано |

---

## 1. Повна таблиця CVaR_0.10 резилентності (6 arch × 10 cells)

| Topology | N | C1 | L1 | C3-static | G3 | L3 | C3-greedy |
|---|---|---|---|---|---|---|---|
| hierarchical | 30 | 0.9664 | 0.9663 | 0.9845 | 0.9830 | 0.9849 | **0.9851** |
| hierarchical | 50 | 0.9556 | 0.9546 | 0.9813 | 0.9807 | 0.9815 | **0.9819** |
| hierarchical | 80 | 0.9393 | 0.9346 | 0.9759 | 0.9754 | 0.9751 | **0.9765** |
| hierarchical | 120 | 0.9274 | 0.9236 | 0.9726 | 0.9724 | 0.9717 | **0.9730** |
| hierarchical | 160 | 0.9115 | 0.9022 | 0.9673 | 0.9671 | 0.9648 | **0.9677** |
| hierarchical | 200 | 0.8966 | 0.8849 | 0.9626 | 0.9623 | 0.9591 | **0.9628** |
| dense | 30 | 0.9871 | 0.9870 | 0.9926 | 0.9926 | 0.9927 | **0.9934** |
| dense | 50 | 0.9838 | 0.9830 | 0.9921 | 0.9921 | 0.9921 | **0.9928** |
| dense | 80 | 0.9827 | 0.9810 | 0.9926 | 0.9927 | 0.9923 | **0.9928** |
| dense | 120 | 0.9811 | 0.9754 | 0.9921 | 0.9921 | 0.9907 | **0.9925** |

---

## 2. Усі 70 контрастів H1-H7

**Актуальні визначення (з CSV):**

| Контраст | Пара (A - B) | kind | margin |
|---|---|---|---|
| Delta_1 | C3-static - C1 | superiority | - |
| Delta_2 | C3-greedy - C3-static | non_inferiority_lower | 0.002 |
| Delta_3 | G3 - C3-static | equivalence | 0.002 |
| Delta_4 | G3 - L3 | equivalence | 0.002 |
| Delta_5 | C3-greedy - L3 | non_inferiority_upper | 0.003 |
| Delta_6 | L3 - C1 | superiority | - |
| Delta_7 | L3 - L1 | superiority | - |

**Підсумок пройдених/непройдених:**

| Контраст | kind | margin | Passed (unadj.) | Passed (Holm) |
|---|---|---|---|---|
| Delta_1 | superiority | - | 10/10 | 10/10 |
| Delta_2 | non_inferiority_lower | 0.002 | 10/10 | 10/10 |
| Delta_3 | equivalence | 0.002 | 9/10 | 9/10 |
| Delta_4 | equivalence | 0.002 | 7/10 | 7/10 |
| Delta_5 | non_inferiority_upper | 0.003 | 8/10 | 8/10 |
| Delta_6 | superiority | - | 10/10 | 10/10 |
| Delta_7 | superiority | - | 10/10 | 10/10 |
| **Total** | - | - | **64/70** | **64/70** |

**Клітинки, де гіпотеза не пройшла:**

- **Delta_3** (kind=equivalence, margin=0.002)
  - hierarchical_N30: Δ_obs = -0.00149, 95% CI [-0.00258, -0.00055]
- **Delta_4** (kind=equivalence, margin=0.002)
  - hierarchical_N30: Δ_obs = -0.00185, 95% CI [-0.00315, -0.00078]
  - hierarchical_N160: Δ_obs = +0.00228, 95% CI [+0.00103, +0.00363]
  - hierarchical_N200: Δ_obs = +0.00322, 95% CI [+0.00158, +0.00484]
- **Delta_5** (kind=non_inferiority_upper, margin=0.003)
  - hierarchical_N160: Δ_obs = +0.00298, 95% CI [+0.00174, +0.00435]
  - hierarchical_N200: Δ_obs = +0.00373, 95% CI [+0.00203, +0.00543]

> **CI type:** percentile paired bootstrap, B=2000, однакові індекси ресемплінгу для обох плечей.  
> p_proxy=0.0 у primary CSV = жоден bootstrap-реплікат не за null boundary; не "точне p=0". Calibrated p-proxy - §6.6.

---

## 3. Глобальний H5 - IUT (strict upper < margin per v1.2)

**Verdict: `insufficient_evidence_for_NI_globally`.**

8/10 клітинок задовольняють strict IUT; hier N=160, 200 - ні.

| Клітинка | Δ_obs | 95% lower CI | 95% upper CI | margin | strict < margin? |
|---|---:|---:|---:|---:|---|
| dense_N30 | +0.00076 | +0.00040 | +0.00114 | 0.003 | YES |
| dense_N50 | +0.00064 | +0.00039 | +0.00088 | 0.003 | YES |
| dense_N80 | +0.00051 | +0.00000 | +0.00097 | 0.003 | YES |
| dense_N120 | +0.00174 | +0.00112 | +0.00234 | 0.003 | YES |
| hierarchical_N30 | +0.00029 | -0.00023 | +0.00078 | 0.003 | YES |
| hierarchical_N50 | +0.00038 | -0.00003 | +0.00068 | 0.003 | YES |
| hierarchical_N80 | +0.00143 | +0.00058 | +0.00228 | 0.003 | YES |
| hierarchical_N120 | +0.00127 | +0.00053 | +0.00219 | 0.003 | YES |
| hierarchical_N160 | +0.00298 | +0.00174 | +0.00435 | 0.003 | NO |
| hierarchical_N200 | +0.00373 | +0.00203 | +0.00543 | 0.003 | NO |

> **Коректне формулювання:** "Для hier N=160, 200 недостатньо доказів non-inferiority при margin 0.3 pp"; **не** "L3 гірша за C3-greedy" і **не** "обидві точкові оцінки перевищують margin".

Non-strict interpretation (upper_95 <= margin) дає тотожний verdict для цієї серії.

---

## 4. Рання стійкість (CVaR_0.10 з ρ_T, виправлено)

**Primary рання метрика - CVaR_0.10 з `rho_T`, не медіани.** Hier N=200:

| Config | CVaR(ρ_T5) | CVaR(ρ_T10) | CVaR(ρ_T20) | CVaR(ρ_T100) | τ_95 (median) | non_recovered_95 |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 0.5202 | 0.5691 | 0.6523 | 0.8966 | 34 | 0.0 % |
| L1 | 0.3474 | 0.4190 | 0.5789 | 0.8849 | 34 | 0.0 % |
| C3-static | 0.6179 | 0.7018 | 0.8199 | 0.9626 | 12 | 0.0 % |
| G3 | 0.6179 | 0.7003 | 0.8186 | 0.9623 | 12 | 0.0 % |
| L3 | 0.5325 | 0.6637 | 0.8031 | 0.9591 | 12 | 0.0 % |
| C3-greedy | 0.6226 | 0.7040 | 0.8210 | 0.9628 | 12 | 0.0 % |

**Paired bootstrap Δ₅ CVaR на ранньому горизонті, hier N=200:**

- T=5: Δ_obs = +0.09010, 95% CI [+0.07132, +0.10950]
- T=10: Δ_obs = +0.04025, 95% CI [+0.02678, +0.05380]
- T=20: Δ_obs = +0.01795, 95% CI [+0.00973, +0.02710]
- T=100: Δ_obs = +0.00373, 95% CI [+0.00203, +0.00543]

**Ключові факти:**
- 100 % recovery до порога 0.95 **серед валідних сценаріїв** у всіх 60 комбінаціях за T=100.
- Повна таблиця ранніх CVaR контрастів для всіх 7 гіпотез × 10 клітинок × 3 горизонти - `FAIR_early_cvar_contrasts.csv` (210 рядків, кожен з 95% paired-bootstrap CI).
- Рання CVaR Δ₅(T=5) на hier N=200 ≈ **+0.09** - це *не* те саме, що різниця медіан (+0.0085). Ранні ефекти значно сильніші у хвості.
- Виправлена Figure 3 (`FAIR_fig3_early_resilience_v10_1_{uk,en}.{png,pdf}`) показує CVaR.

Ранній аналіз залишається **exploratory**, без зміни primary endpoint і margins.

---

## 5. Масштабування H4 (видимість) та H5 (децентралізація)

**Spearman rank correlation між Δ_obs і N** (з exact permutation two-sided p-values):

| Контраст | Topology | n cells | Spearman r | scipy asymptotic p | permutation p |
|---|---|---|---:|---:|---:|
| Delta_4 | hierarchical | 6 | 1.0000 | 0.0000 | 0.0028 |
| Delta_4 | dense | 4 | 1.0000 | 0.0000 | 0.0833 |
| Delta_5 | hierarchical | 6 | 0.9429 | 0.0048 | 0.0167 |
| Delta_5 | dense | 4 | 0.2000 | 0.8000 | 0.9167 |

**Інтерпретація:** у ієрархічній топології спостерігається позитивна рангова кореляція Δ_obs з N для Δ₄ та Δ₅; dense - не значуща. Твердження "строго монотонний тренд" прибрано; Spearman r=1.0 означає ідентичний рангового порядку, але базовий механізм тренду поза формальним preregistered аналізом.

Рисунки: `FAIR_fig4_scaling_v10_1_{uk,en}.{png,pdf}` (primary), `FAIR_fig7_early_cvar_scaling_v10_1_{uk,en}.{png,pdf}` (exploratory).

---

## 6. Sensitivity analysis

### 6.1. Exact Expected Shortfall (variant B)

Δ₅ для кожної клітинки збігається з conditional variant A у межах 10^-5; напрям та NI-decision ідентичні.

### 6.2. Pessimistic augmentation

За `Q(0)=1` pessimistic fill дорівнює **1/(T+1)**, не 1/T. `pess_0` та `pess_1_over_T` у CSV - sensitivity, **не** нижні математичні межі conditional CVaR.

Hier N=200 (4.5 % excluded), C3-greedy vs L3:

| Variant | CVaR C3-greedy | CVaR L3 | Δ₅ |
|---|---:|---:|---:|
| conditional (primary A) | 0.9628 | 0.9591 | +0.00373 |
| ES variant B | 0.9628 | 0.9591 | +0.00373 |
| pess 1/T (as coded) | 0.5329 | 0.5311 | +0.00183 |
| pess 0 | 0.5284 | 0.5266 | +0.00183 |

> Pessimistic варіанти знижують обидва плеча симетрично → Δ зменшується. Не стверджується математично гарантоване lower bound.

### 6.3. Post-disruption CVaR

`ρ_post = ((T+1)·ρ_code − 1)/T` ⇒ `Δ_post = ((T+1)/T)·Δ_code`.

- Δ₅ post-disruption CVaR, hier N=200 (bootstrap на `rho_post_disruption`): **0.003769**, 95 % CI [0.001964, 0.005514]
- Ідентичність: `((T+1)/T)*Δ_code` = **0.003769** (аналітично тотожно)

Повна таблиця Δ_post для 70 контрастів - `FAIR_post_disruption_contrasts.csv`.

### 6.4. Early-horizon CVaR

На T=5 Δ₅ CVaR hier N=200 = +0.090097, 95 % CI [+0.0713, +0.1095]. Exploratory, не primary.

### 6.5. Censoring та fractions excluded

| Topology | N | n_valid/n_total | exclusion_fraction |
|---|---|---|---:|
| hierarchical | 30 | 193/200 | 3.5 % |
| hierarchical | 50 | 192/200 | 4.0 % |
| hierarchical | 80 | 193/200 | 3.5 % |
| hierarchical | 120 | 191/200 | 4.5 % |
| hierarchical | 160 | 192/200 | 4.0 % |
| hierarchical | 200 | 191/200 | 4.5 % |
| dense | 30 | 200/200 | 0.0 % |
| dense | 50 | 200/200 | 0.0 % |
| dense | 80 | 200/200 | 0.0 % |
| dense | 120 | 200/200 | 0.0 % |

Жодна клітинка не перевищує 10 % поріг для `not_evaluable_incomplete_grid`.

### 6.6. Calibrated p-proxy (1/(B+1), null centered at boundary)

Для перевірки primary p_proxy (який у деяких випадках повертав точне 0) побудовано альтернативну версію з 1/(B+1) convention: null центрується на межі (superiority: 0; NI_upper: +margin; NI_lower: -margin), p-value = #{bootstrap більше/менше observed} / (B+1).

**Δ₅ clash cells (hier N=160, 200):**

- hier_N160: Δ_obs=+0.00298, upper CI=+0.00431, calibrated p (NI_upper)=0.5072 → не відхиляємо H0
- hier_N200: Δ_obs=+0.00373, upper CI=+0.00549, calibrated p (NI_upper)=0.7876 → не відхиляємо H0

Повна таблиця - `FAIR_calibrated_pproxy.csv`. Збіг Holm-adjusted та unadjusted verdicts **не доводить** FWER control сам по собі.

### 6.7. η retained-gain ratio (descriptive, НЕ preregistered)

`η = (J(L3) − J(C1)) / (J(C3-greedy) − J(C1))` - descriptive показник.

| Topology | N | J(C1) | J(L3) | J(C3-greedy) | η |
|---|---|---:|---:|---:|---:|
| dense | 30 | 0.9871 | 0.9927 | 0.9934 | **88.0 %** |
| dense | 50 | 0.9838 | 0.9921 | 0.9928 | **92.8 %** |
| dense | 80 | 0.9827 | 0.9923 | 0.9928 | **95.0 %** |
| dense | 120 | 0.9811 | 0.9907 | 0.9925 | **84.7 %** |
| hierarchical | 30 | 0.9664 | 0.9849 | 0.9851 | **98.5 %** |
| hierarchical | 50 | 0.9556 | 0.9815 | 0.9819 | **98.6 %** |
| hierarchical | 80 | 0.9393 | 0.9751 | 0.9765 | **96.2 %** |
| hierarchical | 120 | 0.9274 | 0.9717 | 0.9730 | **97.2 %** |
| hierarchical | 160 | 0.9115 | 0.9648 | 0.9677 | **94.7 %** |
| hierarchical | 200 | 0.8966 | 0.9591 | 0.9628 | **94.4 %** |

Для hier N=200 η ≈ 94.4 %. Показник **не** є новою preregistered hypothesis.

---

## 7. Час відновлення, кумулятивна втрата, частки виключених сценаріїв

**Median τ_95** (`tau_95_med`):

| Topology | N | C1 | L1 | C3-static | G3 | L3 | C3-greedy |
|---|---|---:|---:|---:|---:|---:|---:|
| hierarchical | 30 | 5 | 5 | 2 | 2 | 2 | 2 |
| hierarchical | 50 | 9 | 9 | 3 | 3 | 3 | 3 |
| hierarchical | 80 | 14 | 14 | 5 | 5 | 5 | 5 |
| hierarchical | 120 | 19 | 20 | 7 | 7 | 7 | 7 |
| hierarchical | 160 | 27 | 27 | 9 | 9 | 9 | 9 |
| hierarchical | 200 | 34 | 34 | 12 | 12 | 12 | 12 |
| dense | 30 | 2 | 2 | 1 | 1 | 1 | 1 |
| dense | 50 | 3 | 3 | 1 | 1 | 1 | 1 |
| dense | 80 | 4 | 5 | 2 | 2 | 2 | 2 |
| dense | 120 | 4 | 5 | 2 | 2 | 2 | 2 |

**Median L_T** (`L_T_cumulative_loss_med`, T=100):

| Topology | N | C1 | L1 | C3-static | G3 | L3 | C3-greedy |
|---|---|---:|---:|---:|---:|---:|---:|
| hierarchical | 30 | 1.400 | 1.400 | 0.750 | 0.750 | 0.700 | 0.750 |
| hierarchical | 50 | 2.061 | 2.152 | 0.970 | 0.970 | 0.955 | 0.955 |
| hierarchical | 80 | 3.130 | 3.259 | 1.333 | 1.333 | 1.333 | 1.315 |
| hierarchical | 120 | 4.244 | 4.671 | 1.695 | 1.695 | 1.768 | 1.646 |
| hierarchical | 160 | 5.582 | 5.886 | 2.105 | 2.105 | 2.152 | 2.095 |
| hierarchical | 200 | 6.723 | 7.248 | 2.496 | 2.511 | 2.613 | 2.474 |
| dense | 30 | 0.367 | 0.367 | 0.200 | 0.200 | 0.200 | 0.200 |
| dense | 50 | 0.580 | 0.600 | 0.300 | 0.300 | 0.300 | 0.300 |
| dense | 80 | 0.625 | 0.681 | 0.312 | 0.312 | 0.312 | 0.287 |
| dense | 120 | 0.625 | 0.867 | 0.292 | 0.292 | 0.354 | 0.292 |

**100 % recovery до 0.95 за T=100 - серед валідних сценаріїв** у всіх 60 комбінаціях.

---

## 8. Архітектурна декомпозиція (6 ефектів × 10 клітинок)

Повна таблиця - `FAIR_architecture_decomposition.csv`. Для кожного ефекту - CVaR_0.10 парна різниця з 95 % paired bootstrap CI.

**Ефекти:**
- parallel_repair_gain = C3-static - C1
- virtual_update_contrast = C3-greedy - C3-static
- composite_implementation = G3 - C3-static (**композитний**)
- information_restriction = L3 - G3
- overall_architecture_gain = L3 - C1
- equal_capacity_arch_cost = C3-greedy - L3 (= -Δ₄ направлений протилежно; також = Δ₅)

**Hier N=200:**

| Effect | Δ_obs | 95 % CI |
|---|---:|---:|
| parallel_repair_gain | +0.06596 | [+0.06112, +0.07058] |
| virtual_update_contrast | +0.00023 | [+0.00009, +0.00041] |
| composite_implementation | -0.00029 | [-0.00053, -0.00004] |
| information_restriction | -0.00322 | [-0.00487, -0.00149] |
| overall_architecture_gain | +0.06246 | [+0.05600, +0.06803] |
| equal_capacity_arch_cost | +0.00373 | [+0.00205, +0.00549] |

Водопадна візуалізація по характерних N - `FAIR_fig6_decomposition_v10_1_{uk,en}.{png,pdf}`.

> **Не стверджується**, що `composite_implementation` є чистим ефектом decision locus; це композитний контраст.

---

## 9. Порівняння з історичними M0-M5 та I1

M0-M5 та I1 використовують іншу експериментальну сітку, інші runner-реалізації, різні disruption-сценарії. Жодна з них **не** є paired arm FAIR - лише якісне узгодження.

### 9.1. I1 (information value)

I1 вивчав різницю `r=2` vs `r=∞` інформаційної видимості при одній K=1 архітектурі. Результат I1: dense Δ ≈ +0.00009; hierarchical Δ ≈ -0.00025.

**Узгодження з FAIR:** FAIR при K=3 вимірює Δ₄ (G3 vs L3). Hier N=30: Δ_obs = -0.00185; hier N=200: +0.00322. Чутливість до видимості при K=3 відрізняється від K=1 випадку I1.

### 9.2. M0 (archetypal reference)

M0 дескриптивні CVaR у рівновазі (reservations capacity ratio): dense ρ_CVaR ∈ [0.970, 0.988]; hier ∈ [0.955, 0.957]. FAIR C1 dense N=30: 0.9871; hier N=30: 0.9664. Відмінності очікувані через фіксований disruption-set у FAIR.

### 9.3. M1-M5 (досліджені фактори)

M1 - паралельне відновлення (K); M2 - координацію; M3 - масштабування; M4 - видимість; M5 - PPO ceiling vs informed-greedy oracle. Пряме числове порівняння CVaR з FAIR не визначене через різні disruption-сценарії. 3-arm конфігурації FAIR досягають CVaR у діапазоні, сумісному з M4/M5 висновками.

---

## 10. Наукова інтерпретація

### 10.1. Позитивні

1. Δ₁, Δ₆, Δ₇ superiority 10/10 - K=3 архітектури суворо кращі за K=1 як центрально, так і локально.
2. Δ₂ NI 10/10 - virtual update не поступається static у межах 0.2 pp. **Не стверджуємо гарантоване покращення**; це non-inferiority.
3. Δ₅ NI 8/10 - у dense і до N≤120 у hier декцентралізація L3 не поступається C3-greedy на більш ніж 0.3 pp CVaR.
4. Spearman rank correlation Δ₄, Δ₅ у hier додатні (permutation p=0.003, 0.017) - описує тренд, не "строго монотонний".
5. Швидка рання рекавері K=3 (median τ_95 у ~2.5-3× менше за K=1 на hier N=200).

### 10.2. Негативні

1. **Global H5 strict IUT: insufficient evidence for NI.** Hier N=160, 200 95% upper CI перевищує margin 0.003. Не стверджуємо, що L3 неприйнятна - всі архітектури ρ_CVaR > 0.95.
2. Δ₄ fails 3/10 у hier (N=30, 160, 200). Негативний знак на N=30 не приписуємо coordination overhead (communication costs не моделюються).
3. Δ₃ fails на hier N=30 (композитний контраст).

### 10.3. Null

1. Dense Δ₅ не досягає margin у жодній клітинці; Spearman проти N не значущий.
2. 100 % recovery to 0.95 для валідних сценаріїв.

### 10.4. Контрадикторні/дискусійні

1. C3-static ≡ offline-oracle+TokenCoordinator, але G3 ≠ C3-static - композитний контраст.
2. Pessimistic CVaR не є математичним lower bound; у hier N=200 **зменшує** |Δ₅|.

### 10.5. Обмеження

- Сітка фіксована (10 клітинок). Екстраполяція поза неї - поза задекларованою область.
- Communication costs і реальна вартість координації **не моделюються**.
- **Economic interpretations** вилучено - вимагають cost model.
- U1-серія, RL-навчання, public release, переписування статті - заблоковані.

---

## Статистичне джерело

- Primary B: **2000**.
- Bootstrap: paired, shared індекси.
- Primary CI: percentile 2.5-97.5.
- Primary p_proxy: tail probability (значення 0.0 = жоден репліка за null boundary).
- Calibrated p-proxy (sensitivity): 1/(B+1), null centered at boundary.
- Holm step-down per cell (7 members, α=0.05).
- Global IUT: strict upper_95 < margin.
- Config SHA256: `a75d11ee62bc6013557a7b285f05e53a308f85f75ac0022f3e84c790f019e7f5`.
- Seeds: per-contrast SHA-256 (`cell_key + name`).
- Повний metadata: `FAIR_reproducibility_v10_1.json`.

---

**Автори/affiliation:**  
Погорєлов С.В. (`svpog`), науковий керівник, перший автор - НТУ "ХПІ", кафедра обчислювальної математики та аналізу даних.  
Яновський О.В., PhD-здобувач, основний дослідник - НТУ "ХПІ"; ORCID `0009-0002-4310-2843`.  
Claude Opus 4.7 - помічник з методології, коду, аналізу, документації.  
Протокол v1.2 (commit `ab17afb`). Звіт v10.1 згенеровано **автоматично** з агрегованих CSV, 2026-12-07.  