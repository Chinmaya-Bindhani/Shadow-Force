from .neo4j_db import db

def get_all_nodes_and_edges(limit=100):
    
#Fetches a limited set of the entire network to display the overall structure.
    
    query = """
    MATCH (p:Person)-[o:OWNS]->(a:Account)
    OPTIONAL MATCH (a)-[t:TRANSFERRED_TO]->(target:Account)
    RETURN p.name AS person_name, 
           a.account_id AS account_id, 
           t.amount AS amount, 
           t.date AS date, 
           target.account_id AS target_account_id
    LIMIT $limit
    """
    return db.execute_query(query, {"limit": limit})


def detect_fraud_rings():
    
    #The 'Awkward SQL' query: Detects cyclic money flows (A -> B -> C -> A). Finds exactly a 4-step money laundering cycle.
    
    query = """
    MATCH (a:Account)-[r1:TRANSFERRED_TO]->(b:Account)
         -[r2:TRANSFERRED_TO]->(c:Account)
         -[r3:TRANSFERRED_TO]->(d:Account)
         -[r4:TRANSFERRED_TO]->(a:Account)
    
    // Ensure we only return unique cycles (preventing A-B-C-D vs B-C-D-A duplicates)
    WHERE id(a) < id(b) AND id(a) < id(c) AND id(a) < id(d)
    
    RETURN 
        [a.account_id, b.account_id, c.account_id, d.account_id] AS account_chain,
        [r1.amount, r2.amount, r3.amount, r4.amount] AS transfer_amounts,
        4 AS cycle_length
    LIMIT 20
    """
    return db.execute_query(query, {})
