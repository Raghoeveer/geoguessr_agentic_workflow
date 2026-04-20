import chromadb
from sentence_transformers import SentenceTransformer
import json
import os

# 1. Initialize the Embedding Model
model = SentenceTransformer('all-MiniLM-L6-v2')

# 2. Setup Persistent ChromaDB
# This folder will contain all your separate category collections
client = chromadb.PersistentClient(path="./geoguessr_collections_db")

def ingest_categories_separately(data_folder):
    # Get all JSON files in the directory
    files = [f for f in os.listdir(data_folder) if f.endswith('.json')]
    
    for filename in files:
        # Create a collection name from the filename (e.g., 'bollards')
        # ChromaDB collection names must be 3-63 characters, no spaces
        collection_name = filename.replace(".json", "").replace("_", "-")
        
        print(f"Creating collection and embedding: {collection_name}...")
        
        # Create or get the specific collection for this category
        collection = client.get_or_create_collection(name=collection_name)
        
        # Load the specific JSON data
        file_path = os.path.join(data_folder, filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        if not data:
            continue

        documents = []
        metadatas = []
        ids = []

        for i, item in enumerate(data):
            # The document text to be vectorized
            doc_text = f"Country: {item['country']}. Meta: {item['description']}"
            
            documents.append(doc_text)
            metadatas.append({"country": item['country']})
            ids.append(f"{collection_name}_{i}")

        # 3. Generate Embeddings and Add to the Category-Specific Collection
        embeddings = model.encode(documents).tolist()
        
        collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print(f"Done. Added {len(documents)} vectors to collection '{collection_name}'.")

# Execute
ingest_categories_separately('geoguessr_data')