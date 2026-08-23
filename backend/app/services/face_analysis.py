"""Face analysis service with proper validation and clear limitations.

IMPORTANT: This service provides GENERAL WELLNESS OBSERVATIONS ONLY.
It does NOT diagnose medical conditions from facial appearance.
Facial analysis for medical diagnosis is NOT scientifically validated.
"""
import base64
import logging
from dataclasses import dataclass
from typing import Dict, List, Optional
import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import mediapipe as mp
except ImportError:
    mp = None

logger = logging.getLogger(__name__)


@dataclass
class FaceAnalysisResult:
    """Structured result for face analysis."""
    face_detected: bool
    observations: List[Dict[str, any]]
    summary: str
    disclaimer: str
    limitations: List[str]


@dataclass
class FaceAnalysisService:
    """
    Analyzes facial features for general wellness observations.
    
    LIMITATIONS:
    - NOT a medical diagnostic tool
    - Facial appearance CANNOT reliably diagnose diseases
    - Results are general observations only
    - Always consult healthcare professionals for medical concerns
    - False positives and false negatives are common
    """
    
    # Maximum file size (5MB)
    MAX_FILE_SIZE = 5 * 1024 * 1024
    
    # Allowed MIME types
    ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
    
    # Maximum image dimensions
    MAX_DIMENSIONS = (4096, 4096)
    
    # Minimum image dimensions
    MIN_DIMENSIONS = (100, 100)
    
    def __post_init__(self):
        """Validate dependencies on initialization."""
        self._cv2_available = cv2 is not None
        self._mp_available = mp is not None
    
    def validate_image(self, image_bytes: bytes, mime_type: str) -> Optional[str]:
        """Validate uploaded image. Returns error message if invalid."""
        # Check file size
        if len(image_bytes) > self.MAX_FILE_SIZE:
            return f"File too large. Maximum size: {self.MAX_FILE_SIZE // (1024*1024)}MB"
        
        # Check MIME type
        if mime_type not in self.ALLOWED_MIME_TYPES:
            return f"Unsupported file type. Allowed: {', '.join(self.ALLOWED_MIME_TYPES)}"
        
        # Check if OpenCV is available
        if not self._cv2_available:
            return "Image processing unavailable: OpenCV not installed"
        
        # Try to decode and check dimensions
        try:
            np_array = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
            if image is None:
                return "Invalid image format or corrupted file"
            
            h, w = image.shape[:2]
            if w > self.MAX_DIMENSIONS[0] or h > self.MAX_DIMENSIONS[1]:
                return f"Image too large. Maximum dimensions: {self.MAX_DIMENSIONS[0]}x{self.MAX_DIMENSIONS[1]}"
            
            if w < self.MIN_DIMENSIONS[0] or h < self.MIN_DIMENSIONS[1]:
                return f"Image too small. Minimum dimensions: {self.MIN_DIMENSIONS[0]}x{self.MIN_DIMENSIONS[1]}"
            
        except Exception as e:
            logger.error(f"Image validation error: {e}")
            return "Could not process image"
        
        return None
    
    def analyze(self, image_base64: str, mime_type: str = "image/jpeg") -> FaceAnalysisResult:
        """
        Main function — takes a base64 image string, returns wellness observations.
        
        Returns structured observations with clear disclaimers and limitations.
        """
        # Decode base64
        try:
            image_bytes = base64.b64decode(image_base64)
        except Exception as e:
            logger.error(f"Base64 decode error: {e}")
            return self._error_result("Invalid base64 encoding")
        
        # Validate image
        validation_error = self.validate_image(image_bytes, mime_type)
        if validation_error:
            return self._error_result(validation_error)
        
        # Decode image
        np_array = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
        
        if image is None:
            return self._error_result("Could not decode image")
        
        # Convert BGR to RGB for Mediapipe
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Detect face
        face_detected, landmarks = self._detect_face(image_rgb)
        
        if not face_detected:
            return FaceAnalysisResult(
                face_detected=False,
                observations=[],
                summary="No face detected in the image. Please upload a clear, front-facing photo with good lighting.",
                disclaimer=self._get_disclaimer(),
                limitations=self._get_limitations(),
            )
        
        # Run general wellness observations (NOT medical diagnosis)
        observations = []
        observations.extend(self._observe_eye_area(image, landmarks))
        observations.extend(self._observe_skin_tone(image, landmarks))
        observations.extend(self._observe_facial_symmetry(image, landmarks))
        
        # Build summary
        summary = self._build_summary(observations)
        
        return FaceAnalysisResult(
            face_detected=True,
            observations=observations,
            summary=summary,
            disclaimer=self._get_disclaimer(),
            limitations=self._get_limitations(),
        )
    
    def _detect_face(self, image_rgb):
        """Returns (face_detected: bool, landmarks or None)"""
        if self._mp_available:
            mp_face_mesh = mp.solutions.face_mesh
            with mp_face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5
            ) as face_mesh:
                results = face_mesh.process(image_rgb)
                if results.multi_face_landmarks:
                    return True, results.multi_face_landmarks[0]
        
        # Fallback to OpenCV Haar Cascade
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        return len(faces) > 0, None
    
    def _observe_eye_area(self, image_bgr, landmarks) -> List[Dict]:
        """General observations about eye area - NOT medical diagnosis."""
        observations = []
        
        try:
            h, w = image_bgr.shape[:2]
            
            if landmarks:
                lm = landmarks.landmark
                # Get eye regions using landmarks
                # Left eye: 33, 133, 159, 145
                # Right eye: 362, 263, 386, 374
                pad = 15
                
                left_eye = image_bgr[
                    max(0, int(lm[159].y * h) - pad): min(h, int(lm[145].y * h) + pad),
                    max(0, int(lm[33].x * w) - pad): min(w, int(lm[133].x * w) + pad)
                ]
                right_eye = image_bgr[
                    max(0, int(lm[386].y * h) - pad): min(h, int(lm[374].y * h) + pad),
                    max(0, int(lm[362].x * w) - pad): min(w, int(lm[263].x * w) + pad)
                ]
                
                eye_regions = [r for r in [left_eye, right_eye] if r.size > 0]
            else:
                # Fallback to approximate regions
                eye_regions = [image_bgr[
                    int(0.25 * h): int(0.45 * h),
                    int(0.20 * w): int(0.80 * w)
                ]]
            
            # General brightness/color observation
            for idx, eye in enumerate(eye_regions):
                if eye.size > 0:
                    # Simple brightness observation
                    gray_eye = cv2.cvtColor(eye, cv2.COLOR_BGR2GRAY)
                    brightness = float(np.mean(gray_eye))
                    
                    observations.append({
                        "feature": f"eye_area_{idx}",
                        "observation": f"Eye area brightness: {brightness:.0f}/255",
                        "note": "Brightness varies with lighting, not a medical indicator",
                        "confidence": 0.3,
                    })
        
        except Exception as e:
            logger.error(f"Eye area observation error: {e}")
        
        return observations
    
    def _observe_skin_tone(self, image_bgr, landmarks) -> List[Dict]:
        """General skin tone observations - NOT medical diagnosis."""
        observations = []
        
        try:
            h, w = image_bgr.shape[:2]
            
            if landmarks:
                lm = landmarks.landmark
                # Cheek landmarks
                left_cheek = (int(lm[187].x * w), int(lm[187].y * h))
                right_cheek = (int(lm[411].x * w), int(lm[411].y * h))
                pad = 25
                
                regions = []
                for cheek in [left_cheek, right_cheek]:
                    region = image_bgr[
                        max(0, cheek[1] - pad): min(h, cheek[1] + pad),
                        max(0, cheek[0] - pad): min(w, cheek[0] + pad)
                    ]
                    if region.size > 0:
                        regions.append(region)
            else:
                # Fallback
                regions = [image_bgr[
                    int(0.40 * h): int(0.65 * h),
                    int(0.25 * w): int(0.75 * w)
                ]]
            
            for idx, region in enumerate(regions):
                if region.size > 0:
                    hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
                    avg_hue = float(np.mean(hsv[:, :, 0]))
                    avg_saturation = float(np.mean(hsv[:, :, 1]))
                    avg_value = float(np.mean(hsv[:, :, 2]))
                    
                    observations.append({
                        "feature": f"skin_tone_{idx}",
                        "observation": f"Skin tone (HSV): H={avg_hue:.0f}, S={avg_saturation:.0f}, V={avg_value:.0f}",
                        "note": "Skin tone varies significantly with lighting, ethnicity, and camera settings. NOT a medical indicator.",
                        "confidence": 0.2,
                    })
        
        except Exception as e:
            logger.error(f"Skin tone observation error: {e}")
        
        return observations
    
    def _observe_facial_symmetry(self, image_bgr, landmarks) -> List[Dict]:
        """General facial symmetry observation - NOT medical diagnosis."""
        observations = []
        
        if not landmarks:
            return observations
        
        try:
            h, w = image_bgr.shape[:2]
            lm = landmarks.landmark
            
            # Compare left/right facial landmarks
            # This is a VERY rough approximation, not clinical assessment
            left_points = [lm[i] for i in [33, 133, 159, 145, 187, 61, 291]]
            right_points = [lm[i] for i in [362, 263, 386, 374, 411, 291, 61]]
            
            # Very basic symmetry check (not clinically valid)
            left_x = np.mean([p.x for p in left_points])
            right_x = np.mean([p.x for p in right_points])
            
            # Normalize by face width
            face_left = min(p.x for p in [lm[234], lm[454]])  # Face edges
            face_right = max(p.x for p in [lm[234], lm[454]])
            face_width = face_right - face_left
            
            if face_width > 0:
                asymmetry = abs(left_x - right_x) / face_width
                
                observations.append({
                    "feature": "facial_symmetry",
                    "observation": f"Rough facial landmark asymmetry index: {asymmetry:.3f}",
                    "note": "Facial asymmetry is normal in all humans. This is NOT a clinical assessment. Many factors affect landmark detection accuracy.",
                    "confidence": 0.1,
                })
        
        except Exception as e:
            logger.error(f"Facial symmetry observation error: {e}")
        
        return observations
    
    def _build_summary(self, observations: List[Dict]) -> str:
        """Build human-readable summary."""
        if not observations:
            return "Face detected. No specific observations generated."
        
        parts = ["Face detected. General wellness observations:"]
        for obs in observations:
            parts.append(f"• {obs['observation']} — {obs['note']}")
        
        return "\n".join(parts)
    
    def _get_disclaimer(self) -> str:
        """Get standard medical disclaimer."""
        return (
            "⚠️ IMPORTANT: This analysis provides GENERAL WELLNESS OBSERVATIONS ONLY. "
            "It is NOT a medical diagnostic tool. Facial appearance CANNOT reliably "
            "diagnose medical conditions. These observations are based on basic image "
            "processing and are NOT clinically validated. Always consult a qualified "
            "healthcare professional for any health concerns."
        )
    
    def _get_limitations(self) -> List[str]:
        """Get list of limitations."""
        return [
            "Facial analysis for medical diagnosis is NOT scientifically validated",
            "Results are general image processing observations only",
            "Lighting, camera angle, image quality significantly affect results",
            "Skin tone, ethnicity, age, and individual variation are not accounted for",
            "False positives and false negatives are very common",
            "This tool does not replace professional medical evaluation",
            "No medical conditions can be diagnosed from facial photographs alone",
        ]
    
    def _error_result(self, message: str) -> FaceAnalysisResult:
        """Create error result with disclaimer."""
        return FaceAnalysisResult(
            face_detected=False,
            observations=[],
            summary=message,
            disclaimer=self._get_disclaimer(),
            limitations=self._get_limitations(),
        )