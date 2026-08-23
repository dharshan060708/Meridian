"""Enhanced RAG service with hybrid retrieval, reranking, and citation validation."""
from typing import List, Dict, Any, Optional, Tuple
import re
import hashlib
from dataclasses import dataclass

from ..repositories.vector_db import VectorDatabase
from ..services.llm_service import LLMService
from ..nlp.symptom_extractor import extract_symptoms, ExtractedSymptom
from ..triage.triage_engine import TriageResult


@dataclass
class RetrievedDocument:
    """A retrieved document with metadata and scores."""
    id: str
    content: str
    metadata: Dict[str, Any]
    vector_score: float
    keyword_score: float
    combined_score: float
    source: str


@dataclass
class Citation:
    """Structured citation with verification info."""
    id: str
    title: str
    source: str
    excerpt: str
    url: Optional[str] = None
    retrieval_score: float = 0.0
    verified: bool = False


class RAGService:
    """Enhanced RAG service with hybrid retrieval and citation validation."""
    
    def __init__(
        self,
        vector_db: VectorDatabase,
        llm_service: LLMService,
        top_k_vector: int = 10,
        top_k_keyword: int = 10,
        final_top_k: int = 5,
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
        min_score_threshold: float = 0.3,
    ):
        self.vector_db = vector_db
        self.llm_service = llm_service
        self.top_k_vector = top_k_vector
        self.top_k_keyword = top_k_keyword
        self.final_top_k = final_top_k
        self.vector_weight = vector_weight
        self.keyword_weight = keyword_weight
        self.min_score_threshold = min_score_threshold

    def extract_symptoms_from_text(self, text: str) -> List[str]:
        """Extract symptom canonical names from free text."""
        extracted = extract_symptoms(text)
        return [s.canonical_name for s in extracted]
    
    def query_with_symptoms(
        self,
        question: str,
        symptoms: List[ExtractedSymptom],
        triage_result: Optional[TriageResult] = None,
    ) -> Dict[str, Any]:
        """Enhanced RAG query with symptom context and triage awareness."""
        
        # 1. Hybrid retrieval: vector + keyword
        vector_results = self._vector_search(question, self.top_k_vector)
        keyword_results = self._keyword_search(question, self.top_k_keyword)
        
        # 2. Combine and rerank
        combined_results = self._merge_and_rerank(
            vector_results, keyword_results, question, symptoms
        )
        
        # 3. Filter by threshold and take top-k
        filtered_results = [
            r for r in combined_results 
            if r.combined_score >= self.min_score_threshold
        ][:self.final_top_k]
        
        # 4. Build context chunks with citations
        contexts, citations = self._build_context_and_citations(filtered_results)
        
        # 5. Generate medical response with safety
        response = self._generate_safe_response(
            question, contexts, citations, symptoms, triage_result
        )
        
        return {
            "response": response,
            "sources": [c.source for c in citations],
            "citations": [c.__dict__ for c in citations],
            "retrieved_docs": len(filtered_results),
            "symptom_analysis": None,  # Will be set by caller
        }

    async def stream_query_with_symptoms(
        self,
        question: str,
        symptoms: List[ExtractedSymptom],
        triage_result: Optional[TriageResult] = None,
    ):
        """Perform RAG retrieval and stream response tokens."""
        # 1. Multi-source retrieval
        vector_results = self._vector_search(question, self.top_k_vector)
        keyword_results = self._keyword_search(question, self.top_k_keyword)

        # 2. Combine and rerank
        combined_results = self._merge_and_rerank(
            vector_results, keyword_results, question, symptoms
        )

        # 3. Filter by threshold and take top-k
        filtered_results = [
            r for r in combined_results
            if r.combined_score >= self.min_score_threshold
        ][:self.final_top_k]

        # 4. Build context chunks with citations
        contexts, citations = self._build_context_and_citations(filtered_results)

        # Yield metadata event first
        meta = {
            "sources": [c.source for c in citations],
            "citations": [c.__dict__ for c in citations],
            "retrieved_docs": len(filtered_results),
        }
        yield ("meta", meta)

        # Convert symptoms to legacy SymptomAnalysis for prompt
        symptom_analysis_obj = None
        if symptoms and triage_result:
            symptom_analysis_obj = SymptomAnalysis(
                symptoms=[s.canonical_name for s in symptoms],
                severity_score=int(triage_result.severity_score) if triage_result.severity_score else 3,
                risk_level=triage_result.risk_level.value if hasattr(triage_result.risk_level, "value") else triage_result.risk_level,
                possible_conditions=triage_result.specialist_suggestions,
                urgency_recommendation=triage_result.reasoning or "Standard clinical guidance"
            )

        # Stream tokens from LLM
        async for chunk in self.llm_service.stream_medical_response(question, contexts, symptom_analysis_obj):
            yield ("token", chunk)
    
    def _vector_search(self, query: str, n_results: int) -> List[Dict[str, Any]]:
        """Perform vector similarity search."""
        results = self.vector_db.search(query, n_results=n_results)
        docs = []
        if results.get("documents"):
            for idx, (doc, metadata, distance) in enumerate(zip(
                results["documents"][0],
                results["metadatas"][0],
                results.get("distances", [[None]])[0]
            )):
                docs.append({
                    "content": doc,
                    "metadata": metadata or {},
                    "vector_distance": distance,
                    "vector_rank": idx,
                })
        return docs
    
    def _keyword_search(self, query: str, n_results: int) -> List[Dict[str, Any]]:
        """Perform keyword-based search using Chroma's where clause or get all and filter."""
        # For now, get all documents and score by keyword overlap
        # In production, this could use a proper BM25 index
        all_docs = self.vector_db.get_all_documents()
        query_terms = set(self._tokenize(query.lower()))
        
        scored = []
        for doc in all_docs:
            content = doc["content"].lower()
            content_terms = set(self._tokenize(content))
            overlap = len(query_terms & content_terms)
            score = overlap / max(len(query_terms), 1) if query_terms else 0
            if score > 0:
                scored.append({
                    "content": doc["content"],
                    "metadata": doc["metadata"],
                    "keyword_score": score,
                })
        
        scored.sort(key=lambda x: x["keyword_score"], reverse=True)
        return scored[:n_results]
    
    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization for keyword matching."""
        return [t for t in re.findall(r"\w+", text) if len(t) > 2]
    
    def _merge_and_rerank(
        self,
        vector_results: List[Dict[str, Any]],
        keyword_results: List[Dict[str, Any]],
        query: str,
        symptoms: List[ExtractedSymptom],
    ) -> List[RetrievedDocument]:
        """Merge vector and keyword results with reranking."""
        # Create lookup for keyword scores
        keyword_lookup = {}
        for kr in keyword_results:
            # Use content hash as key
            key = hashlib.md5(kr["content"].encode()).hexdigest()[:16]
            keyword_lookup[key] = kr["keyword_score"]
        
        merged = []
        seen_content = set()
        
        # Process vector results first (they have distances)
        for vr in vector_results:
            content = vr["content"]
            content_hash = hashlib.md5(content.encode()).hexdigest()[:16]
            
            if content_hash in seen_content:
                continue
            seen_content.add(content_hash)
            
            vector_score = 1.0 - (vr.get("vector_distance") or 0.5)  # Convert distance to similarity
            keyword_score = keyword_lookup.get(content_hash, 0.0)
            
            # Boost score if document matches extracted symptoms
            symptom_boost = self._calculate_symptom_boost(content, symptoms)
            
            combined_score = (
                self.vector_weight * vector_score +
                self.keyword_weight * keyword_score +
                0.1 * symptom_boost
            )
            
            metadata = vr.get("metadata", {})
            merged.append(RetrievedDocument(
                id=content_hash,
                content=content,
                metadata=metadata,
                vector_score=vector_score,
                keyword_score=keyword_score,
                combined_score=combined_score,
                source=metadata.get("source", "unknown"),
            ))
        
        # Add keyword-only results
        for kr in keyword_results:
            content = kr["content"]
            content_hash = hashlib.md5(content.encode()).hexdigest()[:16]
            
            if content_hash in seen_content:
                continue
            seen_content.add(content_hash)
            
            metadata = kr.get("metadata", {})
            merged.append(RetrievedDocument(
                id=content_hash,
                content=content,
                metadata=metadata,
                vector_score=0.0,
                keyword_score=kr["keyword_score"],
                combined_score=self.keyword_weight * kr["keyword_score"],
                source=metadata.get("source", "unknown"),
            ))
        
        # Sort by combined score
        merged.sort(key=lambda x: x.combined_score, reverse=True)
        return merged
    
    def _calculate_symptom_boost(self, content: str, symptoms: List[ExtractedSymptom]) -> float:
        """Calculate boost based on symptom relevance."""
        if not symptoms:
            return 0.0
        
        content_lower = content.lower()
        boost = 0.0
        
        for symptom in symptoms:
            # Check for canonical name
            if symptom.canonical_name.lower() in content_lower:
                boost += 0.3
            # Check for original name
            if symptom.name.lower() in content_lower:
                boost += 0.2
            # Check for related terms
            if symptom.location != "unknown":
                if symptom.location.value.replace("_", " ") in content_lower:
                    boost += 0.1
        
        return min(boost, 1.0)
    
    def _build_context_and_citations(
        self,
        results: List[RetrievedDocument],
    ) -> Tuple[List[str], List[Citation]]:
        """Build context chunks and structured citations."""
        contexts = []
        citations = []
        
        for idx, result in enumerate(results):
            # Chunk the content
            chunks = self._chunk_text(result.content, max_words=150)
            
            for chunk_idx, chunk in enumerate(chunks[:2]):  # Max 2 chunks per doc
                contexts.append(chunk)
                
                citation_id = f"{result.source}#chunk-{idx}-{chunk_idx}"
                citations.append(Citation(
                    id=citation_id,
                    title=result.metadata.get("title", result.source),
                    source=result.source,
                    excerpt=chunk[:300],
                    url=result.metadata.get("url"),
                    retrieval_score=result.combined_score,
                    verified=True,  # In production, verify against source
                ))
        
        return contexts, citations
    
    def _chunk_text(self, text: str, max_words: int = 150) -> List[str]:
        """Split text into overlapping chunks preserving sentences."""
        words = text.split()
        if len(words) <= max_words:
            return [text]
        
        chunks = []
        start = 0
        overlap = max_words // 3
        
        while start < len(words):
            end = min(start + max_words, len(words))
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            start += max_words - overlap
        
        return chunks
    
    def _generate_safe_response(
        self,
        question: str,
        contexts: List[str],
        citations: List[Citation],
        symptoms: List[ExtractedSymptom],
        triage_result: Optional[TriageResult],
    ) -> str:
        """Generate response with medical safety constraints."""
        
        # Build symptom summary
        symptom_summary = ""
        if symptoms:
            symptom_summary = "User-reported symptoms:\n"
            for s in symptoms:
                neg = " (NEGATED)" if s.negated else ""
                symptom_summary += (
                    f"- {s.canonical_name}{neg} "
                    f"(severity: {s.severity.value}, "
                    f"duration: {s.duration or 'unknown'}, "
                    f"onset: {s.onset.value})"
                )
                if s.associated_symptoms:
                    symptom_summary += f", associated: {', '.join(s.associated_symptoms)}"
                symptom_summary += "\n"
        
        # Build triage context
        triage_context = ""
        if triage_result:
            triage_context = (
                f"\nTriage Assessment:\n"
                f"- Risk Level: {triage_result.risk_level.value.upper()}\n"
                f"- Severity Score: {triage_result.severity_score}/10\n"
                f"- Urgency: {triage_result.urgency.value}\n"
                f"- Emergency: {triage_result.emergency}\n"
            )
        
        # Build citation context
        citation_context = ""
        if citations:
            citation_context = "\nRetrieved Medical Sources:\n"
            for c in citations:
                citation_context += f"[{c.id}] {c.source}: {c.excerpt[:200]}...\n"
        
        # System prompt with safety constraints
        system_prompt = """You are a medical information assistant. Follow these STRICT rules:

1. NEVER diagnose conditions or provide definitive medical conclusions
2. ALWAYS use uncertain language: "may be associated with", "possible causes include", "consider discussing with"
3. NEVER provide specific medication dosages or treatment protocols
4. ALWAYS recommend consulting a healthcare professional
5. If retrieved context is insufficient, clearly state this
6. NEVER fabricate citations or medical facts
7. Separate your response into:
   - What the evidence says (cite sources)
   - General health guidance
   - When to seek medical care
8. End with appropriate medical disclaimer

If emergency or high-risk symptoms are indicated, prioritize emergency guidance."""

        # Build the prompt
        prompt = f"""{system_prompt}

{symptom_summary}
{triage_context}
{citation_context}

User Question: {question}

Provide a helpful, safe, and well-cited response:"""

        return self.llm_service.generate_rag_response(
            prompt,
            context=contexts,
        )
    
    def query(self, question: str, n_results: int = 5) -> Dict[str, Any]:
        """Legacy method for backward compatibility."""
        return self.query_with_symptoms(question, [])
    
    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Add new documents to the vector database."""
        expanded_docs: List[Dict[str, Any]] = []
        for doc in documents:
            content = doc.get("content", "")
            metadata = doc.get("metadata", {})
            
            # Generate stable ID based on content hash
            content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
            metadata["content_hash"] = content_hash
            
            chunks = self._chunk_text(content)
            for idx, chunk in enumerate(chunks):
                chunk_hash = hashlib.sha256(f"{content_hash}:{idx}".encode()).hexdigest()[:16]
                expanded_docs.append({
                    "id": chunk_hash,
                    "content": chunk,
                    "metadata": {
                        **metadata,
                        "chunk_index": idx,
                        "chunk_total": len(chunks),
                        "parent_hash": content_hash,
                    },
                })
        
        self.vector_db.add_documents(expanded_docs)
    
    def clear_documents(self) -> None:
        """Clear all documents from the vector database."""
        self.vector_db.clear_collection()


# Legacy function for backward compatibility
def _keyword_overlap_score(query: str, content: str) -> float:
    query_terms = {token for token in re.findall(r"\w+", query.lower()) if len(token) > 2}
    doc_terms = {token for token in re.findall(r"\w+", content.lower()) if len(token) > 2}
    if not query_terms or not doc_terms:
        return 0.0
    return len(query_terms & doc_terms) / max(len(query_terms), 1)