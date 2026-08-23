"""Enhanced data ingestion pipeline with medical-specific processing and stable IDs."""
from .text_processing import load_yaml_files, chunk_text
from ..repositories.vector_db import VectorDatabase
from typing import List, Dict, Any
import hashlib
from pathlib import Path


class DataIngestionPipeline:
    """Medical data ingestion with authoritative source tracking and stable IDs."""
    
    def __init__(self, vector_db: VectorDatabase):
        self.vector_db = vector_db
    
    def process_medical_content(self, content: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process medical content with enhanced chunking for healthcare data."""
        processed_docs = []
        
        # Generate stable content hash for deduplication
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        
        # For medical conversation data, preserve Q&A pairs
        if metadata.get('type') == 'conversation':
            # Split into individual Q&A pairs
            lines = content.strip().split('\n')
            current_qa = []
            qa_pairs = []
            
            for line in lines:
                line = line.strip()
                if line.startswith('- - ') or line.startswith('  - '):
                    if current_qa:
                        qa_pairs.append('\n'.join(current_qa))
                        current_qa = []
                    current_qa.append(line)
                elif current_qa:
                    current_qa.append(line)
            
            if current_qa:
                qa_pairs.append('\n'.join(current_qa))
            
            # Create documents from Q&A pairs
            for idx, qa_pair in enumerate(qa_pairs):
                if qa_pair.strip():
                    # Generate stable ID for this chunk
                    chunk_id = hashlib.sha256(f"{content_hash}:qa:{idx}".encode()).hexdigest()[:16]
                    
                    processed_docs.append({
                        'id': chunk_id,
                        'content': qa_pair.strip(),
                        'metadata': {
                            **metadata,
                            'chunk_type': 'qa_pair',
                            'chunk_index': idx,
                            'parent_hash': content_hash,
                            'content_length': len(qa_pair),
                            'authoritative': metadata.get('authoritative', False),
                            'evidence_level': metadata.get('evidence_level', 'expert_opinion'),
                        }
                    })
        else:
            # For other content, use standard chunking
            if len(content.split()) > 300:  # If longer than 300 words
                chunks = chunk_text(content, chunk_size=250, overlap=50)
                for idx, chunk in enumerate(chunks):
                    chunk_id = hashlib.sha256(f"{content_hash}:chunk:{idx}".encode()).hexdigest()[:16]
                    processed_docs.append({
                        'id': chunk_id,
                        'content': chunk,
                        'metadata': {
                            **metadata,
                            'chunk_type': 'text_chunk',
                            'chunk_index': idx,
                            'parent_hash': content_hash,
                            'content_length': len(chunk),
                            'authoritative': metadata.get('authoritative', False),
                            'evidence_level': metadata.get('evidence_level', 'expert_opinion'),
                        }
                    })
            else:
                chunk_id = hashlib.sha256(f"{content_hash}:full".encode()).hexdigest()[:16]
                processed_docs.append({
                    'id': chunk_id,
                    'content': content,
                    'metadata': {
                        **metadata,
                        'chunk_type': 'full_text',
                        'chunk_index': 0,
                        'parent_hash': content_hash,
                        'content_length': len(content),
                        'authoritative': metadata.get('authoritative', False),
                        'evidence_level': metadata.get('evidence_level', 'expert_opinion'),
                    }
                })
        
        return processed_docs
    
    def ingest_data(self, data_dir: str) -> Dict[str, Any]:
        """Ingest all data from the data directory with medical-specific processing."""
        print("Loading YAML files...")
        documents = load_yaml_files(data_dir)
        
        print(f"Found {len(documents)} raw documents")
        
        # Process documents with medical-specific logic
        processed_docs = []
        for doc in documents:
            medical_docs = self.process_medical_content(doc['content'], doc['metadata'])
            processed_docs.extend(medical_docs)
        
        print(f"Processed into {len(processed_docs)} medical content chunks")
        
        # Add to vector database (uses upsert for idempotency)
        print("Adding to vector database...")
        self.vector_db.add_documents(processed_docs)
        print("Ingestion complete!")
        
        return self.get_stats()
    
    def ingest_authoritative_sources(self, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Ingest authoritative medical sources with proper metadata."""
        print("Ingesting authoritative medical sources...")
        
        processed_docs = []
        for source in sources:
            content = source.get('content', '')
            metadata = {
                'source': source.get('source', 'unknown'),
                'title': source.get('title', ''),
                'organization': source.get('organization', ''),
                'topic': source.get('topic', ''),
                'version': source.get('version', ''),
                'published_at': source.get('published_at', ''),
                'reviewed_at': source.get('reviewed_at', ''),
                'evidence_level': source.get('evidence_level', 'expert_opinion'),
                'language': source.get('language', 'en'),
                'authoritative': True,
                'url': source.get('url', ''),
            }
            
            # Process with stable IDs
            medical_docs = self.process_medical_content(content, metadata)
            processed_docs.extend(medical_docs)
        
        print(f"Processed into {len(processed_docs)} authoritative content chunks")
        print("Adding to vector database...")
        self.vector_db.add_documents(processed_docs)
        print("Authoritative source ingestion complete!")
        
        return self.get_stats()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the ingested medical data."""
        documents = self.vector_db.get_all_documents()
        topics = {}
        chunk_types = {}
        authoritative_count = 0
        evidence_levels = {}
        
        for doc in documents:
            # Topic statistics
            topic = doc['metadata'].get('topic', 'unknown')
            topics[topic] = topics.get(topic, 0) + 1
            
            # Chunk type statistics
            chunk_type = doc['metadata'].get('chunk_type', 'unknown')
            chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1
            
            # Authoritative count
            if doc['metadata'].get('authoritative', False):
                authoritative_count += 1
            
            # Evidence level
            level = doc['metadata'].get('evidence_level', 'unknown')
            evidence_levels[level] = evidence_levels.get(level, 0) + 1
        
        return {
            'total_documents': len(documents),
            'authoritative_documents': authoritative_count,
            'topics': topics,
            'chunk_types': chunk_types,
            'evidence_levels': evidence_levels,
            'avg_content_length': sum(
                doc['metadata'].get('content_length', 0) for doc in documents
            ) / len(documents) if documents else 0
        }