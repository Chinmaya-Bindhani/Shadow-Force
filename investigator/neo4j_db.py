import os
import logging
from dotenv import load_dotenv
from neo4j import GraphDatabase, exceptions

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

class Neo4jConnection:
    def __init__(self):
        self.uri = os.getenv("COGNODB_URI")
        self.user = os.getenv("COGNODB_USER")
        self.password = os.getenv("COGNODB_PASSWORD")
        self.driver = None
        self.last_error = "Unknown error"
        
        try:
            # Connect to CognoDB
            if self.uri and self.password:
                self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
                # Verify connectivity
                self.driver.verify_connectivity()
                logger.info("Successfully connected to CognoDB.")
            else:
                self.last_error = f"Missing CognoDB credentials in env. URI: {bool(self.uri)}, Pass: {bool(self.password)}"
                logger.error(self.last_error)
        except exceptions.ServiceUnavailable as e:
            self.last_error = f"CognoDB is unavailable: {str(e)}"
            self.driver = None
        except exceptions.AuthError as e:
            self.last_error = f"Auth failed: {str(e)}"
            self.driver = None
        except Exception as e:
            self.last_error = f"Failed to connect: {str(e)}"
            self.driver = None

    def close(self):
        if self.driver is not None:
            self.driver.close()

    def execute_query(self, query, parameters=None):

        if parameters is None:
            parameters = {}
            
        if not self.driver:
            # Try to reconnect once if disconnected
            self.__init__()
            if not self.driver:
                return {"error": f"Database connection is not available. Details: {self.last_error}"}

        try:
            with self.driver.session() as session:
                result = session.run(query, parameters)
                return {"data": [record.data() for record in result]}
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            return {"error": f"Database error occurred: {str(e)}"}

# Singleton instance to be used across the app
db = Neo4jConnection()
