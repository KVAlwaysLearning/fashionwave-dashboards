"""Case-study registry: add one entry here (plus its folder) to put a new case study on the site."""

CASE_STUDIES = [
    {
        "key": "fashionwave", "prefix": "/fashionwave", "package": "FashionWave", "code": "FW", "side_id": "fw-side", "bar_id": "xf-bar",
        "name": "FashionWave", "tag": "Retail · Sales analytics",
        "title": "What drives sales, profit and weekend performance?",
        "summary": "A 50-store fashion retailer with flat weekend sales. Category and product profitability, "
                   "weekend vs weekday behaviour, discount impact, store performance and customer segments.",
        "report": "/assets/reports/FashionWave_Sales_Analysis_Report.pdf",
        "repo": "https://github.com/KVAlwaysLearning/case-studies/tree/main/FashionWave",
    },
    {
        "key": "boxify", "prefix": "/boxify", "package": "Boxify", "code": "BX", "side_id": "bx-side", "bar_id": "bx-bar",
        "name": "Boxify", "tag": "E-commerce · Customer churn",
        "title": "Why do subscribers cancel, and who will cancel next?",
        "summary": "A subscription-box service losing customers in their first 6 months. Churn by segment, engagement, "
                   "lifetime value, revenue lost and a logistic-regression churn model.",
        "report": "/assets/reports/Boxify_Churn_Analysis_Report.pdf",
        "repo": "https://github.com/KVAlwaysLearning/case-studies/tree/main/Boxify",
    },
    {
        "key": "tastybites", "prefix": "/tastybites", "package": "TastyBites", "code": "TB", "side_id": "tb-side", "bar_id": "tb-bar",
        "name": "TastyBites", "tag": "Food delivery · Pricing & profit",
        "title": "Which products make money, and how should we price them?",
        "summary": "A multi-city food delivery app where some best-sellers earn little profit. Product profitability, "
                   "discount impact, volume traps, price sensitivity and bundle opportunities.",
        "report": "/assets/reports/TastyBites_Pricing_Profitability_Report.pdf",
        "repo": "https://github.com/KVAlwaysLearning/case-studies/tree/main/TastyBites",
    },
    {
        "key": "glowup", "prefix": "/glowup", "package": "GlowUp", "code": "GU", "side_id": "gu-side", "bar_id": "gu-bar",
        "name": "GlowUp", "tag": "Beauty D2C · Marketing ROI",
        "title": "Which campaigns pay back, and where should the budget go?",
        "summary": "A skincare startup running social, influencer, email and event campaigns. Campaign ROI, channel CPA, "
                   "high-lead low-conversion campaigns, timing and a next-quarter budget planner.",
        "report": "/assets/reports/GlowUp_Marketing_ROI_Report.pdf",
        "repo": "https://github.com/KVAlwaysLearning/case-studies/tree/main/GlowUp",
    },
    {
        "key": "toyjoy", "prefix": "/toyjoy", "package": "ToyJoy", "code": "TJ", "side_id": "tj-side", "bar_id": "tj-bar",
        "name": "ToyJoy", "tag": "Toy retail · Inventory",
        "title": "Too much of some toys, too little of others: how should we stock?",
        "summary": "A toy seller with stores and an online shop, left with excess stock after the holidays and stockouts on best-sellers. "
                   "Overstock, lost sales, seasonality, a demand forecast and a reorder-point simulator.",
        "report": "/assets/reports/ToyJoy_Seasonal_Inventory_Report.pdf",
        "repo": "https://github.com/KVAlwaysLearning/case-studies/tree/main/ToyJoy",
    },
]
GITHUB = "https://github.com/KVAlwaysLearning/case-studies"
