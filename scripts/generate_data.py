import os
import sqlite3
import random
from datetime import datetime, timedelta

def create_db_and_tables(db_path, schema_path):
    """Creates the SQLite database and initializes tables from schema.sql."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
        
    cursor.executescript(schema_sql)
    conn.commit()
    conn.close()
    print("Database tables created successfully.")

def generate_synthetic_data(db_path):
    """Generates realistic marketing campaign and user journey data."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    random.seed(42)  # For reproducibility
    
    start_date_range = datetime(2026, 3, 18)
    end_date_range = datetime(2026, 6, 16)
    
    # 1. Define Campaigns and Channels
    # (campaign_id, name, channel, spend, impressions, clicks, start, end)
    campaigns_data = [
        # Paid Search (Google Ads)
        (101, 'Search_Brand_Keywords', 'Paid Search', 15000.0, 150000, 6000, '2026-03-18', '2026-06-16'),
        (102, 'Search_Generic_Keywords', 'Paid Search', 35000.0, 700000, 14000, '2026-03-18', '2026-06-16'),
        # Paid Social (Facebook/Instagram Ads)
        (201, 'Social_Lookalike_Prospecting', 'Paid Social', 25000.0, 1250000, 25000, '2026-03-18', '2026-06-16'),
        (202, 'Social_Retargeting_Promo', 'Paid Social', 15000.0, 625000, 15000, '2026-03-18', '2026-06-16'),
        # Email Marketing (Klaviyo/Mailchimp)
        (301, 'Email_Welcome_Series', 'Email', 500.0, 50000, 10000, '2026-03-18', '2026-06-16'),
        (302, 'Email_Monthly_Newsletter', 'Email', 1000.0, 100000, 12000, '2026-03-18', '2026-06-16'),
        (303, 'Email_Cart_Abandonment', 'Email', 300.0, 20000, 5000, '2026-03-18', '2026-06-16'),
        # Referral
        (401, 'Referral_Influencer_Collab', 'Referral', 8500.0, 100000, 4250, '2026-04-01', '2026-06-16'),
        # Organic Search (SEO) - Zero direct ad spend
        (501, 'SEO_Organic_Traffic', 'Organic Search', 0.0, 1000000, 30000, '2026-03-18', '2026-06-16'),
        # Direct Traffic - Zero spend
        (601, 'Direct_Brand_Traffic', 'Direct', 0.0, 500000, 20000, '2026-03-18', '2026-06-16')
    ]
    
    cursor.executemany("""
        INSERT OR REPLACE INTO campaigns (campaign_id, campaign_name, channel, spend, impressions, clicks, start_date, end_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, campaigns_data)
    
    print(f"Inserted {len(campaigns_data)} campaigns.")
    
    campaign_by_id = {c[0]: {'name': c[1], 'channel': c[2]} for c in campaigns_data}
    
    # 2. Generate Journeys (Converted and Non-Converted)
    # Total unique cookies: 15,000
    # Converted cookies: ~2,500
    # Non-converted cookies: ~12,500
    
    # Pre-define some journey pathways to represent user behavior realistically.
    # We will draw from these pathways randomly.
    
    # Converted pathways: (sequence of (campaign_id, days_offset))
    # Days offset indicates how many days prior to conversion the touchpoint happened
    converted_path_types = [
        # Organic only
        [(501, 0)],
        # Brand search only
        [(101, 0)],
        # Social prospecting -> Organic -> Convert
        [(201, 5), (501, 0)],
        # Search Generic -> Social Retargeting -> Convert
        [(102, 10), (202, 2)],
        # Social prospecting -> Organic -> Email Welcome -> Convert
        [(201, 8), (501, 3), (301, 0)],
        # Search Generic -> Organic -> Email Newsletter -> Search Brand -> Convert
        [(102, 14), (501, 10), (302, 4), (101, 0)],
        # Referral -> Social Retargeting -> Convert
        [(401, 6), (202, 1)],
        # Direct brand traffic only
        [(601, 0)],
        # Social prospecting -> Email Cart Abandonment -> Convert
        [(201, 3), (303, 0)],
        # Search Generic -> Search Brand -> Convert
        [(102, 4), (101, 0)]
    ]
    
    # Weights for converted path types
    converted_path_weights = [0.15, 0.20, 0.15, 0.12, 0.08, 0.12, 0.05, 0.05, 0.05, 0.03]
    
    # Non-converted pathways (leads to bounce or no conversion)
    non_converted_path_types = [
        [(201, 0)], # Social prospecting only
        [(102, 0)], # Search generic only
        [(501, 0)], # Organic visit only
        [(401, 0)], # Referral only
        [(601, 0)], # Direct bounce
        [(201, 4), (201, 0)], # Multiple social impressions/clicks
        [(102, 5), (202, 0)], # Search generic then social retargeting but no conversion
        [(501, 7), (302, 0)], # Organic then newsletter but no conversion
        [(201, 10), (102, 2)] # Social prospecting then Search generic but no conversion
    ]
    non_converted_path_weights = [0.30, 0.25, 0.15, 0.05, 0.10, 0.05, 0.04, 0.03, 0.03]
    
    customer_id_seq = 10001
    
    touchpoints_to_insert = []
    customers_to_insert = []
    
    # A. Generate Converted Journeys (~2,500)
    num_conversions = 2500
    for i in range(num_conversions):
        cookie_id = f"ck_{100000 + i}"
        customer_id = customer_id_seq
        customer_id_seq += 1
        
        # Determine conversion date
        days_from_start = random.randint(15, 89) # Let conversion happen between day 15 and 90
        conv_date = start_date_range + timedelta(days=days_from_start)
        
        # Choose a path type
        path = random.choices(converted_path_types, weights=converted_path_weights, k=1)[0]
        
        # Create touchpoints leading to conversion
        first_channel = None
        for step_idx, (camp_id, days_offset) in enumerate(path):
            tp_date = conv_date - timedelta(days=days_offset)
            # Add a random hour/minute to make it realistic
            tp_time = tp_date + timedelta(hours=random.randint(8, 20), minutes=random.randint(0, 59))
            tp_str = tp_time.strftime('%Y-%m-%d %H:%M:%S')
            
            camp = campaign_by_id[camp_id]
            channel = camp['channel']
            
            if step_idx == 0:
                first_channel = channel
            
            # Event type: click or visit (impression if social)
            event_type = 'click'
            if channel in ['Organic Search', 'Direct']:
                event_type = 'visit'
            
            touchpoints_to_insert.append((
                cookie_id,
                customer_id,
                tp_str,
                channel,
                camp_id,
                event_type,
                0.0
            ))
            
        # Add the conversion touchpoint
        conv_time = conv_date + timedelta(hours=21, minutes=random.randint(0, 59)) # Conversions at night
        conv_str = conv_time.strftime('%Y-%m-%d %H:%M:%S')
        
        # Final touchpoint campaign
        final_camp_id = path[-1][0]
        final_camp = campaign_by_id[final_camp_id]
        
        # Generate revenue (LTV is generated based on segment)
        segment = random.choices(['Low-Value', 'Mid-Value', 'High-Value'], weights=[0.60, 0.30, 0.10], k=1)[0]
        if segment == 'High-Value':
            revenue = round(random.uniform(250.0, 600.0), 2)
            ltv = round(revenue * random.uniform(2.0, 3.5), 2)
        elif segment == 'Mid-Value':
            revenue = round(random.uniform(90.0, 249.0), 2)
            ltv = round(revenue * random.uniform(1.5, 2.5), 2)
        else:
            revenue = round(random.uniform(25.0, 89.0), 2)
            ltv = round(revenue * random.uniform(1.1, 1.8), 2)
            
        # Insert conversion touchpoint
        touchpoints_to_insert.append((
            cookie_id,
            customer_id,
            conv_str,
            final_camp['channel'],
            final_camp_id,
            'conversion',
            revenue
        ))
        
        # Insert customer profile
        cohort = conv_date.strftime('%Y-%m (Cohort)')
        customers_to_insert.append((
            customer_id,
            conv_date.strftime('%Y-%m-%d'),
            cohort,
            segment,
            first_channel,
            ltv
        ))
        
    # B. Generate Non-Converted Journeys (~12,500)
    num_non_conversions = 12500
    for i in range(num_non_conversions):
        cookie_id = f"ck_{200000 + i}"
        
        # Touchpoints dates
        days_from_start = random.randint(0, 89)
        base_date = start_date_range + timedelta(days=days_from_start)
        
        path = random.choices(non_converted_path_types, weights=non_converted_path_weights, k=1)[0]
        
        for camp_id, days_offset in path:
            tp_date = base_date + timedelta(days=days_offset)
            tp_time = tp_date + timedelta(hours=random.randint(8, 20), minutes=random.randint(0, 59))
            tp_str = tp_time.strftime('%Y-%m-%d %H:%M:%S')
            
            camp = campaign_by_id[camp_id]
            channel = camp['channel']
            
            event_type = 'click'
            if channel in ['Organic Search', 'Direct']:
                event_type = 'visit'
                
            touchpoints_to_insert.append((
                cookie_id,
                None,  # No customer ID since they did not convert
                tp_str,
                channel,
                camp_id,
                event_type,
                0.0
            ))
            
    # Write to Database
    cursor.executemany("""
        INSERT INTO touchpoints (cookie_id, customer_id, timestamp, channel, campaign_id, event_type, revenue)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, touchpoints_to_insert)
    
    cursor.executemany("""
        INSERT INTO customers (customer_id, signup_date, cohort, customer_segment, first_touch_channel, ltv)
        VALUES (?, ?, ?, ?, ?, ?)
    """, customers_to_insert)
    
    conn.commit()
    conn.close()
    
    print(f"Generated and inserted {len(touchpoints_to_insert)} touchpoints.")
    print(f"Generated and inserted {len(customers_to_insert)} customers.")

if __name__ == "__main__":
    base_dir = r"C:\Users\nisch\.gemini\antigravity\scratch\marketing_analytics"
    db = os.path.join(base_dir, "data", "marketing_analytics.db")
    schema = os.path.join(base_dir, "sql", "schema.sql")
    
    print("Initializing Database...")
    create_db_and_tables(db, schema)
    
    print("Generating Synthetic Data...")
    generate_synthetic_data(db)
    print("Done!")
