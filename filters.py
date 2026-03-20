import json
import logging
from typing import Dict, Any, List
from profanity_check import predict_prob

logger = logging.getLogger(__name__)


class ToxicityFilter:
    """Filter to detect and reject Toxic/Hate Speech using alt-profanity-check."""

    def __init__(self):
        logger.info("Toxicity filter initialized with alt-profanity-check")

    def _extract_strings(self, data: Any) -> List[str]:
        """Recursively extract all string values from a dictionary or list."""
        strings = []
        if isinstance(data, dict):
            for value in data.values():
                strings.extend(self._extract_strings(value))
        elif isinstance(data, list):
            for item in data:
                strings.extend(self._extract_strings(item))
        elif isinstance(data, str):
            strings.append(data)
        return strings

    def should_reject(self, params: Dict[str, Any], confidence_threshold: float = 0.7) -> bool:
        """
        Determine if params should be rejected due to Toxicity.

        Args:
            params: The parameters to analyze
            confidence_threshold: Minimum confidence score to consider text toxic. Default is 0.7.

        Returns:
            True if params should be rejected, False otherwise
        """
        if not params:
            return False

        strings_to_check = self._extract_strings(params)
        
        # Check individual string values
        for text in strings_to_check:
            if len(text.strip()) < 3:
                continue
                
            # predict_prob gives the model's certainty that a string is toxic
            prob = predict_prob([text])[0]
            if prob >= confidence_threshold:
                logger.warning(f"Rejecting request due to Toxicity (confidence: {prob:.2f}) in text: {text[:50]}...")
                return True

        # Fallback: check original JSON payload as a whole string (catches properties constructed via nested fields)
        params_text = json.dumps(params, ensure_ascii=False)
        overall_prob = predict_prob([params_text])[0]
        if overall_prob >= confidence_threshold:
            logger.warning(f"Rejecting request due to overall payload Toxicity (confidence: {overall_prob:.2f})")
            return True

        return False


# Singleton instance
toxicity_filter = ToxicityFilter()
