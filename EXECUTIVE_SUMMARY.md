# Executive Summary — Amman Digital Market Analytics

## Overview

This analysis covers the Amman Digital Market's sales performance across 6 cities in Jordan, based on 443 completed orders from 100 registered customers purchasing across 6 product categories. All cancelled orders and data entry errors (quantities above 100) were excluded before analysis. The findings below are drawn from 48,701.50 JOD in total verified revenue.

---

## Finding 1: Revenue Is Heavily Concentrated in Amman, But Per-Order Spending Is Equal Across Cities

Amman generates 15,719 JOD — more than double the next city (Irbid at 7,250.50 JOD) and nearly 4x cities like Aqaba (4,167.50 JOD). However, a statistical comparison of order values between Amman and Irbid (Welch's t-test, p = 0.53) shows that customers in both cities spend the same amount per order on average — 114.74 JOD in Amman vs. 109.86 JOD in Irbid. The revenue gap is driven entirely by order volume, not spending behavior. Amman simply has more active customers, not richer ones.

See: `output/kpi3_revenue_by_city.png`

---

## Finding 2: Product Category Determines How Much Customers Spend Per Order

Books lead in both average order value (70.46 JOD per order) and total revenue share (23.1%), followed closely by Electronics (52.40 JOD, 22.6%) and Clothing (48.01 JOD, 21.2%). At the bottom, Sports and Food & Beverage average just 27–28 JOD per order. A one-way ANOVA confirms these differences are statistically significant (F = 56.79, p < 0.0001) — meaning category is a strong predictor of order size. The top three categories (Books, Electronics, Clothing) together account for 67% of total revenue.

See: `output/kpi4_aov_by_category.png`, `output/kpi5_category_share.png`

---

## Finding 3: Revenue Growth Is Volatile, With Two Unusually Large Spikes

Monthly revenue fluctuated considerably across the 18-month period, with an average month-over-month growth of 9.3%. However, this average is heavily skewed by two outlier months: March 2025 (+79%) and June 2025 (+152%). Outside these spikes, most months show modest growth or small declines. February 2024 saw the steepest drop at −27%. The volatility suggests revenue is sensitive to a small number of large orders rather than being driven by a broad, stable customer base.

See: `output/kpi1_2_revenue_trend.png`

---

## Recommendations

**1. Invest in customer acquisition outside Amman.**
The data shows customers in Irbid, Zarqa, and Madaba spend just as much per order as Amman customers. The only difference is volume. Targeted marketing campaigns in these cities would directly increase revenue without requiring any change to pricing or product mix.

**2. Investigate what drove the March and June 2025 revenue spikes — then replicate them.**
A 79% and 152% MoM increase in back-to-back quarters is not organic growth; it likely reflects a promotion, a bulk order, or a seasonal event. If the cause can be identified, it can be planned and repeated. If it was a one-time large order, the market needs to build a broader base to reduce dependence on single transactions.

**3. Grow Sports and Food & Beverage order values through bundling.**
These two categories average under 28 JOD per order — less than half the Books average. Introducing product bundles or minimum-order incentives (e.g., free delivery above 50 JOD) in these categories could raise their AOV and reduce the revenue concentration risk in the top three categories.