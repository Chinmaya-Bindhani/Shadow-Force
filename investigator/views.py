from django.shortcuts import render
from django.http import JsonResponse
from . import queries

def index(request):
    """
    Renders the main frontend dashboard.
    """
    return render(request, 'investigator/index.html')

def api_network(request):
    """
    Returns a sample of the network to visualize the graph.
    """
    result = queries.get_all_nodes_and_edges(limit=100)
    
    if "error" in result:
        return JsonResponse(result, status=503)
        
    # Format data for vis-network consumption
    nodes_dict = {}
    edges = []
    
    for row in result.get("data", []):
        # Add person node
        p_id = f"p_{row['person_name']}"
        nodes_dict[p_id] = {"id": p_id, "label": row["person_name"], "group": "person"}
        
        # Add account node
        a_id = f"a_{row['account_id']}"
        nodes_dict[a_id] = {"id": a_id, "label": row["account_id"], "group": "account"}
        
        # Add OWNS edge
        edges.append({"from": p_id, "to": a_id, "label": "OWNS"})
        
        # If there's a transaction, add target node and edge
        if row.get("target_account_id"):
            t_id = f"a_{row['target_account_id']}"
            nodes_dict[t_id] = {"id": t_id, "label": row["target_account_id"], "group": "account"}
            
            edges.append({
                "from": a_id, 
                "to": t_id, 
                "label": f"${row['amount']}",
                "title": f"Transferred on {row['date']}"
            })
            
    # Deduplicate edges (simple dict-based approach)
    unique_edges = {f"{e['from']}-{e['to']}-{e['label']}": e for e in edges}.values()

    return JsonResponse({
        "nodes": list(nodes_dict.values()),
        "edges": list(unique_edges)
    })

def api_fraud_rings(request):
    """
    Returns detected circular transactions (Fraud Rings).
    """
    result = queries.detect_fraud_rings()
    
    if "error" in result:
        return JsonResponse(result, status=503)
        
    return JsonResponse({"data": result.get("data", [])})
