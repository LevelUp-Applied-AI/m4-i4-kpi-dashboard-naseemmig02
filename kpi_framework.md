# KPI Framework — Amman Digital Market

## KPI 1: Monthly Revenue Trend

| Element | Content |
|---|---|
| **Name** | Monthly Revenue Trend |
| **Definition** | Total revenue generated across all completed and shipped orders, grouped by calendar month |
| **Formula** | SUM(quantity × unit_price) per month, excluding cancelled orders and quantity > 100 |
| **Data source** | order_items (quantity), products (unit_price), orders (order_date, status) |
| **Baseline value** | Total annual revenue: 48,701.50 JOD across 12 months |
| **Interpretation** | Revenue grew consistently month-over-month throughout the year, indicating healthy demand. Any month with declining revenue should trigger a review of order volume and pricing. |

---

## KPI 2: Month-over-Month Revenue Growth Rate

| Element | Content |
|---|---|
| **Name** | Month-over-Month (MoM) Revenue Growth Rate |
| **Definition** | Percentage change in total monthly revenue compared to the previous month |
| **Formula** | (current_month_revenue − previous_month_revenue) / previous_month_revenue × 100 |
| **Data source** | order_items (quantity), products (unit_price), orders (order_date, status) |
| **Baseline value** | Average MoM growth rate: 9.3% |
| **Interpretation** | An average MoM growth of 9.3% reflects strong momentum. Negative MoM months are red flags that should prompt investigation into order cancellations, product availability, or seasonal effects. A sustained rate above 5% indicates the market is scaling effectively. |

---

## KPI 3: Revenue by City (Cohort Segmentation)

| Element | Content |
|---|---|
| **Name** | Revenue by Customer City |
| **Definition** | Total revenue attributed to customers in each city, based on their city at registration |
| **Formula** | SUM(quantity × unit_price) grouped by customer city |
| **Data source** | order_items (quantity), products (unit_price), orders (customer_id), customers (city) |
| **Baseline value** | Amman: 15,719.00 JOD (top city); some customers have NULL city |
| **Interpretation** | Amman accounts for the largest share of revenue, reflecting its size as Jordan's capital. Cities with lower revenue represent expansion opportunities. NULL city values represent a data quality gap that may be undercounting regional performance. |

### Statistical Validation — Amman vs. Irbid Order Value

**Hypothesis**

- H₀: Mean order value is equal for Amman and Irbid customers
- H₁: Mean order value differs between Amman and Irbid customers

**Test used:** Welch's independent samples t-test (chosen because the two groups have unequal sample sizes and we cannot assume equal variances)

**Results**

| Metric | Value |
|---|---|
| Amman mean order value | 114.74 JOD |
| Irbid mean order value | 109.86 JOD |
| t-statistic | 0.6334 |
| p-value | 0.5273 |
| Cohen's d | 0.094 |

**Interpretation:** With p = 0.5273, we fail to reject H₀. The difference in mean order value between Amman and Irbid customers is not statistically significant. Cohen's d = 0.094 confirms the effect size is negligible. Customers in both cities spend at roughly the same level per order — the revenue gap between cities is driven by order volume (more customers in Amman), not higher individual spending.

---

## KPI 4: Average Order Value by Product Category

| Element | Content |
|---|---|
| **Name** | Average Order Value by Product Category |
| **Definition** | Mean revenue per order, segmented by the product category purchased |
| **Formula** | MEAN(SUM(quantity × unit_price) per order) grouped by category |
| **Data source** | order_items (quantity, order_id), products (unit_price, category) |
| **Baseline value** | Books: 70.46 JOD (highest); remaining categories vary |
| **Interpretation** | Categories with higher AOV generate more revenue per transaction. A category with high AOV but low order volume may benefit from targeted promotions to increase frequency. A low AOV category with high volume may benefit from upsell strategies. |

### Statistical Validation — AOV Across Product Categories

**Hypothesis**

- H₀: Mean order value is equal across all product categories
- H₁: At least one product category has a different mean order value

**Test used:** One-way ANOVA (chosen because we are comparing means across more than two independent groups)

**Results**

| Metric | Value |
|---|---|
| F-statistic |  56.7853 |
| p-value | < 0.0001 |

**Interpretation:** With p < 0.0001, we reject H₀. Average order value differs significantly across product categories. This means the category a customer shops in is a meaningful predictor of how much they spend per order — the market should tailor pricing, bundling, and promotions differently per category rather than applying a uniform strategy.

---

## KPI 5: Category Revenue Share

| Element | Content |
|---|---|
| **Name** | Category Revenue Share |
| **Definition** | Each product category's contribution to total market revenue, expressed as a percentage |
| **Formula** | SUM(quantity × unit_price) per category / total revenue × 100 |
| **Data source** | order_items (quantity), products (unit_price, category) |
| **Baseline value** | Books: 23.1% (leading category) |
| **Interpretation** | Revenue concentration in one or two categories creates business risk. A healthy marketplace distributes revenue more evenly. If Books dominates, the market is vulnerable to disruptions in that category. Growing the share of underperforming categories would improve resilience and diversification. |