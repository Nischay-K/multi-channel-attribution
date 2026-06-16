import os
import sqlite3
import json
import pandas as pd
import numpy as np
from attribution_models import calculate_attribution

def parse_sql_queries(queries_path):
    """Parses SQL queries from a file based on '-- Query: [Name]' markers."""
    with open(queries_path, 'r') as f:
        content = f.read()
        
    parts = content.split('-- Query: ')
    queries = {}
    
    for part in parts[1:]:
        lines = part.split('\n')
        name = lines[0].strip()
        sql_lines = []
        for line in lines[1:]:
            # Keep non-comment lines or empty lines
            if not line.strip().startswith('--'):
                sql_lines.append(line)
        queries[name] = '\n'.join(sql_lines).strip()
        
    return queries

def execute_queries_and_attribution():
    base_dir = r"C:\Users\nisch\.gemini\antigravity\scratch\marketing_analytics"
    db_path = os.path.join(base_dir, "data", "marketing_analytics.db")
    queries_path = os.path.join(base_dir, "sql", "queries.sql")
    output_json_path = os.path.join(base_dir, "dashboard", "analysis_results.json")
    
    # 1. Parse SQL queries
    print("Parsing SQL queries...")
    queries = parse_sql_queries(queries_path)
    
    conn = sqlite3.connect(db_path)
    
    # 2. Run SQL analysis queries
    print("Executing analytical queries...")
    results = {}
    
    # Query: Channel Summary
    if 'Channel Summary' in queries:
        df_chan = pd.read_sql_query(queries['Channel Summary'], conn)
        results['channel_summary'] = df_chan.to_dict(orient='records')
    
    # Query: Cohort LTV & CAC
    if 'Cohort LTV & CAC' in queries:
        df_cohort = pd.read_sql_query(queries['Cohort LTV & CAC'], conn)
        results['cohort_summary'] = df_cohort.to_dict(orient='records')
        
    # Query: Journey Path Lengths
    if 'Journey Path Lengths' in queries:
        df_lengths = pd.read_sql_query(queries['Journey Path Lengths'], conn)
        results['journey_lengths'] = df_lengths.to_dict(orient='records')
        
    # Query: Top Conversion Paths
    if 'Top Conversion Paths' in queries:
        df_paths = pd.read_sql_query(queries['Top Conversion Paths'], conn)
        results['top_paths'] = df_paths.to_dict(orient='records')
        
    # Query: Segment Value Analysis
    if 'Segment Value Analysis' in queries:
        df_segment = pd.read_sql_query(queries['Segment Value Analysis'], conn)
        results['segment_summary'] = df_segment.to_dict(orient='records')
        
    # Query: Campaign Performance Matrix
    if 'Campaign Performance Matrix' in queries:
        df_campaign = pd.read_sql_query(queries['Campaign Performance Matrix'], conn)
        results['campaigns_summary'] = df_campaign.to_dict(orient='records')
        
    # 3. Calculate Multi-Channel Attribution
    print("Running attribution engine...")
    attr_df = calculate_attribution(db_path)
    
    # 4. Integrate spend to calculate CAC and ROAS under different models
    # Fetch campaign spend by channel
    spend_query = "SELECT channel, SUM(spend) as spend FROM campaigns GROUP BY channel"
    df_spend = pd.read_sql_query(spend_query, conn)
    channel_spend = dict(zip(df_spend['channel'], df_spend['spend']))
    
    conn.close()
    
    # Compute CAC and ROAS for each row in attribution results
    model_records = []
    for idx, row in attr_df.iterrows():
        channel = row['channel']
        model = row['model']
        convs = row['conversions']
        rev = row['revenue']
        
        spend = channel_spend.get(channel, 0.0)
        
        # Calculate ROAS
        roas = round(rev / spend, 2) if spend > 0 else 0.0
        # For non-paid channels, set ROAS to infinity/0 depending on how we want to show it.
        # Direct & Organic Search have 0 direct spend
        
        # Calculate CAC
        cac = round(spend / convs, 2) if convs > 0 else 0.0
        
        model_records.append({
            'channel': channel,
            'model': model,
            'conversions': convs,
            'revenue': rev,
            'spend': spend,
            'roas': roas,
            'cac': cac
        })
        
    results['attribution_summary'] = model_records
    
    # Save results to JSON and JS for dashboard (to avoid local CORS issues)
    os.makedirs(os.path.dirname(output_json_path), exist_ok=True)
    with open(output_json_path, 'w') as f:
        json.dump(results, f, indent=4)
        
    js_path = os.path.join(os.path.dirname(output_json_path), "data.js")
    with open(js_path, 'w') as f:
        f.write(f"window.marketingData = {json.dumps(results, indent=4)};")
        
    print(f"Analysis complete! Results written to {output_json_path} and {js_path}")

if __name__ == "__main__":
    execute_queries_and_attribution()
