import os
from faker import Faker
import random
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load .env manually for the standalone script
load_dotenv()

uri = os.getenv("COGNODB_URI")
user = os.getenv("COGNODB_USER", "cognodb")
password = os.getenv("COGNODB_PASSWORD")

if not uri or not password or "YOUR_PASSWORD" in password:
    print("❌ ERROR: Please configure COGNODB_URI and COGNODB_PASSWORD in your .env file before running seed.py.")
    exit(1)

driver = GraphDatabase.driver(uri, auth=(user, password))
fake = Faker()

def wipe_db(tx):
    print("Wiping existing data...")
    # Added RETURN to prevent Neo4j driver protocol mismatch errors
    tx.run("MATCH (n) DETACH DELETE n RETURN count(n) AS deleted")

def seed_legitimate_data(tx, num_people=30):
    print(f"Creating {num_people} legitimate people and their accounts...")
    
    accounts = []
    
    # Create people and their primary accounts
    for _ in range(num_people):
        name = fake.name()
        acc_id = fake.iban()
        accounts.append(acc_id)
        
        tx.run("""
        CREATE (p:Person {name: $name, id: randomUUID()})
        CREATE (a:Account {account_id: $acc_id})
        CREATE (p)-[:OWNS]->(a)
        RETURN 1
        """, name=name, acc_id=acc_id)
        
    # Create random legitimate transactions between them
    print("Creating random transactions...")
    for _ in range(num_people * 2):
        sender = random.choice(accounts)
        receiver = random.choice([acc for acc in accounts if acc != sender])
        amount = round(random.uniform(10.0, 5000.0), 2)
        date = fake.date_between(start_date='-1y', end_date='today').isoformat()
        
        tx.run("""
        MATCH (s:Account {account_id: $sender})
        MATCH (r:Account {account_id: $receiver})
        CREATE (s)-[:TRANSFERRED_TO {amount: $amount, date: $date, tx_id: randomUUID()}]->(r)
        RETURN 1
        """, sender=sender, receiver=receiver, amount=amount, date=date)

def seed_fraud_ring(tx):
    print("Creating a 4-node circular money laundering ring (Fraud Ring)...")
    
    # Create the fraudulent entities
    fraudsters = [
        {"name": "Shadow Corp", "acc": "FRAUD_ACC_1"},
        {"name": "Launder LLC", "acc": "FRAUD_ACC_2"},
        {"name": "Clean Money Ltd", "acc": "FRAUD_ACC_3"},
        {"name": "Offshore Holdings", "acc": "FRAUD_ACC_4"}
    ]
    
    for f in fraudsters:
        tx.run("""
        CREATE (p:Person {name: $name, is_suspect: true, id: randomUUID()})
        CREATE (a:Account {account_id: $acc})
        CREATE (p)-[:OWNS]->(a)
        RETURN 1
        """, name=f["name"], acc=f["acc"])
        
    # Create the cycle: 1 -> 2 -> 3 -> 4 -> 1
    cycle = [
        ("FRAUD_ACC_1", "FRAUD_ACC_2"),
        ("FRAUD_ACC_2", "FRAUD_ACC_3"),
        ("FRAUD_ACC_3", "FRAUD_ACC_4"),
        ("FRAUD_ACC_4", "FRAUD_ACC_1")
    ]
    
    amount = 50000.00
    
    for sender, receiver in cycle:
        date = fake.date_between(start_date='-1m', end_date='today').isoformat()
        amount = amount * random.uniform(0.95, 0.99)
        
        tx.run("""
        MATCH (s:Account {account_id: $sender})
        MATCH (r:Account {account_id: $receiver})
        CREATE (s)-[:TRANSFERRED_TO {amount: $amount, date: $date, tx_id: randomUUID()}]->(r)
        RETURN 1
        """, sender=sender, receiver=receiver, amount=amount, date=date)

def main():
    try:
        driver.verify_connectivity()
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return
        
    with driver.session() as session:
        session.execute_write(wipe_db)
        session.execute_write(seed_legitimate_data)
        session.execute_write(seed_fraud_ring)
        
    print("✅ Database successfully seeded!")
    driver.close()

if __name__ == "__main__":
    main()
