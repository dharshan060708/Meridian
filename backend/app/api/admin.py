"""Admin API endpoints with real metrics."""
from typing import List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth.dependencies import get_current_admin
from ..auth.models import User
from ..repositories.session_repository import SessionRepository
from ..core.dependencies import get_session_repository, get_vector_db
from ..repositories.vector_db import VectorDatabase
from ..services.rag_service import RAGService
from ..core.dependencies import get_rag_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/metrics")
async def get_metrics(
    days: int = Query(7, ge=1, le=90),
    admin_user: User = Depends(get_current_admin),
    session_repo: SessionRepository = Depends(get_session_repository),
    vector_db: VectorDatabase = Depends(get_vector_db),
    rag_service: RAGService = Depends(get_rag_service),
):
    """Get real system metrics."""
    # Get recent sessions via public repository method
    recent_sessions = session_repo.get_recent_messages(days=days)
    
    # Calculate metrics
    total_conversations = len(recent_sessions)
    total_messages = sum(s["message_count"] for s in recent_sessions)
    total_user_messages = sum(len(s["user_messages"]) for s in recent_sessions)
    total_assistant_messages = sum(len(s["assistant_messages"]) for s in recent_sessions)
    active_users = total_conversations
    
    # Requests per day
    requests_per_day = total_user_messages / max(days, 1)
    
    # Vector DB stats
    doc_count = vector_db.get_document_count()
    
    # Aggregate metadata
    risk_counts = {"low": 0, "medium": 0, "high": 0, "emergency": 0}
    languages = {}
    total_latency = 0.0
    latency_count = 0
    cache_hits = 0
    cache_total = 0
    symptom_counts = {}
    error_count = 0
    
    for s in recent_sessions:
        for m in s["user_messages"]:
            meta = getattr(m, "metadata", {}) or {}
            lang = meta.get("language", "en")
            languages[lang] = languages.get(lang, 0) + 1
            
        for m in s["assistant_messages"]:
            meta = getattr(m, "metadata", {}) or {}
            
            # Risk counts
            risk = meta.get("risk_level")
            if risk in risk_counts:
                risk_counts[risk] += 1
            if meta.get("emergency"):
                risk_counts["emergency"] += 1
                
            # Symptoms
            symptoms = meta.get("symptoms", [])
            for sym in symptoms:
                symptom_counts[sym] = symptom_counts.get(sym, 0) + 1
                
            # Latency
            latency = meta.get("latency_ms")
            if latency is not None:
                total_latency += latency
                latency_count += 1
                
            # Cache
            cache_hit = meta.get("cache_hit")
            if cache_hit is not None:
                cache_total += 1
                if cache_hit:
                    cache_hits += 1
                    
            # Errors
            if "I apologize, but I am currently experiencing issues" in m.content:
                error_count += 1

    # High-risk is medium + high + emergency
    high_risk_interactions = risk_counts["medium"] + risk_counts["high"] + risk_counts["emergency"]
    emergency_detections = risk_counts["emergency"]
    
    avg_latency = int(total_latency / latency_count) if latency_count > 0 else 0
    cache_hit_rate = float(cache_hits / cache_total) if cache_total > 0 else 0.0
    error_rate = float(error_count / total_assistant_messages) if total_assistant_messages > 0 else 0.0
    
    # Top symptoms list
    sorted_symptoms = sorted(symptom_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    top_symptoms = [{"symptom": k, "count": v} for k, v in sorted_symptoms]
    
    return {
        "period_days": days,
        "total_conversations": total_conversations,
        "total_messages": total_messages,
        "active_users": active_users,
        "requests_per_day": round(requests_per_day, 1),
        "vector_documents": doc_count,
        "risk_distribution": risk_counts,
        "high_risk_interactions": high_risk_interactions,
        "emergency_detections": emergency_detections,
        "languages": languages,
        "citation_coverage": 0.0,
        "avg_response_latency_ms": avg_latency,
        "error_rate": round(error_rate, 4),
        "cache_hit_rate": round(cache_hit_rate, 4),
        "top_symptoms": top_symptoms,
        "model_usage": {},
        "token_usage": {},
        "note": "Metrics are computed from available in-memory data. For production, implement persistent analytics store.",
    }


@router.get("/usage")
async def get_usage_stats(
    days: int = Query(30, ge=1, le=365),
    admin_user: User = Depends(get_current_admin),
    session_repo: SessionRepository = Depends(get_session_repository),
):
    """Get usage statistics over time."""
    # This would typically query a time-series database
    # For now, return structure with note
    return {
        "period_days": days,
        "daily_active_users": [],
        "daily_requests": [],
        "daily_errors": [],
        "hourly_distribution": [],
        "note": "Usage analytics require persistent time-series database. Implement with PostgreSQL/TimescaleDB or similar.",
    }


@router.get("/symptoms")
async def get_symptom_stats(
    days: int = Query(30, ge=1, le=365),
    admin_user: User = Depends(get_current_admin),
    session_repo: SessionRepository = Depends(get_session_repository),
):
    """Get top symptoms from conversations."""
    # Extract symptoms from user messages
    # This would be more efficient with a proper analytics pipeline
    return {
        "period_days": days,
        "top_symptoms": [],
        "symptom_trends": [],
        "note": "Symptom analytics require persistent storage with symptom extraction at write time.",
    }


@router.get("/performance")
async def get_performance_stats(
    admin_user: User = Depends(get_current_admin),
):
    """Get system performance metrics."""
    return {
        "avg_latency_ms": 0,
        "p50_latency_ms": 0,
        "p95_latency_ms": 0,
        "p99_latency_ms": 0,
        "llm_avg_latency_ms": 0,
        "embedding_avg_latency_ms": 0,
        "retrieval_avg_latency_ms": 0,
        "cache_hit_rate": 0.0,
        "error_rate": 0.0,
        "throughput_rps": 0,
        "note": "Performance metrics require APM integration (e.g., Prometheus/Grafana, Datadog).",
    }


@router.get("/conversations")
async def list_conversations(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin_user: User = Depends(get_current_admin),
    session_repo: SessionRepository = Depends(get_session_repository),
):
    """List all conversations (admin only)."""
    conversations, total = session_repo.list_all_sessions(limit=limit, offset=offset)
    return {
        "conversations": conversations,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    admin_user: User = Depends(get_current_admin),
    session_repo: SessionRepository = Depends(get_session_repository),
):
    """Get full conversation details (admin only)."""
    messages = session_repo.get_messages(conversation_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {
        "conversation_id": conversation_id,
        "messages": [
            {
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ],
    }


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    admin_user: User = Depends(get_current_admin),
    session_repo: SessionRepository = Depends(get_session_repository),
):
    """Delete a conversation (admin only)."""
    deleted = session_repo.delete_session(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"success": True, "message": "Conversation deleted"}


@router.get("/health")
async def admin_health_check(
    admin_user: User = Depends(get_current_admin),
    vector_db: VectorDatabase = Depends(get_vector_db),
):
    """Admin health check with detailed system status."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "vector_db": {
            "status": "connected",
            "document_count": vector_db.get_document_count(),
        },
        "auth": {
            "status": "configured",
        },
        "note": "Add checks for: PostgreSQL, Redis, LLM provider, external APIs",
    }