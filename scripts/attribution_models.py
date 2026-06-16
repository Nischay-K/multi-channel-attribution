import os
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime

def load_journeys(db_path):
    """Loads converted and non-converted journeys from the database."""
    conn = sqlite3.connect(db_path)
    
    # 1. Load touchpoints
    query = """
        SELECT cookie_id, customer_id, timestamp, channel, event_type, revenue 
        FROM touchpoints 
        ORDER BY cookie_id, timestamp
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    # Group by cookie_id to extract pathways
    grouped = df.groupby('cookie_id')
    
    converted_journeys = []
    non_converted_journeys = []
    
    for cookie_id, group in grouped:
        group = group.sort_values('timestamp')
        events = group.to_dict('records')
        
        # Check if journey converted
        conversions = [e for e in events if e['event_type'] == 'conversion']
        
        if conversions:
            # Converted journey
            conv_event = conversions[0]
            revenue = conv_event['revenue']
            
            # Get touchpoints before conversion (excluding the conversion row itself, or using its campaign channel)
            # Standard: touchpoints are clicks/visits prior to conversion
            tps = [e for e in events if e['event_type'] != 'conversion']
            
            # If no touchpoints prior to conversion (edge case), use the conversion channel itself
            if not tps:
                tps = [conv_event]
                
            converted_journeys.append({
                'cookie_id': cookie_id,
                'path': [t['channel'] for t in tps],
                'timestamps': [datetime.strptime(t['timestamp'], '%Y-%m-%d %H:%M:%S') for t in tps],
                'revenue': revenue,
                'conv_timestamp': datetime.strptime(conv_event['timestamp'], '%Y-%m-%d %H:%M:%S')
            })
        else:
            # Non-converted journey
            non_converted_journeys.append({
                'cookie_id': cookie_id,
                'path': [e['channel'] for e in events],
                'timestamps': [datetime.strptime(e['timestamp'], '%Y-%m-%d %H:%M:%S') for e in events]
            })
            
    return converted_journeys, non_converted_journeys

def run_heuristic_models(converted_journeys):
    """Calculates First-Touch, Last-Touch, Linear, Time-Decay, and U-Shaped models."""
    channels = sorted(list(set(tp for j in converted_journeys for tp in j['path'])))
    
    results = {c: {
        'First Touch': {'conversions': 0.0, 'revenue': 0.0},
        'Last Touch': {'conversions': 0.0, 'revenue': 0.0},
        'Linear': {'conversions': 0.0, 'revenue': 0.0},
        'Time Decay': {'conversions': 0.0, 'revenue': 0.0},
        'U-Shaped': {'conversions': 0.0, 'revenue': 0.0}
    } for c in channels}
    
    for journey in converted_journeys:
        path = journey['path']
        timestamps = journey['timestamps']
        conv_time = journey['conv_timestamp']
        rev = journey['revenue']
        n = len(path)
        
        # --- First Touch ---
        ft_chan = path[0]
        results[ft_chan]['First Touch']['conversions'] += 1.0
        results[ft_chan]['First Touch']['revenue'] += rev
        
        # --- Last Touch ---
        lt_chan = path[-1]
        results[lt_chan]['Last Touch']['conversions'] += 1.0
        results[lt_chan]['Last Touch']['revenue'] += rev
        
        # --- Linear ---
        for chan in path:
            results[chan]['Linear']['conversions'] += 1.0 / n
            results[chan]['Linear']['revenue'] += rev / n
            
        # --- Time Decay (7-day half-life) ---
        # Weight = 2^(-t / 7) where t is days from touchpoint to conversion
        raw_weights = []
        for ts in timestamps:
            days_diff = (conv_time - ts).total_seconds() / (24 * 3600)
            # Ensure days_diff is non-negative
            days_diff = max(0, days_diff)
            raw_weights.append(2.0 ** (-days_diff / 7.0))
            
        sum_weights = sum(raw_weights)
        norm_weights = [w / sum_weights for w in raw_weights] if sum_weights > 0 else [1.0 / n] * n
        
        for chan, w in zip(path, norm_weights):
            results[chan]['Time Decay']['conversions'] += w
            results[chan]['Time Decay']['revenue'] += w * rev
            
        # --- U-Shaped (40% first, 40% last, 20% middle) ---
        if n == 1:
            u_weights = [1.0]
        elif n == 2:
            u_weights = [0.5, 0.5]
        else:
            u_weights = [0.0] * n
            u_weights[0] = 0.4
            u_weights[-1] = 0.4
            mid_val = 0.2 / (n - 2)
            for j in range(1, n - 1):
                u_weights[j] = mid_val
                
        for chan, w in zip(path, u_weights):
            results[chan]['U-Shaped']['conversions'] += w
            results[chan]['U-Shaped']['revenue'] += w * rev
            
    # Format as DataFrame
    records = []
    for chan in channels:
        for model in ['First Touch', 'Last Touch', 'Linear', 'Time Decay', 'U-Shaped']:
            records.append({
                'channel': chan,
                'model': model,
                'conversions': round(results[chan][model]['conversions'], 2),
                'revenue': round(results[chan][model]['revenue'], 2)
            })
            
    return pd.DataFrame(records)

def collapse_path(path):
    """Collapses consecutive identical elements in a path (e.g. A -> A -> B becomes A -> B)."""
    collapsed = []
    for item in path:
        if not collapsed or collapsed[-1] != item:
            collapsed.append(item)
    return collapsed

def run_markov_model(converted_journeys, non_converted_journeys):
    """Calculates data-driven attribution weights using a Markov Chain model."""
    
    # 1. Identify all unique channels
    all_channels = set()
    for j in converted_journeys:
        all_channels.update(j['path'])
    for j in non_converted_journeys:
        all_channels.update(j['path'])
        
    channels = sorted(list(all_channels))
    
    # States: 'Start', channels, 'Conversion', 'Null'
    states = ['Start'] + channels + ['Conversion', 'Null']
    state_to_idx = {state: idx for idx, state in enumerate(states)}
    idx_to_state = {idx: state for idx, state in enumerate(states)}
    num_states = len(states)
    
    # 2. Count transitions
    transition_counts = np.zeros((num_states, num_states))
    
    # Help count helper function
    def add_journey_transitions(path, ended_in_conversion):
        # Collapse consecutive duplicate channels
        path = collapse_path(path)
        if not path:
            return
            
        # Start -> first channel
        transition_counts[state_to_idx['Start'], state_to_idx[path[0]]] += 1
        
        # Channel -> Channel transitions
        for i in range(len(path) - 1):
            from_idx = state_to_idx[path[i]]
            to_idx = state_to_idx[path[i+1]]
            transition_counts[from_idx, to_idx] += 1
            
        # Last channel -> End state
        last_idx = state_to_idx[path[-1]]
        if ended_in_conversion:
            transition_counts[last_idx, state_to_idx['Conversion']] += 1
        else:
            transition_counts[last_idx, state_to_idx['Null']] += 1
            
    # Add all journeys
    for j in converted_journeys:
        add_journey_transitions(j['path'], ended_in_conversion=True)
    for j in non_converted_journeys:
        add_journey_transitions(j['path'], ended_in_conversion=False)
        
    # Absorbing states have no outbound transitions to other states, transition to self 100%
    transition_counts[state_to_idx['Conversion'], state_to_idx['Conversion']] = 1
    transition_counts[state_to_idx['Null'], state_to_idx['Null']] = 1
    
    # 3. Compute base transition matrix P
    P = np.zeros((num_states, num_states))
    for i in range(num_states):
        row_sum = transition_counts[i].sum()
        if row_sum > 0:
            P[i] = transition_counts[i] / row_sum
        else:
            # If a state has no outward paths, it transitions to Null (fallback)
            P[i, state_to_idx['Null']] = 1.0
            
    def calculate_conversion_probability(transition_matrix):
        """Solves the absorbing Markov Chain system to find the probability of conversion from Start."""
        # Split into Q (transient-to-transient) and R (transient-to-absorbing)
        # Transient states are: Start (0) + Channels (1 to num_channels)
        # Absorbing states are: Conversion (num_states - 2) and Null (num_states - 1)
        
        trans_indices = list(range(num_states - 2)) # Transient
        absorb_indices = [state_to_idx['Conversion'], state_to_idx['Null']] # Absorbing
        
        Q = transition_matrix[np.ix_(trans_indices, trans_indices)]
        R = transition_matrix[np.ix_(trans_indices, absorb_indices)]
        
        # Fundamental matrix: N = (I - Q)^-1
        I = np.eye(len(trans_indices))
        try:
            N = np.linalg.inv(I - Q)
        except np.linalg.LinAlgError:
            # If Q is not invertible (e.g. no paths), return 0
            return 0.0
            
        # Absorption probabilities B = N * R
        B = np.dot(N, R)
        
        # B[0, 0] is the probability of moving from Start (index 0) to Conversion (index 0 of absorption list)
        return B[0, 0]
        
    # Base conversion probability
    base_conv_prob = calculate_conversion_probability(P)
    print(f"Base Conversion Probability: {base_conv_prob:.4f}")
    
    # 4. Calculate Removal Effect for each channel
    removal_effects = {}
    for chan in channels:
        chan_idx = state_to_idx[chan]
        
        # Copy the base matrix and modify it to remove 'chan'
        # To remove a channel, we make all incoming transitions to it go to Null instead
        # Or make it absorb immediately to Null (i.e. if you enter 'chan', you fail/go to Null)
        P_removed = P.copy()
        P_removed[chan_idx, :] = 0.0
        P_removed[chan_idx, state_to_idx['Null']] = 1.0
        
        removed_conv_prob = calculate_conversion_probability(P_removed)
        
        # Removal Effect = (Base Prob - Removed Prob) / Base Prob
        re = (base_conv_prob - removed_conv_prob) / base_conv_prob if base_conv_prob > 0 else 0
        removal_effects[chan] = max(0.0, re)  # Prevent negative removal effects due to numerical precision
        print(f"Removal Effect for {chan}: {removal_effects[chan]:.4f}")
        
    # 5. Compute attribution weights
    total_re = sum(removal_effects.values())
    markov_weights = {}
    for chan in channels:
        markov_weights[chan] = (removal_effects[chan] / total_re) if total_re > 0 else (1.0 / len(channels))
        
    # Apply weights to total conversions and revenue
    total_conversions = len(converted_journeys)
    total_revenue = sum(j['revenue'] for j in converted_journeys)
    
    records = []
    for chan in channels:
        records.append({
            'channel': chan,
            'model': 'Markov Chain',
            'conversions': round(total_conversions * markov_weights[chan], 2),
            'revenue': round(total_revenue * markov_weights[chan], 2)
        })
        
    return pd.DataFrame(records)

def calculate_attribution(db_path):
    """Runs all attribution models and aggregates them into a single dataframe."""
    print("Loading user journeys...")
    converted, non_converted = load_journeys(db_path)
    print(f"Loaded {len(converted)} converted journeys and {len(non_converted)} non-converted journeys.")
    
    print("Running heuristic models...")
    heuristics_df = run_heuristic_models(converted)
    
    print("Running Markov Chain model...")
    markov_df = run_markov_model(converted, non_converted)
    
    # Combine results
    combined_df = pd.concat([heuristics_df, markov_df], ignore_index=True)
    return combined_df

if __name__ == "__main__":
    base_dir = r"C:\Users\nisch\.gemini\antigravity\scratch\marketing_analytics"
    db = os.path.join(base_dir, "data", "marketing_analytics.db")
    df = calculate_attribution(db)
    print("\nSample of Attribution Results:")
    print(df.head(10))
