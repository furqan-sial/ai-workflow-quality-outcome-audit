# AI / Automation Workflow Quality, Drift & Outcome Audit

An exploratory and non-parametric statistical audit evaluating operational speed, escalation flags, verification quality, temporal drift, and realized net value across `AI Automated` and `Manual Review` workflows.

> **Data & Methodology Note:** This project analyzes a 90-case simulated operational audit dataset (`workflow_audit.csv`) across 12 sequential weeks (`n = 50` AI Automated, `n = 40` Manual Review) designed for statistical methodology demonstration and portfolio evaluation.

## Core Audit Questions
1. Does `AI Automated` processing significantly reduce handling time compared to `Manual Review`, and how does that compare against approval rates and net value?
2. Are escalation flags (`flag_triggered`) associated with `workflow_mode`, and how do quality scores and approvals behave across `complexity_tier` (`Standard`, `Complex`, `Edge Case`)?
3. Do quality scores, flag rates, or approvals show signs of late-period drift (`W9-W12` vs. `W1-W8`)?

## Summary Metrics & Statistical Findings
* **Overall Portfolio (`N = 90`):** Overall flag rate **20.0%**, overall approval rate **65.6%**, and total realized net value **$42,683.80** (`$15,343.95` via `AI Automated` vs. `$27,339.85` via `Manual Review`).
* **Processing Speed (`Mann-Whitney U`):** `AI Automated` median **3.69 min** ($\text{IQR} = 4.01$) vs. `Manual Review` median **13.39 min** ($\text{IQR} = 12.80$); $U = 176.0$, $p = 2.2810 \times 10^{-11}$, rank-biserial $r = 0.8240$.
* **Escalation Flags (`Chi-Square` & `Fisher Exact`):** `AI Automated` flag rate **28.0%** (approval **50.0%**) vs. `Manual Review` **10.0%** (approval **85.0%**); $\chi^2 = 3.4453$, $\text{df} = 1$, $p = 0.0634$, Cramér's $V = 0.1957$ (min expected cell count $= 8.00$); 2×2 Fisher exact $p = 0.0380$ ($\text{OR} = 0.2857$).
* **Complexity Tier Quality (`Kruskal-Wallis`):** Median quality drops from **91.40** (`Standard`, $n = 45$, **86.7%** approval) to **84.90** (`Complex`, $n = 25$, **64.0%** approval) to **69.65** (`Edge Case`, $n = 20$, **20.0%** approval, **45.0%** flag rate); $H = 39.6966$, $\text{df} = 2$, $p = 2.3988 \times 10^{-9}$, $\varepsilon^2 = 0.4333$.
* **Temporal Drift Check (`W1-W8` vs. `W9-W12`):** For `AI Automated`, median quality shifts from **85.80** ($n = 29$) to **78.40** ($n = 21$) with flag rate shifting from **31.0%** to **23.8%** (quality Mann-Whitney $U = 373.0$, $p = 0.1813$; flag rate $\chi^2 = 0.0588$, $p = 0.8084$).

## Visual Outputs (`charts/`)
* **Processing Time by Workflow Mode:**
  ![Processing Time by Workflow Mode](charts/01_processing_time_by_mode.png)
* **Escalation Flag Rate vs. Approval Rate:**
  ![Escalation Flag Rate vs. Approval Rate](charts/02_flags_and_approval_by_mode.png)
* **Quality Score Across Complexity Tiers:**
  ![Quality Score Across Complexity Tiers](charts/03_quality_by_complexity_tier.png)
* **AI Automated Drift Check:**
  ![AI Automated Drift Check](charts/04_ai_drift_flag_rate.png)

## Limitations & Next Steps
* **Sample Size & Simulation:** Built on a 90-record simulated dataset (`n = 90`) with subgroup splits (`n = 21` in late-window AI cases), limiting statistical power on drift and subgroup comparisons.
* **Routing & Confounding:** Real-world workflows can involve non-random routing or queue selection bias between automated and human reviewers.
* **Next Steps:** Validate against production workflow/CRM logs, expand sample size, and pair threshold-based drift alerts with human-in-the-loop routing for complex/edge cases.