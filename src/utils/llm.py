"""
Utilities for interacting with Claude API (Anthropic).

Provides wrappers for common LLM operations including classification,
analysis, and structured output generation.
"""

import json
import logging
from typing import Optional, Dict, Any, List
from anthropic import Anthropic, APIError
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings

logger = logging.getLogger(__name__)


class ClaudeClient:
    """
    Wrapper for Anthropic Claude API with retry logic and structured outputs.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Claude client.

        Args:
            api_key: Anthropic API key (defaults to settings)
        """
        self.api_key = api_key or settings.anthropic_api_key
        self.client = Anthropic(api_key=self.api_key)
        self.logger = logging.getLogger(__name__)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def complete(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system: Optional[str] = None,
    ) -> str:
        """
        Generate a completion from Claude.

        Args:
            prompt: User prompt
            model: Model to use (defaults to settings)
            max_tokens: Maximum tokens (defaults to settings)
            temperature: Temperature (defaults to settings)
            system: System prompt

        Returns:
            Generated text
        """
        model = model or settings.llm_model_analysis
        max_tokens = max_tokens or settings.llm_max_tokens
        temperature = temperature if temperature is not None else settings.llm_temperature

        try:
            self.logger.debug(f"Calling Claude with model={model}, max_tokens={max_tokens}")

            response = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system if system else [],
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # Extract text from response
            result = response.content[0].text
            self.logger.debug(f"Claude response: {result[:200]}...")

            return result

        except APIError as e:
            self.logger.error(f"Claude API error: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error calling Claude: {e}")
            raise

    def complete_json(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a JSON completion from Claude.

        Automatically adds instructions to return valid JSON and parses the response.

        Args:
            prompt: User prompt
            model: Model to use
            max_tokens: Maximum tokens
            temperature: Temperature
            system: System prompt

        Returns:
            Parsed JSON object
        """
        # Add JSON formatting instructions
        json_prompt = f"""{prompt}

IMPORTANT: Respond with valid JSON only. Do not include any text before or after the JSON object.
Your response must be parseable by json.loads()."""

        response = self.complete(
            prompt=json_prompt,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system
        )

        # Extract JSON from response (handle markdown code blocks)
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        elif response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]

        response = response.strip()

        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON response: {response[:500]}")
            self.logger.error(f"JSON decode error: {e}")
            raise ValueError(f"Invalid JSON response from Claude: {e}")

    def classify_tender(
        self,
        title: str,
        description: str,
        cpv_codes: List[str],
        categories: List[str]
    ) -> Dict[str, Any]:
        """
        Classify a tender as AI-related or not.

        Args:
            title: Tender title
            description: Tender description
            cpv_codes: CPV codes
            categories: List of AI categories to choose from

        Returns:
            Classification result as dict
        """
        prompt = f"""Analyze this government procurement tender and determine if it involves
artificial intelligence, machine learning, or AI-enabled capabilities.

TENDER DETAILS:
Title: {title}

Description: {description}

CPV Codes: {', '.join(cpv_codes) if cpv_codes else 'None provided'}

CLASSIFICATION CATEGORIES:
{chr(10).join(f'- {cat}' for cat in categories)}

ANALYSIS REQUIRED:
1. Determine if this tender is AI-related (true/false)
2. Select the PRIMARY category that best fits this tender
3. Identify any secondary categories that also apply
4. Provide a confidence score (0.0 to 1.0) for your classification
5. Explain your reasoning

RESPONSE FORMAT (JSON):
{{
    "is_ai_related": true or false,
    "category": "Primary Category Name",
    "secondary_categories": ["Category 1", "Category 2"],
    "confidence": 0.95,
    "reasoning": "Brief explanation of why this is/isn't AI-related and the category choice"
}}"""

        system_prompt = """You are an expert in government procurement and artificial intelligence
technology. Your role is to accurately classify procurement tenders based on their AI content
and relevance to the AI Opportunities Action Plan categories."""

        return self.complete_json(
            prompt=prompt,
            model=settings.llm_model_classification,
            system=system_prompt
        )

    def analyze_duplication(
        self,
        tender_a: Dict[str, Any],
        tender_b: Dict[str, Any],
        similarity_score: float
    ) -> Dict[str, Any]:
        """
        Analyze if two tenders are duplicative.

        Args:
            tender_a: First tender data
            tender_b: Second tender data
            similarity_score: Pre-calculated similarity score

        Returns:
            Duplication analysis as dict
        """
        prompt = f"""Compare these two government AI procurement tenders and assess if they
represent duplicated effort that could be consolidated.

TENDER A:
Department: {tender_a.get('buyer_organization', 'Unknown')}
Title: {tender_a.get('title', 'N/A')}
Description: {tender_a.get('description', 'N/A')[:1000]}
Value: £{tender_a.get('value_high', tender_a.get('value_low', 0)):,.0f}
Publication Date: {tender_a.get('publication_date', 'N/A')}
AI Category: {tender_a.get('ai_category', 'N/A')}

TENDER B:
Department: {tender_b.get('buyer_organization', 'Unknown')}
Title: {tender_b.get('title', 'N/A')}
Description: {tender_b.get('description', 'N/A')[:1000]}
Value: £{tender_b.get('value_high', tender_b.get('value_low', 0)):,.0f}
Publication Date: {tender_b.get('publication_date', 'N/A')}
AI Category: {tender_b.get('ai_category', 'N/A')}

SEMANTIC SIMILARITY SCORE: {similarity_score:.3f}

ANALYSIS REQUIRED:
1. Are these procuring the same or highly similar capabilities?
2. Could these be consolidated into a single procurement?
3. What are the potential savings from consolidation?
4. What are the barriers to consolidation (e.g., timing, specific requirements)?
5. Overall duplication risk score (0-100, where 100 = definitely duplicate)

RESPONSE FORMAT (JSON):
{{
    "is_duplicate": true or false,
    "similarity_score": {similarity_score},
    "same_capability": true or false,
    "can_consolidate": true or false,
    "consolidation_barriers": ["barrier 1", "barrier 2"],
    "potential_savings": 500000.0,
    "duplication_risk_score": 85,
    "reasoning": "Detailed explanation of the duplication assessment",
    "recommendations": ["recommendation 1", "recommendation 2"]
}}"""

        system_prompt = """You are an expert in government procurement strategy and
consolidation. You identify opportunities to reduce duplication and achieve cost savings
across government."""

        return self.complete_json(
            prompt=prompt,
            model=settings.llm_model_analysis,
            system=system_prompt
        )

    def generate_briefing_summary(
        self,
        week_data: Dict[str, Any],
        alerts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate executive summary for weekly briefing.

        Args:
            week_data: Weekly statistics and data
            alerts: List of alerts from the week

        Returns:
            Briefing content as dict
        """
        prompt = f"""Generate an executive briefing summary for government AI procurement
intelligence for the week.

WEEKLY STATISTICS:
- Total tenders published: {week_data.get('total_tenders', 0)}
- AI-related tenders: {week_data.get('ai_tenders', 0)}
- Total estimated value: £{week_data.get('total_value', 0):,.0f}
- Duplications detected: {week_data.get('duplications_detected', 0)}

TOP CATEGORIES:
{chr(10).join(f"- {cat.get('name', 'Unknown')}: {cat.get('count', 0)} tenders"
             for cat in week_data.get('top_categories', [])[:5])}

TOP DEPARTMENTS:
{chr(10).join(f"- {dept.get('name', 'Unknown')}: {dept.get('count', 0)} tenders"
             for dept in week_data.get('top_departments', [])[:5])}

CRITICAL ALERTS:
{chr(10).join(f"- {alert.get('subject', 'Unknown')}"
             for alert in alerts[:5])}

ANALYSIS REQUIRED:
1. Write a 2-3 paragraph executive summary highlighting the most important trends and insights
2. Identify 3-5 key insights from the data
3. Provide 3-5 recommended actions for senior leadership

RESPONSE FORMAT (JSON):
{{
    "executive_summary": "2-3 paragraph summary...",
    "key_insights": ["insight 1", "insight 2", "insight 3"],
    "recommended_actions": ["action 1", "action 2", "action 3"]
}}"""

        system_prompt = """You are a senior government procurement analyst preparing briefings
for executive leadership. Your summaries are concise, actionable, and focused on strategic
impact."""

        return self.complete_json(
            prompt=prompt,
            model=settings.llm_model_analysis,
            system=system_prompt
        )


# Global client instance
_claude_client: Optional[ClaudeClient] = None


def get_claude_client() -> ClaudeClient:
    """Get or create global Claude client instance."""
    global _claude_client
    if _claude_client is None:
        _claude_client = ClaudeClient()
    return _claude_client
