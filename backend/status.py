import os
from pinecone import Pinecone

# --- CONFIGURATION ---
from dotenv import load_dotenv
load_dotenv()

PINECONE_KEY = os.environ.get("PINECONE_API_KEY", "")
INDEX_NAME = os.environ.get("PINECONE_INDEX_NAME", "nexus-db")

pc = Pinecone(api_key=PINECONE_KEY)
index = pc.Index(INDEX_NAME)

print("\n🧠 CONNECTING TO BRAIN...")
stats = index.describe_index_stats()
print(f"📊 Total Memories (Chunks): {stats['total_vector_count']}")

if stats['total_vector_count'] == 0:
    print("⚠️  WARNING: Database is EMPTY! You need to upload files.")
else:
    # Fetch a sample to see filenames
    # We query with a dummy vector to see metadata
    dummy_vector = [0.0] * 768  # Approx size for nomic-embed-text
    results = index.query(
        vector=dummy_vector,
        top_k=100,
        include_metadata=True
    )
    
    seen_files = set()
    for match in results['matches']:
        if 'source' in match['metadata']:
            seen_files.add(match['metadata']['source'])
            
    print("\n📂 FILES CURRENTLY IN SYSTEM:")
    if not seen_files:
        print("❌ No filenames found in metadata. Data might be corrupted.")
    for f in seen_files:
        print(f" - ✅ {f}")

    if "Resume.pdf" not in seen_files:
        print("\n❌ CRITICAL: 'Resume.pdf' is MISSING. You must upload it!")
