# llm/rag/retriever.py
from llm.rag.store import get_chroma_client, get_collection

class RAGRetriever:
    def __init__(self, embedder_instance, top_k=6):
        client = get_chroma_client() 
        self.col = get_collection(client, name="admission")
        self.embedder = embedder_instance 
        self.top_k = top_k

    def retrieve(self, query, topic=None, source=None, k=None):
        k = k or self.top_k
        query_vector = self.embedder.embed([query])
        where = {"topic": topic} if topic else ({"source": source} if source else None)

        # Fetch extra so duplicates can be dropped (the scraped website repeats its menu text)
        res = self.col.query(
            query_embeddings=query_vector,
            n_results=k * 2,
            where=where
        )

        # [IMPROVED] Return a list of dictionaries containing text and metadata
        results, seen = [], set()
        if res["documents"] and res["documents"][0]:
            for i in range(len(res["documents"][0])):
                text = res["documents"][0][i]
                if text in seen:
                    continue
                seen.add(text)
                results.append({
                    "text": text,
                    "source": res["metadatas"][0][i].get("source", "unknown"),
                    "topic": res["metadatas"][0][i].get("topic", "none")
                })
        return results[:k]