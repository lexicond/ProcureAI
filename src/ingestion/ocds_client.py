"""
Client for interacting with Find a Tender API (OCDS).

Fetches government procurement tender data from the UK's Find a Tender service
using the Open Contracting Data Standard (OCDS) format.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.models.tender import Tender, NoticeType

logger = logging.getLogger(__name__)


class OCDSClient:
    """
    Client for Find a Tender API (OCDS compliant).
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        """
        Initialize OCDS client.

        Args:
            base_url: Base URL for API (defaults to settings)
            api_key: API key if required (defaults to settings)
        """
        self.base_url = base_url or settings.ocds_api_base_url
        self.api_key = api_key or settings.ocds_api_key
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()

        # Set up headers
        self.session.headers.update({
            'User-Agent': 'Procure/0.1.0 (i.AI Government Procurement Intelligence)',
            'Accept': 'application/json',
        })

        if self.api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}'
            })

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def _make_request(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Make an API request with retry logic.

        Args:
            endpoint: API endpoint
            params: Query parameters

        Returns:
            JSON response

        Raises:
            requests.RequestException: If request fails after retries
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        self.logger.debug(f"Making request to {url} with params {params}")

        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            self.logger.error(f"API request failed: {e}")
            raise

    def fetch_tenders(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        notice_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Fetch tenders published within date range.

        Args:
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            notice_type: Type of notice to filter
            limit: Maximum number of results
            offset: Pagination offset

        Returns:
            List of tender records
        """
        params = {
            'limit': limit,
            'offset': offset,
        }

        if start_date:
            params['publishedFrom'] = start_date.strftime('%Y-%m-%d')

        if end_date:
            params['publishedTo'] = end_date.strftime('%Y-%m-%d')

        if notice_type:
            params['noticeType'] = notice_type

        try:
            # Note: This is a mock endpoint - adjust based on actual API
            response = self._make_request('releases', params=params)

            # Extract releases from OCDS format
            releases = response.get('releases', [])

            self.logger.info(
                f"Fetched {len(releases)} tenders from {start_date} to {end_date}"
            )

            return releases

        except Exception as e:
            self.logger.error(f"Failed to fetch tenders: {e}")
            # Return empty list on error for graceful degradation
            return []

    def fetch_recent_tenders(self, hours: int = 24) -> List[Dict[str, Any]]:
        """
        Fetch tenders published in the last N hours.

        Args:
            hours: Number of hours to look back

        Returns:
            List of tender records
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(hours=hours)

        return self.fetch_tenders(start_date=start_date, end_date=end_date)

    def parse_ocds_release(self, release: Dict[str, Any]) -> Optional[Tender]:
        """
        Parse an OCDS release into a Tender object.

        Args:
            release: OCDS release data

        Returns:
            Tender object or None if parsing fails
        """
        try:
            # Extract tender data from OCDS format
            # This is a simplified parsing - adjust based on actual OCDS structure

            tender_data = release.get('tender', {})
            buyer = release.get('buyer', {})
            awards = release.get('awards', [])

            # Basic information
            parsed = {
                'procurement_notice_id': release.get('id', ''),
                'title': tender_data.get('title', ''),
                'description': tender_data.get('description', ''),
                'data_source': 'Find a Tender',
            }

            # Notice type
            notice_type = release.get('tag', [''])[0] if release.get('tag') else ''
            if 'award' in notice_type.lower():
                parsed['notice_type'] = NoticeType.AWARD_NOTICE
            elif 'contract' in notice_type.lower():
                parsed['notice_type'] = NoticeType.CONTRACT_NOTICE
            else:
                parsed['notice_type'] = NoticeType.OTHER

            # Buyer information
            parsed['buyer_organization'] = buyer.get('name', '')
            if 'address' in buyer:
                addr = buyer['address']
                parsed['buyer_address'] = addr.get('streetAddress', '')
                parsed['buyer_town'] = addr.get('locality', '')
                parsed['buyer_county'] = addr.get('region', '')
                parsed['buyer_postcode'] = addr.get('postalCode', '')
                parsed['buyer_region'] = addr.get('region', '')

            # Financial information
            if 'value' in tender_data:
                value = tender_data['value']
                parsed['value_high'] = value.get('amount')
                parsed['currency'] = value.get('currency', 'GBP')

            # Dates
            if 'date' in release:
                parsed['publication_date'] = release['date']

            if 'tenderPeriod' in tender_data:
                period = tender_data['tenderPeriod']
                if 'endDate' in period:
                    parsed['submission_deadline'] = period['endDate']

            if 'contractPeriod' in tender_data:
                period = tender_data['contractPeriod']
                if 'startDate' in period:
                    parsed['contract_start_date'] = period['startDate']
                if 'endDate' in period:
                    parsed['contract_end_date'] = period['endDate']

            # CPV codes
            if 'classification' in tender_data:
                classification = tender_data['classification']
                parsed['cpv_codes'] = [classification.get('id', '')]
                parsed['cpv_descriptions'] = [classification.get('description', '')]

            # Additional classifications
            if 'additionalClassifications' in tender_data:
                for cls in tender_data['additionalClassifications']:
                    parsed['cpv_codes'].append(cls.get('id', ''))
                    parsed['cpv_descriptions'].append(cls.get('description', ''))

            # Award information (if award notice)
            if awards:
                award = awards[0]  # Take first award
                if 'value' in award:
                    parsed['award_value'] = award['value'].get('amount')
                if 'date' in award:
                    parsed['date_awarded'] = award['date']
                if 'suppliers' in award and award['suppliers']:
                    supplier = award['suppliers'][0]
                    parsed['awarded_supplier'] = supplier.get('name', '')

            # Contract characteristics
            parsed['suitable_for_sme'] = tender_data.get('suitability', {}).get('sme', False)
            parsed['framework_agreement'] = 'framework' in tender_data.get('procurementMethod', '').lower()

            # Store raw data
            parsed['raw_data'] = release

            # Create Tender object
            return Tender(**parsed)

        except Exception as e:
            self.logger.error(f"Failed to parse OCDS release: {e}")
            self.logger.debug(f"Release data: {release}")
            return None

    def fetch_and_parse_tenders(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        notice_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Tender]:
        """
        Fetch and parse tenders into Tender objects.

        Args:
            start_date: Start date for filter
            end_date: End date for filter
            notice_type: Notice type filter
            limit: Maximum results

        Returns:
            List of Tender objects
        """
        releases = self.fetch_tenders(
            start_date=start_date,
            end_date=end_date,
            notice_type=notice_type,
            limit=limit
        )

        tenders = []
        for release in releases:
            tender = self.parse_ocds_release(release)
            if tender:
                tenders.append(tender)

        self.logger.info(f"Parsed {len(tenders)} tenders from {len(releases)} releases")

        return tenders


def fetch_mock_tenders(count: int = 10) -> List[Tender]:
    """
    Generate mock tender data for testing when API is not available.

    Args:
        count: Number of mock tenders to generate

    Returns:
        List of mock Tender objects
    """
    import random
    from datetime import datetime, timedelta

    mock_tenders = []

    departments = [
        "Department for Transport",
        "Met Office (DSIT ALB)",
        "Department for Education",
        "Ministry of Defence",
        "Home Office",
        "Department of Health and Social Care",
    ]

    ai_projects = [
        ("Machine Learning Platform", "Deployment of ML operations platform including model training and monitoring"),
        ("AI Chatbot Service", "Development of conversational AI assistant for citizen services"),
        ("Computer Vision System", "Implementation of computer vision for automated document processing"),
        ("Predictive Analytics Tool", "AI-powered predictive analytics for demand forecasting"),
        ("Natural Language Processing", "NLP system for automated text analysis and classification"),
        ("Azure Cloud Services", "Cloud computing services including AI/ML capabilities and data storage"),
    ]

    for i in range(count):
        title, description = random.choice(ai_projects)
        dept = random.choice(departments)

        tender = Tender(
            procurement_notice_id=f"MOCK-{i+1:04d}",
            title=f"{title} - {dept}",
            description=description,
            notice_type=NoticeType.CONTRACT_NOTICE,
            buyer_organization=dept,
            value_high=random.randint(100000, 5000000),
            currency="GBP",
            publication_date=datetime.now() - timedelta(days=random.randint(0, 30)),
            cpv_codes=["72000000"],  # IT services
            data_source="Mock Data"
        )

        mock_tenders.append(tender)

    return mock_tenders
