def evaluate(relevant: dict[str, set[str]], ranking: dict[str, list[str]], k: int = 5) -> dict:
    recalls: list[float] = []
    reciprocal_ranks: list[float] = []
    for query_id, expected in relevant.items():
        returned = ranking.get(query_id, [])[:k]
        recall = len(expected.intersection(returned)) / len(expected) if expected else 0.0
        recalls.append(recall)
        first = next((rank for rank, item in enumerate(returned, 1) if item in expected), 0)
        reciprocal_ranks.append(1 / first if first else 0.0)
    count = len(recalls)
    return {
        "queries": count,
        "recall_at_k": sum(recalls) / count if count else 0.0,
        "mrr_at_k": sum(reciprocal_ranks) / count if count else 0.0,
    }
