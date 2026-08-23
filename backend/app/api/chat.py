import logging
import uuid
from datetime import datetime
from typing import Optional, List

import json
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from ..ai.prompt_guard import check_prompt_injection, sanitize_input
from ..ai.translation_service import TranslationService
from ..auth.dependencies import get_optional_user, get_current_user
from ..auth.models import User
from ..core.dependencies import (
    get_cache,
    get_doctor_recommendation_service,
    get_rag_service,
    get_session_repository,
    get_symptom_extraction_service,
    get_translation_service,
    get_triage_service,
)
from ..models.chat import ChatRequest, ChatResponse, SymptomAnalysis
from ..repositories.session_repository import SessionRepository
from ..services.cache_service import chat_cache_key
from ..services.medical_intelligence_service import (
    DoctorRecommendationService,
    SymptomExtractionService,
    TriageService,
)
from ..services.rag_service import RAGService
from ..nlp.symptom_extractor import ExtractedSymptom, extract_symptoms
from ..triage.triage_engine import TriageResult, triage_symptoms
from ..safety.medical_safety import MedicalSafetyEngine, SafetyDecision, RiskLevel, evaluate_safety
from ..safety.disclaimer import get_disclaimer, DisclaimerLevel

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request_ctx: Request,
    request: ChatRequest,
    rag_service: RAGService = Depends(get_rag_service),
    session_repository: SessionRepository = Depends(get_session_repository),
    cache = Depends(get_cache),
    translation_service: TranslationService = Depends(get_translation_service),
    symptom_extractor: SymptomExtractionService = Depends(get_symptom_extraction_service),
    triage_service: TriageService = Depends(get_triage_service),
    doctor_service: DoctorRecommendationService = Depends(get_doctor_recommendation_service),
    current_user: Optional[User] = Depends(get_optional_user),
) -> ChatResponse:
    """Enhanced chat endpoint with medical safety layer."""
    start_time = datetime.utcnow()
    user_id = current_user.id if current_user else None
    try:
        # Input validation and sanitization
        injection_check = check_prompt_injection(request.message)
        if injection_check.is_injection:
            logger.warning(
                "Prompt injection blocked",
                extra={"types": [t.value for t in injection_check.injection_types]}
            )
            raise HTTPException(status_code=400, detail="Prompt appears unsafe and was blocked")
        
        # Sanitize input
        sanitized_message = sanitize_input(request.message)

        # Generate conversation ID if not provided
        conversation_id = request.conversation_id or str(uuid.uuid4())
        request_id = getattr(request_ctx.state, "request_id", "unknown")

        # Language handling
        input_language = translation_service.detect_language(sanitized_message)
        target_language = request.preferred_language or input_language
        normalized_message = (
            translation_service.translate_to_english(sanitized_message, input_language)
            if input_language != "en"
            else sanitized_message
        )

        # Medical Safety Evaluation - INPUT PHASE
        safety_decision = evaluate_safety(
            text=normalized_message,
            age=request.user_age,
            is_pregnant=request.user_pregnant or False,
            region=request.user_region,
        )

        # Extract symptoms with enhanced extractor
        explicit_symptoms = request.symptoms or []
        extracted_symptoms: List[ExtractedSymptom] = extract_symptoms(
            normalized_message, 
            explicit_symptoms if explicit_symptoms else None
        )

        # Triage assessment
        triage_result: TriageResult = triage_symptoms(
            symptoms=extracted_symptoms,
            age=request.user_age,
            is_pregnant=request.user_pregnant or False,
            known_conditions=request.known_conditions,
            medications=request.medications,
            user_text=normalized_message,
        )

        # Doctor recommendation
        doctor_recommendation = doctor_service.recommend_detailed(
            [s.canonical_name for s in extracted_symptoms]
        )
        recommended_specialist = doctor_recommendation.specialist

        # Check cache
        cache_key = chat_cache_key(normalized_message)
        cached = cache.get(cache_key)
        if cached:
            cached_response = cached["response"]
            if target_language != "en":
                cached_response = translation_service.translate_from_english(cached_response, target_language)
            
            latency_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            session_repository.append_message(
                conversation_id, 
                "user", 
                request.message,
                metadata={
                    "language": input_language,
                    "age": request.user_age,
                    "pregnant": request.user_pregnant,
                    "region": request.user_region,
                },
                user_id=user_id,
            )
            session_repository.append_message(
                conversation_id, 
                "assistant", 
                cached_response,
                metadata={
                    "risk_level": triage_result.risk_level.value,
                    "emergency": triage_result.emergency,
                    "symptoms": [s.canonical_name for s in extracted_symptoms],
                    "specialist": recommended_specialist,
                    "latency_ms": latency_ms,
                    "cache_hit": True,
                },
                user_id=user_id,
            )
            
            # Get disclaimer based on triage result
            disclaimer = get_disclaimer(
                risk_level=triage_result.risk_level.value,
                emergency_detected=triage_result.emergency,
                has_red_flags=len(triage_result.red_flags) > 0,
            )
            
            symptom_analysis_obj = None
            if extracted_symptoms:
                symptom_analysis_obj = SymptomAnalysis(
                    symptoms=[s.canonical_name for s in extracted_symptoms],
                    severity_score=int(triage_result.severity_score) if triage_result.severity_score else 1,
                    risk_level=triage_result.risk_level.value if hasattr(triage_result.risk_level, "value") else triage_result.risk_level,
                    possible_conditions=doctor_recommendation.alternative_specialists + [doctor_recommendation.specialist] if doctor_recommendation else [],
                    urgency_recommendation=triage_result.reasoning or "Seek standard medical care."
                )
            
            return ChatResponse(
                response=cached_response,
                conversation_id=conversation_id,
                sources=cached.get("sources", []),
                citations=cached.get("citations", []),
                symptom_analysis=symptom_analysis_obj,
                detected_language=target_language,
                recommended_specialist=recommended_specialist,
                doctor_recommendation=doctor_recommendation,
                disclaimer=disclaimer.text if disclaimer else "This is not medical advice. Please consult a healthcare professional.",
            )

        # Use enhanced RAG query with symptom analysis and triage
        result = rag_service.query_with_symptoms(
            normalized_message,
            extracted_symptoms,
            triage_result,
        )

        english_response = result["response"]
        
        # Medical Safety Evaluation - OUTPUT PHASE
        # Validate the generated response
        from ..safety.response_validator import validate_response
        validation_result = validate_response(
            english_response,
            retrieved_context=result.get("contexts", []),
            citations=result.get("citations", []),
            emergency_detected=triage_result.emergency,
        )
        
        # Use sanitized response if validation failed
        if not validation_result.is_valid:
            logger.warning(
                "Response validation failed, using sanitized version",
                extra={
                    "issues": [i.description for i in validation_result.issues],
                    "risk": validation_result.overall_risk.value,
                }
            )
            english_response = validation_result.sanitized_response or english_response

        cache.set(
            cache_key,
            {
                "response": english_response,
                "sources": result.get("sources", []),
                "citations": result.get("citations", []),
            },
        )

        response_text = english_response
        if target_language != "en":
            response_text = translation_service.translate_from_english(english_response, target_language)

        latency_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        session_repository.append_message(
            conversation_id, 
            "user", 
            request.message,
            metadata={
                "language": input_language,
                "age": request.user_age,
                "pregnant": request.user_pregnant,
                "region": request.user_region,
            },
            user_id=user_id,
        )
        session_repository.append_message(
            conversation_id, 
            "assistant", 
            response_text,
            metadata={
                "risk_level": triage_result.risk_level.value,
                "emergency": triage_result.emergency,
                "symptoms": [s.canonical_name for s in extracted_symptoms],
                "specialist": recommended_specialist,
                "latency_ms": latency_ms,
                "cache_hit": False,
            },
            user_id=user_id,
        )

        logger.info(
            "chat_request_processed",
            extra={
                "request_id": request_id,
                "endpoint": "/api/v1/chat",
                "latency_ms": latency_ms,
                "risk_level": triage_result.risk_level.value,
                "emergency": triage_result.emergency,
            },
        )

        # Get appropriate disclaimer
        disclaimer = get_disclaimer(
            risk_level=triage_result.risk_level.value,
            emergency_detected=triage_result.emergency,
            has_red_flags=len(triage_result.red_flags) > 0,
        )

        symptom_analysis_obj = None
        if extracted_symptoms:
            symptom_analysis_obj = SymptomAnalysis(
                symptoms=[s.canonical_name for s in extracted_symptoms],
                severity_score=int(triage_result.severity_score) if triage_result.severity_score else 1,
                risk_level=triage_result.risk_level.value if hasattr(triage_result.risk_level, "value") else triage_result.risk_level,
                possible_conditions=doctor_recommendation.alternative_specialists + [doctor_recommendation.specialist] if doctor_recommendation else [],
                urgency_recommendation=triage_result.reasoning or "Seek standard medical care."
            )

        return ChatResponse(
            response=response_text,
            conversation_id=conversation_id,
            sources=result.get("sources", []),
            citations=result.get("citations", []),
            symptom_analysis=symptom_analysis_obj,
            detected_language=target_language,
            recommended_specialist=recommended_specialist,
            doctor_recommendation=doctor_recommendation,
            disclaimer=disclaimer.text if disclaimer else "This is not medical advice. Please consult a healthcare professional.",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error processing chat request: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Error processing chat request")


@router.post("/analyze-symptoms", response_model=ChatResponse)
async def analyze_symptoms(
    request: ChatRequest,
    rag_service: RAGService = Depends(get_rag_service),
    symptom_extractor: SymptomExtractionService = Depends(get_symptom_extraction_service),
    triage_service: TriageService = Depends(get_triage_service),
    doctor_service: DoctorRecommendationService = Depends(get_doctor_recommendation_service),
) -> ChatResponse:
    """Dedicated endpoint for symptom analysis."""
    try:
        if not request.symptoms and not request.message:
            raise HTTPException(status_code=400, detail="Either symptoms or message must be provided")

        # Check for prompt injection
        injection_check = check_prompt_injection(request.message or "")
        if injection_check.is_injection:
            raise HTTPException(status_code=400, detail="Prompt appears unsafe and was blocked")

        # Sanitize
        sanitized_message = sanitize_input(request.message or "")

        # Extract symptoms
        extracted_symptoms: List[ExtractedSymptom] = extract_symptoms(
            sanitized_message, 
            request.symptoms if request.symptoms else None
        )

        if not extracted_symptoms:
            return ChatResponse(
                response="I couldn't identify any specific symptoms in your message. Please provide more details about what you're experiencing.",
                conversation_id=request.conversation_id or str(uuid.uuid4()),
                symptom_analysis=None,
                recommended_specialist="General Physician",
            )

        # Safety evaluation
        safety_decision = evaluate_safety(
            text=sanitized_message,
            age=request.user_age,
            is_pregnant=request.user_pregnant or False,
        )

        # Triage
        triage_result: TriageResult = triage_symptoms(
            symptoms=extracted_symptoms,
            age=request.user_age,
            is_pregnant=request.user_pregnant or False,
            known_conditions=request.known_conditions,
            medications=request.medications,
            user_text=sanitized_message,
        )

        # RAG query
        result = rag_service.query_with_symptoms(
            sanitized_message,
            extracted_symptoms,
            triage_result,
        )

        # Doctor recommendation
        doctor_recommendation = doctor_service.recommend_detailed(
            [s.canonical_name for s in extracted_symptoms]
        )

        # Disclaimer
        disclaimer = get_disclaimer(
            risk_level=triage_result.risk_level.value,
            emergency_detected=triage_result.emergency,
            has_red_flags=len(triage_result.red_flags) > 0,
        )

        symptom_analysis_obj = None
        if extracted_symptoms:
            symptom_analysis_obj = SymptomAnalysis(
                symptoms=[s.canonical_name for s in extracted_symptoms],
                severity_score=int(triage_result.severity_score) if triage_result.severity_score else 1,
                risk_level=triage_result.risk_level.value if hasattr(triage_result.risk_level, "value") else triage_result.risk_level,
                possible_conditions=doctor_recommendation.alternative_specialists + [doctor_recommendation.specialist] if doctor_recommendation else [],
                urgency_recommendation=triage_result.reasoning or "Seek standard medical care."
            )

        return ChatResponse(
            response=result["response"],
            conversation_id=request.conversation_id or str(uuid.uuid4()),
            sources=result.get("sources", []),
            citations=result.get("citations", []),
            symptom_analysis=symptom_analysis_obj,
            recommended_specialist=doctor_recommendation.specialist,
            doctor_recommendation=doctor_recommendation,
            disclaimer=disclaimer.text if disclaimer else "This is not medical advice. Please consult a healthcare professional.",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error analyzing symptoms: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Error analyzing symptoms")


@router.get("/languages")
async def list_languages(
    translation_service: TranslationService = Depends(get_translation_service),
):
    """Return the list of supported languages."""
    return {
        "languages": [
            {"code": code, "name": name}
            for code, name in translation_service.supported_languages.items()
        ]
    }


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow(),
        "version": "1.0.0",
        "features": [
            "symptom_analysis",
            "rag",
            "medical_assistant",
            "cache",
            "session_persistence",
            "prompt_guard",
            "medical_safety",
            "triage",
        ],
    }


@router.get("/sessions")
async def list_sessions(
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    session_repository: SessionRepository = Depends(get_session_repository),
):
    """List recent conversation sessions for the authenticated user."""
    sessions = session_repository.list_user_sessions(user_id=current_user.id, limit=limit, offset=offset)
    return {"sessions": sessions, "total": len(sessions)}


@router.get("/sessions/{conversation_id}")
async def get_session_history(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    session_repository: SessionRepository = Depends(get_session_repository),
):
    messages = session_repository.get_messages(conversation_id)
    return {
        "conversation_id": conversation_id,
        "messages": [
            {
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at,
            }
            for message in messages
        ],
    }


@router.delete("/sessions/{conversation_id}")
async def delete_session(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    session_repository: SessionRepository = Depends(get_session_repository),
):
    """Delete a conversation session."""
    deleted = session_repository.delete_session(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation session not found")
    return {"success": True, "conversation_id": conversation_id}


@router.post("/chat/stream")
async def chat_stream(
    request_ctx: Request,
    request: ChatRequest,
    rag_service: RAGService = Depends(get_rag_service),
    session_repository: SessionRepository = Depends(get_session_repository),
    translation_service: TranslationService = Depends(get_translation_service),
    symptom_extractor: SymptomExtractionService = Depends(get_symptom_extraction_service),
    triage_service: TriageService = Depends(get_triage_service),
    doctor_service: DoctorRecommendationService = Depends(get_doctor_recommendation_service),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Server-Sent Events (SSE) streaming chat endpoint for real-time token rendering."""
    # Input validation & sanitization
    injection_check = check_prompt_injection(request.message)
    if injection_check.is_injection:
        raise HTTPException(status_code=400, detail="Prompt appears unsafe and was blocked")

    sanitized_message = sanitize_input(request.message)
    conversation_id = request.conversation_id or str(uuid.uuid4())
    user_id = current_user.id if current_user else None

    # Language handling
    input_language = translation_service.detect_language(sanitized_message)
    target_language = request.preferred_language or input_language
    normalized_message = (
        translation_service.translate_to_english(sanitized_message, input_language)
        if input_language != "en"
        else sanitized_message
    )

    # Symptom extraction & triage
    explicit_symptoms = request.symptoms or []
    extracted_symptoms: List[ExtractedSymptom] = extract_symptoms(
        normalized_message,
        explicit_symptoms if explicit_symptoms else None
    )

    triage_result: TriageResult = triage_symptoms(
        symptoms=extracted_symptoms,
        age=request.user_age,
        is_pregnant=request.user_pregnant or False,
        known_conditions=request.known_conditions,
        medications=request.medications,
        user_text=normalized_message,
    )

    doctor_recommendation = doctor_service.recommend_detailed(
        [s.canonical_name for s in extracted_symptoms]
    )

    disclaimer = get_disclaimer(
        risk_level=triage_result.risk_level.value,
        emergency_detected=triage_result.emergency,
        has_red_flags=len(triage_result.red_flags) > 0,
    )

    # Append user message immediately
    session_repository.append_message(
        conversation_id,
        "user",
        request.message,
        metadata={
            "language": input_language,
            "age": request.user_age,
            "pregnant": request.user_pregnant,
            "region": request.user_region,
        },
        user_id=user_id,
    )

    async def event_generator():
        # 1. Send metadata event (citations, triage, symptoms, etc.)
        initial_metadata = {
            "type": "metadata",
            "conversation_id": conversation_id,
            "extracted_symptoms": [s.canonical_name for s in extracted_symptoms],
            "triage_result": {
                "risk_level": triage_result.risk_level.value if hasattr(triage_result.risk_level, "value") else triage_result.risk_level,
                "urgency": triage_result.urgency.value if hasattr(triage_result.urgency, "value") else triage_result.urgency,
                "emergency": triage_result.emergency,
                "reasoning": triage_result.reasoning,
                "red_flags": triage_result.red_flags,
                "recommended_actions": triage_result.recommended_actions,
            },
            "doctor_recommendation": {
                "specialist": doctor_recommendation.specialist,
                "confidence": doctor_recommendation.confidence,
                "reasoning": doctor_recommendation.reasoning,
                "alternative_specialists": doctor_recommendation.alternative_specialists,
            } if doctor_recommendation else None,
            "disclaimer": disclaimer.text if disclaimer else "This is not medical advice.",
        }
        yield f"data: {json.dumps(initial_metadata)}\n\n"

        # 2. Stream tokens from RAG Service
        full_response_parts = []
        try:
            async for event_type, chunk in rag_service.stream_query_with_symptoms(
                normalized_message, extracted_symptoms, triage_result
            ):
                if event_type == "meta":
                    # Send citations
                    yield f"data: {json.dumps({'type': 'citations', 'citations': chunk.get('citations', []), 'sources': chunk.get('sources', [])})}\n\n"
                elif event_type == "token":
                    full_response_parts.append(chunk)
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"
        except Exception as e:
            logger.error("Error during streaming response: %s", e, exc_info=True)
            fallback_text = "I am providing general health information. Please consult a licensed healthcare professional for clinical advice."
            full_response_parts.append(fallback_text)
            yield f"data: {json.dumps({'type': 'token', 'content': fallback_text})}\n\n"

        full_response = "".join(full_response_parts)

        # 3. Append assistant message to session repository
        session_repository.append_message(
            conversation_id,
            "assistant",
            full_response,
            metadata={
                "risk_level": triage_result.risk_level.value,
                "emergency": triage_result.emergency,
                "symptoms": [s.canonical_name for s in extracted_symptoms],
                "specialist": doctor_recommendation.specialist if doctor_recommendation else "General Physician",
            },
            user_id=user_id,
        )

        # 4. Final done event
        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation_id, 'full_response': full_response})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")