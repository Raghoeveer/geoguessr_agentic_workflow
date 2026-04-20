import argparse
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


def _get_value(item: dict, *keys: str) -> str:
    for key in keys:
        if key in item and item[key] is not None:
            return str(item[key]).strip()
    return ""


def build_document(item: dict) -> str:
    country = _get_value(item, "Country", "country")
    ecoregion = _get_value(item, "Ecoregion", "ecoregion")
    biome = _get_value(item, "Biome", "biome")
    realm = _get_value(item, "Realm", "realm")
    ecoregion_desc = _get_value(item, "Ecoregion_Description", "ecoregion_description")
    biome_desc = _get_value(item, "Biome_Description", "biome_description")

    return (
        f"Country: {country}. "
        f"Ecoregion: {ecoregion}. "
        f"Biome: {biome}. "
        f"Realm: {realm}. "
        f"Ecoregion Description: {ecoregion_desc} "
        f"Biome Description: {biome_desc}"
    )


def ingest_ecoregions(
    json_path: Path,
    db_path: Path,
    collection_name: str,
    model_name: str,
    reset_collection: bool,
) -> None:
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list) or not data:
        raise ValueError(f"Expected a non-empty JSON array in {json_path}")

    print(f"Loading embedding model: {model_name}")
    model = SentenceTransformer(model_name)

    print(f"Opening Chroma DB at: {db_path}")
    client = chromadb.PersistentClient(path=str(db_path))

    if reset_collection:
        try:
            client.delete_collection(name=collection_name)
            print(f"Deleted existing collection: {collection_name}")
        except Exception:
            pass

    collection = client.get_or_create_collection(name=collection_name)

    documents = []
    metadatas = []
    ids = []

    for idx, item in enumerate(data):
        doc = build_document(item)
        country = _get_value(item, "Country", "country")
        ecoregion = _get_value(item, "Ecoregion", "ecoregion")
        biome = _get_value(item, "Biome", "biome")
        realm = _get_value(item, "Realm", "realm")

        documents.append(doc)
        metadatas.append(
            {
                "country": country,
                "ecoregion": ecoregion,
                "biome": biome,
                "realm": realm,
            }
        )
        ids.append(f"{collection_name}_{idx}")

    print(f"Encoding {len(documents)} ecoregion records...")
    embeddings = model.encode(documents, show_progress_bar=True).tolist()

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )

    print(
        f"Done. Upserted {len(documents)} vectors into collection '{collection_name}' "
        f"using model '{model_name}'."
    )


def main() -> None:
    root = Path(__file__).resolve().parents[1]

    parser = argparse.ArgumentParser(
        description="Create Chroma embeddings for geoguessr_data/ecoregions.json"
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=root / "geoguessr_data" / "ecoregions.json",
        help="Path to ecoregions JSON file",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=root / "geoguessr_collections_db",
        help="Path to persistent Chroma DB directory",
    )
    parser.add_argument(
        "--collection",
        type=str,
        default="ecoregions",
        help="Chroma collection name",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="all-MiniLM-L6-v2",
        help="SentenceTransformer model name (all-MiniLM family)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing collection before insert",
    )

    args = parser.parse_args()

    ingest_ecoregions(
        json_path=args.json_path,
        db_path=args.db_path,
        collection_name=args.collection,
        model_name=args.model,
        reset_collection=args.reset,
    )


if __name__ == "__main__":
    main()
