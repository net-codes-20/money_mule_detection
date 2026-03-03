import pandas as pd
import networkx as nx
df=pd.read_csv("financial_transactions_mule_text.csv")
df['timestamp']=pd.to_datetime(df['timestamp'])
#directed money-flow graph
G = nx.from_pandas_edgelist(
    df[df['transaction_type'] == 'transfer'],
    source='from_account',
    target='to_account',
    edge_attr=['amount', 'timestamp', 'device_id', 'ip_address'],
    create_using=nx.DiGraph()
) 
print("Number of nodes:", G.number_of_nodes())
print("Number of edges:", G.number_of_edges())
components = list(nx.strongly_connected_components(G))
large_components = [c for c in components if len(c) > 5]

print("Large strongly connected components:", len(large_components))
degree_centrality = nx.degree_centrality(G)
betweenness = nx.betweenness_centrality(G)
features = pd.DataFrame({
    "account": list(degree_centrality.keys()),
    "degree_centrality": list(degree_centrality.values()),
    "betweenness": [betweenness[n] for n in degree_centrality.keys()]
})
from datetime import timedelta

suspicious_chains = []

for u, v, data in G.edges(data=True):
    for _, w, data2 in G.edges(v, data=True):
        if abs((pd.to_datetime(data2["timestamp"]) - 
                pd.to_datetime(data["timestamp"])).total_seconds()) <= 60:
            suspicious_chains.append((u, v, w))

print("Detected fast chains:", len(suspicious_chains))
risk_scores = {}

for node in G.nodes():
    score = 0
    
    if degree_centrality.get(node, 0) > 0.01:
        score += 1
        
    if betweenness.get(node, 0) > 0.01:
        score += 1
        
    if any(node in chain for chain in suspicious_chains):
        score += 2
        
    risk_scores[node] = score
    mule_accounts = df[df['is_mule_account'] == 1]['from_account'].unique()

detected_high_risk = [k for k,v in risk_scores.items() if v >= 2]

print("Actual mule accounts:", len(mule_accounts))
print("Detected high risk accounts:", len(detected_high_risk))