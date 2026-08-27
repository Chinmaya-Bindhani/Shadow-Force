# ShadowTrace: Anti-Money Laundering (AML) Graph Application

This application is an investigation tool backed by **CognoDB (Neo4j)**, designed to detect complex money laundering schemes, specifically "fraud rings" or cyclic money flows.

## Why a Graph Database?
Relational databases (SQL) are highly optimized for tabular data and aggregate operations, but they struggle heavily with deep connections and cycle detection. In a relational database, finding a circular transaction (e.g., Account A sends money to B, who sends to C, who sends back to A) requires computationally expensive `Recursive CTEs` that become prohibitively slow as the dataset scales.

A graph database is built around the mathematical concept of nodes and relationships. Cycle detection and deep path traversals are first-class citizens. What takes complex, unreadable SQL that grinds the server to a halt can be executed in a Graph DB with a single, highly readable Cypher query:
`MATCH (a)-[*3..5]->(a) RETURN a`

## Data Model

- **Nodes:**
  - `Person` (Properties: `name`, `id`, `is_suspect`)
  - `Account` (Properties: `account_id`)
- **Relationships:**
  - `(Person)-[:OWNS]->(Account)`
  - `(Account)-[:TRANSFERRED_TO]->(Account)` (Properties: `amount`, `date`, `tx_id`)

## Engineering & Architecture

1. **Tech Stack:**
   - Backend: Python / Django
   - Database: CognoDB (Neo4j Python driver)
   - Frontend: Vanilla HTML/CSS/JS + `vis-network.js` for graph rendering via CDN.
2. **Graceful Degradation:** The database connection in `investigator/neo4j_db.py` uses `try/except` blocks. If the database is unreachable, it logs the error and gracefully degrades the UI, showing a user-friendly error overlay instead of crashing the server.
3. **Security:** Credentials are loaded via environment variables using `python-dotenv`. All Cypher queries in `queries.py` are fully parameterized to prevent injection attacks.

## Setup Instructions

1. **Prerequisites:**
   Ensure you have Python 3 installed.
2. **Clone / Extract Project** and open the terminal in the `fraud_detector` folder.
3. **Configure the Database:**
   - Go to CognoDB Cloud and create a free (c0) instance.
   - Copy the provided connection details.
   - Open the `.env` file in the root of the project.
   - Replace `<YOUR_INSTANCE_ID>` and `<YOUR_PASSWORD>` with your real CognoDB credentials.

4. **Install Dependencies:**
   ```bash
   python -m venv venv
   # Windows:
   .\venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   
   pip install django neo4j python-dotenv faker
   ```

5. **Seed the Database:**
   We have included a mock data generator that creates a realistic financial network, injecting a hidden 4-step money laundering ring for the app to detect.
   ```bash
   python seed.py
   ```

6. **Run the Application:**
   ```bash
   python manage.py runserver
   ```
   Navigate to `http://127.0.0.1:8000` in your browser.

## The Cypher Queries Explained

The main Cypher queries are located in `investigator/queries.py`. 

**1. Normal Graph Traversal:**
```cypher
MATCH (p:Person)-[o:OWNS]->(a:Account)
OPTIONAL MATCH (a)-[t:TRANSFERRED_TO]->(target:Account)
RETURN p, a, t, target
```
This fetches a limited snapshot of the network by joining Person nodes to their Accounts, and optionally expanding to outbound transactions.

**2. The Fraud Ring Detector (The "Awkward SQL" query):**
```cypher
MATCH path = (start:Account)-[rels:TRANSFERRED_TO*3..5]->(start)
WITH path, [r IN rels | r.amount] AS amounts, [r IN rels | startNode(r).account_id] AS nodes
RETURN nodes AS account_chain, amounts AS transfer_amounts, length(path) AS cycle_length
```
This query looks for a path starting at *any* account, traversing outgoing `TRANSFERRED_TO` relationships between 3 to 5 hops deep, and importantly, returning *only* if the path loops back and lands on the exact same `start` account. It then extracts the specific nodes and transaction amounts involved in the ring.
