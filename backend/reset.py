import os
from pinecone import Pinecone

# --- CONFIGURATION ---
from dotenv import load_dotenv
load_dotenv()

PINECONE_KEY = os.environ.get("PINECONE_API_KEY", "")
INDEX_NAME = os.environ.get("PINECONE_INDEX_NAME", "nexus-db")

# Initialize Connection
pc = Pinecone(api_key=PINECONE_KEY)
index = pc.Index(INDEX_NAME)

# Delete Everything
print("🔥 NUKING ALL DATA in Pinecone Index...")
try:
    index.delete(delete_all=True)
    print("✅ Memory Wipe Complete. The database is empty.")
except Exception as e:
    print(f"❌ Error: {e}")
