import dash
from dash import html
from GlowUp.data import QUALITY
from common.ui import kpi, page_header

dash.register_page(__name__, path="/glowup/data-quality", name="Data & assumptions", order=7, icon="ⓘ")
q = QUALITY
ctr = ", ".join(f"{k} {100 * v:.2f}%" for k, v in sorted(q["ctr_by_format"].items()))
layout = html.Div([
    page_header("Data quality and assumptions", "How the raw campaign data was cleaned and which assumptions the analysis uses."),
    html.Div(className="kpi-row", children=[
        kpi("Raw rows", f"{q['raw_rows']:,}"), kpi("Duplicates", f"{q['duplicates']:,}"),
        kpi("Offline events", f"{q['events']}", "no clicks / impressions by design"),
        kpi("Digital: missing clicks", f"{q['missing_clicks_digital']}", "imputed", "bad"),
        kpi("Digital: missing impressions", f"{q['missing_impr_digital']}", f"{q['missing_both_digital']} missing both", "bad"),
        kpi("Campaigns analysed", f"{q['clean_rows']:,}"),
    ]),
    html.Div(className="card full", children=[
        html.H3("Cleaning steps"),
        html.Ul([
            html.Li("Offline events (pop-ups, college fests, workshops) have no clicks or impressions. They are left blank and excluded from CTR; "
                    "their ROI, CPA and conversion rate use spend, leads, conversions and revenue as normal."),
            html.Li("Digital campaigns missing clicks: clicks = impressions × the median CTR of the same format."),
            html.Li("Digital campaigns missing impressions: impressions = clicks ÷ the format's median CTR."),
            html.Li("Missing both: impressions = spend × the format's median impressions per ₹, then clicks from the median CTR."),
            html.Li(f"Median CTR by format used: {ctr}."),
            html.Li("Imputed values only affect engagement metrics (CTR, funnel). ROI, CPA and conversions never use them."),
            html.Li("Campaign theme, product and format are read from CampaignName (theme | product | format)."),
        ]),
        html.H3("Definitions and assumptions"),
        html.Ul([
            html.Li("Period: 1 Dec 2025 – 30 Nov 2026 (12 months). Synthetic dataset built for this case study. Amounts in ₹."),
            html.Li("ROI % = (Revenue − Spend) ÷ Spend × 100. CPA = Spend ÷ Conversions. ROAS = Revenue ÷ Spend."),
            html.Li("Revenue is taken as attributed in the data. Overlap between campaigns (a customer seeing both an ad and an email) is not adjusted."),
            html.Li("Spend covers media, influencer fees, event costs and creative. Product cost (margin) is not included, so ROI is a marketing return, not profit."),
            html.Li("A campaign belongs to the month and quarter it starts in. Quarters follow the 12-month window: Q1 Dec–Feb … Q4 Sep–Nov."),
            html.Li("High leads, low conversion = more leads than the median campaign and a lead-to-customer rate under 5%."),
            html.Li("Social likes and shares are not in the dataset, so engagement uses clicks, impressions and CTR."),
            html.Li("Budget plan: extra spend is assumed to earn less than past ROAS (default 70%) because the best audiences get used first."),
        ]),
    ]),
])
