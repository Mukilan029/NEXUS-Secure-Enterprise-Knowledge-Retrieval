import os
from langchain_ollama import OllamaEmbeddings
from langchain_pinecone import PineconeVectorStore

# --- CONFIGURATION ---
from dotenv import load_dotenv
load_dotenv()

PINECONE_KEY = os.environ.get("PINECONE_API_KEY", "")
INDEX_NAME = os.environ.get("PINECONE_INDEX_NAME", "nexus-db")
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "nomic-embed-text")

if PINECONE_KEY:
    os.environ["PINECONE_API_KEY"] = PINECONE_KEY

def search_nexus(query, user_role):
    print(f"\n🔎 User ({user_role}) is asking: '{query}'")
    
    # 1. Connect to Database
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    vectorstore = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)

    # 2. Define the Security Filter
    # This is the "Firewall" - it forces Pinecone to only show docs matching the role
    search_filter = {"role": user_role}

    # 3. Perform the Search
    try:
        results = vectorstore.similarity_search(
            query,
            k=3,             # Get top 3 matching results
            filter=search_filter  # <--- APPLYING THE FILTER
        )
    except Exception as e:
        print(f"❌ Search Error: {e}")
        return

    # 4. Display Results
    if not results:
        print(f"🚫 ACCESS DENIED or No Information Found for {user_role}.")
    else:
        print(f"✅ Found {len(results)} relevant document(s):")
        for doc in results:
            print(f"   - [Source: {doc.metadata.get('source')}]")
            print(f"   - Content Snippet: {doc.page_content[:100]}...")  # Show first 100 chars

if __name__ == "__main__":
    query = "What is the CEO salary?"
    
    # TEST 1: Manager (Should succeed)
    search_nexus(query, "manager")
    
    # TEST 2: Intern (Should fail/block)
    search_nexus(query, "intern")
