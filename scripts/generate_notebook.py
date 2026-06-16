import json
import os

def build_notebook():
    notebook = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# Multi-Channel Marketing Analytics & Attribution Framework\n",
                    "### Data-Driven Growth Analysis, SQL KPIs, and Markov Chain Attribution Modeling\n",
                    "\n",
                    "This notebook outlines the complete analytical workflow used to evaluate multi-channel marketing performance. It contains:\n",
                    "1. Database connection & SQL schema definition.\n",
                    "2. KPI calculation using SQLite (Spend, Impressions, Clicks, CTR, CPC, conversions, revenue, ROAS, and CAC).\n",
                    "3. Customer Journey analysis (path lengths and top-performing sequences).\n",
                    "4. Data-driven Markov Chain attribution modeling in Python.\n",
                    "5. Heuristic vs. Algorithmic model comparison and final budget optimization strategy."
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 1. Setup and Environment Initialization\n",
                    "We start by importing necessary libraries and connecting to the SQLite database containing campaign and touchpoint records."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "import os\n",
                    "import sqlite3\n",
                    "import pandas as pd\n",
                    "import numpy as np\n",
                    "import matplotlib.pyplot as plt\n",
                    "\n",
                    "# Set database path\n",
                    "db_path = os.path.join(\"data\", \"marketing_analytics.db\")\n",
                    "conn = sqlite3.connect(db_path)\n",
                    "print(\"Connected to database successfully.\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 2. Channel-Level Overview (SQL Analysis)\n",
                    "Let's run SQL queries to calculate overall cost efficiency metrics (Spend, Impressions, Clicks, Click-Through Rate (CTR), and Cost-Per-Click (CPC)) by acquisition channel."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "query_channel = \"\"\"\n",
                    "SELECT \n",
                    "    channel,\n",
                    "    SUM(spend) AS total_spend,\n",
                    "    SUM(impressions) AS total_impressions,\n",
                    "    SUM(clicks) AS total_clicks,\n",
                    "    ROUND(CAST(SUM(clicks) AS REAL) / SUM(impressions) * 100, 3) AS overall_ctr_pct,\n",
                    "    CASE WHEN SUM(clicks) > 0 THEN ROUND(SUM(spend) / SUM(clicks), 2) ELSE 0 END AS overall_cpc\n",
                    "FROM campaigns\n",
                    "GROUP BY channel\n",
                    "ORDER BY total_spend DESC;\n",
                    "\"\"\"\n",
                    "df_channel = pd.read_sql_query(query_channel, conn)\n",
                    "df_channel"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 3. Customer Cohort & Lifetime Value (LTV) Analysis\n",
                    "We analyze customer growth volume, average Lifetime Value (LTV), and total cohort value grouped by monthly signup cohorts."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "query_cohort = \"\"\"\n",
                    "SELECT \n",
                    "    cohort,\n",
                    "    COUNT(customer_id) AS new_customers,\n",
                    "    ROUND(AVG(ltv), 2) AS avg_customer_ltv,\n",
                    "    ROUND(SUM(ltv), 2) AS total_cohort_value\n",
                    "FROM customers\n",
                    "GROUP BY cohort\n",
                    "ORDER BY cohort;\n",
                    "\"\"\"\n",
                    "df_cohort = pd.read_sql_query(query_cohort, conn)\n",
                    "df_cohort"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 4. Customer Journey Path Lengths\n",
                    "How many marketing interactions does a customer typically experience before committing to a purchase?"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "query_path_lengths = \"\"\"\n",
                    "WITH journey_lengths AS (\n",
                    "    SELECT \n",
                    "        cookie_id,\n",
                    "        COUNT(touchpoint_id) AS path_length\n",
                    "    FROM touchpoints\n",
                    "    WHERE event_type != 'conversion'\n",
                    "    GROUP BY cookie_id\n",
                    ")\n",
                    "SELECT \n",
                    "    path_length,\n",
                    "    COUNT(cookie_id) AS total_journeys,\n",
                    "    ROUND(CAST(COUNT(cookie_id) AS REAL) / (SELECT COUNT(DISTINCT cookie_id) FROM touchpoints) * 100, 2) AS percentage_of_journeys\n",
                    "FROM journey_lengths\n",
                    "GROUP BY path_length\n",
                    "ORDER BY path_length;\n",
                    "\"\"\"\n",
                    "df_lengths = pd.read_sql_query(query_path_lengths, conn)\n",
                    "df_lengths"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 5. Top 10 Conversion Paths\n",
                    "By grouping and string-joining channel interactions chronologically, we isolate the highest-converting marketing path flows."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "query_top_paths = \"\"\"\n",
                    "WITH ordered_touchpoints AS (\n",
                    "    SELECT \n",
                    "        cookie_id,\n",
                    "        channel,\n",
                    "        timestamp,\n",
                    "        ROW_NUMBER() OVER(PARTITION BY cookie_id ORDER BY timestamp) as row_num\n",
                    "    FROM touchpoints\n",
                    "    WHERE event_type != 'conversion'\n",
                    "),\n",
                    "path_strings AS (\n",
                    "    SELECT \n",
                    "        cookie_id,\n",
                    "        GROUP_CONCAT(channel, ' -> ') AS path_flow\n",
                    "    FROM ordered_touchpoints\n",
                    "    GROUP BY cookie_id\n",
                    ")\n",
                    "SELECT \n",
                    "    p.path_flow,\n",
                    "    COUNT(DISTINCT t.customer_id) AS conversions,\n",
                    "    ROUND(SUM(t.revenue), 2) AS total_revenue,\n",
                    "    ROUND(AVG(t.revenue), 2) AS avg_order_value\n",
                    "FROM path_strings p\n",
                    "JOIN touchpoints t ON p.cookie_id = t.cookie_id\n",
                    "WHERE t.event_type = 'conversion'\n",
                    "GROUP BY p.path_flow\n",
                    "ORDER BY conversions DESC\n",
                    "LIMIT 10;\n",
                    "\"\"\"\n",
                    "df_paths = pd.read_sql_query(query_top_paths, conn)\n",
                    "df_paths"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 6. Multi-Channel Attribution Modeling\n",
                    "We run the mathematical attribution scripts to compute First-Touch, Last-Touch, Linear, U-Shaped, Time Decay, and Markov Chain models."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Run attribution engine\n",
                    "import sys\n",
                    "sys.path.append('scripts')\n",
                    "from attribution_models import calculate_attribution\n",
                    "\n",
                    "df_attr = calculate_attribution(db_path)\n",
                    "df_attr.head(12)"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 7. Strategic Optimization: ROI under Heuristic vs. Markov Models\n",
                    "Let's merge campaign spends and look at how the Return on Ad Spend (ROAS) and Customer Acquisition Cost (CAC) shift when applying the data-driven Markov Chain model."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Fetch channel spend\n",
                    "df_spend = pd.read_sql_query(\"SELECT channel, SUM(spend) as spend FROM campaigns GROUP BY channel\", conn)\n",
                    "channel_spend = dict(zip(df_spend['channel'], df_spend['spend']))\n",
                    "\n",
                    "# Filter to Last Touch and Markov Chain models to compare\n",
                    "df_compare = df_attr[df_attr['model'].isin(['Last Touch', 'Markov Chain'])].copy()\n",
                    "df_compare['spend'] = df_compare['channel'].map(lambda x: channel_spend.get(x, 0.0))\n",
                    "\n",
                    "# Compute ROAS & CAC\n",
                    "df_compare['roas'] = np.where(df_compare['spend'] > 0, df_compare['revenue'] / df_compare['spend'], 0.0)\n",
                    "df_compare['cac'] = np.where(df_compare['conversions'] > 0, df_compare['spend'] / df_compare['conversions'], 0.0)\n",
                    "\n",
                    "df_compare = df_compare.round(2)\n",
                    "df_compare"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "### 7.1 Visualizing the Shift in Revenue Attribution"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Pivot for easy plotting\n",
                    "df_pivot = df_compare.pivot(index='channel', columns='model', values='revenue')\n",
                    "\n",
                    "df_pivot.plot(kind='bar', figsize=(10, 6), color=['#3b82f6', '#6366f1'])\n",
                    "plt.title('Revenue Attribution Comparison: Last Touch vs. Markov Chain')\n",
                    "plt.ylabel('Attributed Revenue ($)')\n",
                    "plt.xlabel('Channel')\n",
                    "plt.xticks(rotation=45)\n",
                    "plt.grid(axis='y', linestyle='--', alpha=0.7)\n",
                    "plt.tight_layout()\n",
                    "plt.show()"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "---\n",
                    "## 8. Budget Reallocation Recommendations\n",
                    "Based on Markov Chain efficiency weights, we perform budget optimization for a $100,000 marketing budget. Channels with higher ROAS are scaled, while inefficient channels are defunded."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "paid_channels = ['Paid Search', 'Paid Social', 'Email', 'Referral']\n",
                    "target_budget = 100000.0\n",
                    "\n",
                    "# Extract Markov results for paid channels\n",
                    "df_markov = df_compare[df_compare['model'] == 'Markov Chain'].copy()\n",
                    "df_markov = df_markov[df_markov['channel'].isin(paid_channels)]\n",
                    "\n",
                    "total_markov_rev = df_markov['revenue'].sum()\n",
                    "\n",
                    "# Allocate budget proportionally to attributed revenue share\n",
                    "df_markov['opt_spend'] = (df_markov['revenue'] / total_markov_rev) * target_budget\n",
                    "df_markov['projected_rev'] = df_markov['opt_spend'] * df_markov['roas']\n",
                    "\n",
                    "# Summarize Reallocation Strategy\n",
                    "df_realloc = df_markov[['channel', 'spend', 'opt_spend', 'roas', 'projected_rev']].copy()\n",
                    "df_realloc.columns = ['Paid Channel', 'Current Spend ($)', 'Optimized Spend ($)', 'ROAS', 'Projected Revenue ($)']\n",
                    "df_realloc['Spend Shift ($)'] = df_realloc['Optimized Spend ($)'] - df_realloc['Current Spend ($)']\n",
                    "df_realloc.round(2)"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Close connections\n",
                    "conn.close()\n",
                    "print(\"Database connection closed. Analysis completed successfully!\")"
                ]
            }
        ],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "name": "python"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 2
    }
    
    base_dir = r"C:\Users\nisch\.gemini\antigravity\scratch\marketing_analytics"
    notebook_path = os.path.join(base_dir, "Multi_Channel_Marketing_Attribution_Analysis.ipynb")
    
    with open(notebook_path, 'w') as f:
        json.dump(notebook, f, indent=2)
        
    print(f"Jupyter Notebook successfully created at: {notebook_path}")

if __name__ == "__main__":
    build_notebook()
