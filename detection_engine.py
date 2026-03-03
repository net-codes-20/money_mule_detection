import pandas as pd
import networkx as nx
from datetime import timedelta

# =========================
# 1. LOAD DATA
# =========================

print("Loading transaction data...")

df = pd.read_csv("financial_transactions_mule_test.csv")

# Ensure timestamp column is datetime
df['timestamp'] = pd.to_datetime(df['timestamp'])

print("Total transactions:", len(df))


# =========================
# 2. BUILD ENTITY GRAPH
# =========================

print("Building transaction graph...")

G = nx.DiGraph()

for _, row in df.iterrows():
    G.add_edge(
    row['from_account'],
    row['to_account'],
    amount=row['amount'],
    timestamp=row['timestamp']
)

print("Number of nodes:", G.number_of_nodes())
print("Number of edges:", G.number_of_edges())


# =========================
# 3. STRONGLY CONNECTED COMPONENTS
# =========================

scc = list(nx.strongly_connected_components(G))
large_scc = [c for c in scc if len(c) > 10]

print("Large strongly connected components:", len(large_scc))


# =========================
# 4. HIGH-VELOCITY PASS-THROUGH DETECTION
# =========================

print("Running high-velocity detection...")
print("Running high-velocity detection...")

df = df.sort_values(by='timestamp')
time_threshold = timedelta(minutes=5)

# Pre-group for speed
incoming_grouped = df.groupby('to_account')
outgoing_grouped = df.groupby('from_account')

fast_pass_through = {}

for account in incoming_grouped.groups.keys():

    incoming = incoming_grouped.get_group(account)

    if account in outgoing_grouped.groups:
        outgoing = outgoing_grouped.get_group(account)
    else:
        continue

    count = 0

    for _, in_txn in incoming.iterrows():

        possible_out = outgoing[
            (outgoing['timestamp'] > in_txn['timestamp']) &
            (outgoing['timestamp'] <= in_txn['timestamp'] + time_threshold)
        ]

        if not possible_out.empty:
            count += 1

    if count > 2:
        fast_pass_through[account] = count

print("High velocity accounts detected:", len(fast_pass_through))

# =========================
# 5. RISK SCORING
# =========================

print("Calculating risk scores...")

risk_scores = {}

for node in G.nodes():
    in_deg = G.in_degree(node)
    out_deg = G.out_degree(node)

    score = 0

    # Fast pass-through behavior
    if node in fast_pass_through:
        score += 3

    # High connectivity
    if in_deg > 10 and out_deg > 10:
        score += 2

    # High inbound only (possible funnel)
    if in_deg > 20:
        score += 1

    if score >= 3:
        risk_scores[node] = score

print("High risk mule accounts detected:", len(risk_scores))


# =========================
# 6. MULE RING DETECTION
# =========================

print("Detecting mule rings...")

suspicious_clusters = []

for component in scc:
    risky_members = [acc for acc in component if acc in risk_scores]

    if len(risky_members) > 2:
        suspicious_clusters.append(component)

print("Suspicious mule rings detected:", len(suspicious_clusters))


# =========================
# 7. PRINT TOP SUSPICIOUS ACCOUNTS
# =========================

print("\nTop Suspicious Accounts:")
sorted_risk = sorted(risk_scores.items(), key=lambda x: x[1], reverse=True)

for acc, score in sorted_risk[:10]:
    print("Account:", acc, "| Risk Score:", score)

print("\nDetection engine finished.")