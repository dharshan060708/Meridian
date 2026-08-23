import logging
import base64
import mimetypes
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from pydantic import BaseModel
from typing import Optional

from ..services.face_analysis import FaceAnalysisService, FaceAnalysisResult

logger = logging.getLogger(__name__)
router = APIRouter()


class FaceAnalysisResponse(BaseModel):
    """Response model for face analysis."""
    face_detected: bool
    observations: list
    summary: str
    disclaimer: str
    limitations: list


@router.post("/face-analysis", response_model=FaceAnalysisResponse)
async def analyze_face(file: UploadFile = File(...)):
    """
    Analyze facial features for general wellness observations.
    
    IMPORTANT: This provides GENERAL WELLNESS OBSERVATIONS ONLY.
    It does NOT diagnose medical conditions from facial appearance.
    Facial analysis for medical diagnosis is NOT scientifically validated.
    
    File requirements:
    - Max size: 5MB
    - Formats: JPEG, PNG, WebP
    - Dimensions: 100x100 to 4096x4096
    - Clear, front-facing photo with good lighting
    """
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )
        
        # Read file
        image_bytes = await file.read()
        
        # Check file size
        if len(image_bytes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file"
            )
            
        if len(image_bytes) > 5 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File too large. Maximum size is 5MB."
            )
        
        # Determine MIME type
        mime_type = file.content_type
        if not mime_type:
            mime_type, _ = mimetypes.guess_type(file.filename)
        if not mime_type:
            mime_type = "image/jpeg"
            
        if mime_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Unsupported file type. Only JPEG, PNG, and WebP are allowed."
            )
        
        # Convert to base64 for service
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")
        
        # Run analysis
        service = FaceAnalysisService()
        result = service.analyze(image_base64, mime_type)
        
        if not result.face_detected:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.summary or "No face detected in the image. Please upload a clear, front-facing photo with good lighting."
            )
        
        return FaceAnalysisResponse(
            face_detected=result.face_detected,
            observations=result.observations,
            summary=result.summary,
            disclaimer=result.disclaimer,
            limitations=result.limitations,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Face analysis error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error analyzing face image"
        )


@router.get("/face-analysis/info")
async def face_analysis_info():
    """Get information about face analysis capabilities and limitations."""
    return {
        "service": "Face Analysis",
        "purpose": "General wellness observations from facial images",
        "capabilities": [
            "Face detection",
            "Basic eye area brightness observation",
            "Basic skin tone color analysis (HSV)",
            "Rough facial symmetry index",
        ],
        "limitations": [
            "NOT a medical diagnostic tool",
            "Facial appearance CANNOT reliably diagnose diseases",
            "Results are NOT clinically validated",
            "High rate of false positives and false negatives",
            "Lighting, camera, and image quality significantly affect results",
            "Does not account for skin tone, ethnicity, age variation",
        ],
        "requirements": {
            "max_file_size_mb": 5,
            "allowed_formats": ["jpeg", "png", "webp"],
            "min_dimensions": "100x100",
            "max_dimensions": "4096x4096",
            "recommended": "Clear, front-facing photo with good, even lighting",
        },
        "disclaimer": (
            "This service provides GENERAL WELLNESS OBSERVATIONS ONLY. "
            "It is NOT a medical diagnostic tool. Facial appearance CANNOT "
            "reliably diagnose medical conditions. Always consult a qualified "
            "healthcare professional for any health concerns."
        ),
    }