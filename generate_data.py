import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

# Configuration
NUM_ACCOUNTS = 2000
NUM_MULE_RINGS = 5
TOTAL_TRANSACTIONS_TARGET = 18000
START_TIME = datetime(2024, 1, 1, 0, 0, 0)
CHANNELS = ['APP', 'WEB', 'UPI', 'ATM']

def generate_dataset():
    # 1. Create Accounts
    accounts = []
    for i in range(NUM_ACCOUNTS):
        accounts.append({
            'account_id': f'ACC_{1000 + i}',
            'is_mule': 0,
            'device_id': f'DEV_{random.randint(10000, 99999)}',
            'ip_address': f'192.168.{random.randint(1, 255)}.{random.randint(1, 255)}',
            'phone': f'+91{random.randint(7000000000, 9999999999)}'
        })
    
    acc_df = pd.DataFrame(accounts)
    
    # 2. Define Mule Rings
    mule_account_ids = []
    for r in range(NUM_MULE_RINGS):
        ring_size = random.randint(6, 8)
        ring_indices = random.sample(range(NUM_ACCOUNTS), ring_size)
        
        shared_dev = f'MULE_DEV_{r}'
        shared_ip = f'10.0.0.{10 + r}'
        
        for idx in ring_indices:
            acc_df.at[idx, 'is_mule'] = 1
            acc_df.at[idx, 'device_id'] = shared_dev
            acc_df.at[idx, 'ip_address'] = shared_ip
            mule_account_ids.append((acc_df.at[idx, 'account_id'], r))

    transactions = []

    # 3. Simulate Normal Behavior
    for _ in range(TOTAL_TRANSACTIONS_TARGET - 1000):
        acc = acc_df.sample(1).iloc[0]
        channel = random.choice(CHANNELS)
        t_type = 'transfer' if channel != 'ATM' else 'withdrawal'
        
        # Realistic amounts: UPI is small, WEB/APP slightly larger
        amt = random.uniform(10, 500) if channel == 'UPI' else random.uniform(1000, 5000)
        
        ts = START_TIME + timedelta(seconds=random.randint(0, 172800)) # 48 hours
        
        transactions.append({
            'transaction_id': f'TXN_{len(transactions)}',
            'timestamp': ts.isoformat(),
            'from_account': acc['account_id'],
            'to_account': acc_df.sample(1).iloc[0]['account_id'] if t_type == 'transfer' else None,
            'amount': round(amt, 2),
            'channel': channel,
            'device_id': acc['device_id'],
            'ip_address': acc['ip_address'],
            'atm_id': f'ATM_{random.randint(1, 50)}' if channel == 'ATM' else None,
            'phone_number': acc['phone'],
            'transaction_type': t_type,
            'is_mule_account': acc['is_mule']
        })

    # 4. Inject Mule Ring Transactions (High Velocity)
    for ring_id in range(NUM_MULE_RINGS):
        ring_accs = [a for a, r in mule_account_ids if r == ring_id]
        
        # Large Initial Credit
        base_ts = START_TIME + timedelta(hours=random.randint(1, 40))
        initial_amt = random.randint(40000, 80000)
        
        # Fund movement across the ring
        current_ts = base_ts
        for i in range(len(ring_accs)):
            from_acc_id = ring_accs[i]
            # Circular logic: last account sends back to first or withdraws
            to_acc_id = ring_accs[(i + 1) % len(ring_accs)]
            
            # Time hop: < 60 seconds
            current_ts += timedelta(seconds=random.randint(15, 55))
            
            acc_data = acc_df[acc_df['account_id'] == from_acc_id].iloc[0]
            
            transactions.append({
                'transaction_id': f'MULE_TXN_{ring_id}_{i}',
                'timestamp': current_ts.isoformat(),
                'from_account': from_acc_id,
                'to_account': to_acc_id,
                'amount': initial_amt - (i * 10), # Slight decay for realism
                'channel': 'APP',
                'device_id': acc_data['device_id'],
                'ip_address': acc_data['ip_address'],
                'atm_id': None,
                'phone_number': acc_data['phone'],
                'transaction_type': 'transfer',
                'is_mule_account': 1
            })

    df = pd.DataFrame(transactions)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df.sort_values('timestamp')

# Execute and Save
dataset = generate_dataset()
dataset.to_csv('financial_transactions_mule_test.csv', index=False)

print(f"Generated {len(dataset)} transactions.")
print(f"Mule transactions injected: {dataset[dataset['transaction_id'].str.contains('MULE')].shape[0]}")