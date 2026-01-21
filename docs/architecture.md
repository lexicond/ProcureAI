# Procure System Architecture

## Overview

Procure is a Government AI Procurement Intelligence System designed to prevent duplication and unnecessary tenders across UK Government. This document describes the technical architecture and design decisions.

## System Design Philosophy

### Core Principles

1. **Incremental Value**: Build MVP first, validate, then enhance
2. **Simplicity First**: Start with rule-based systems, add AI where it adds clear value
3. **Behavior Change Focus**: Design for stakeholder action, not just analysis
4. **Transparency**: Clear explanations for all classifications and recommendations
5. **Fail Gracefully**: Degrade to simpler methods if advanced features fail

## Architecture Layers

### 1. Data Ingestion Layer

**Purpose**: Fetch procurement tender data from external sources

**Components**:
- `OCDSClient`: Fetches data from Find a Tender API (OCDS format)
- Mock data generator for testing
- Data validation and normalization

**Design Decisions**:
- OCDS standard for compatibility with UK government procurement systems
- Mock data fallback for development and testing
- Retry logic with exponential backoff for resilience

### 2. Processing Layer

**Purpose**: Core intelligence processing pipeline

#### Component 1: FILTER

**Responsibility**: Identify AI-related tenders from all government procurement

**Implementation**:
```
1. Keyword Pre-filter (Fast)
   ↓ (if matches)
2. Semantic Classification (Claude)
   ↓
3. Category Assignment + Confidence Score
```

**Design Decisions**:
- Two-stage filtering (keyword → LLM) for cost efficiency
- Claude Haiku for classification (fast + accurate)
- Confidence scoring allows threshold-based filtering
- 7 AI categories aligned with government strategy

**Performance**:
- Keyword filter: < 1ms per tender
- LLM classification: ~500ms per tender
- Can process 1000 tenders in ~10 minutes

#### Component 2: ANALYSE

**Responsibility**: Detect duplicated and overlapping procurements

**Implementation**:
```
1. Generate Embeddings (TF-IDF)
   ↓
2. Calculate Pairwise Similarity
   ↓ (if > threshold)
3. LLM Verification (Claude)
   ↓
4. Create Duplication Alert
```

**Design Decisions**:
- TF-IDF embeddings for MVP (fast, no external dependencies)
- Three similarity thresholds: CRITICAL (0.95), HIGH (0.85), MEDIUM (0.70)
- LLM verification reduces false positives
- Claude Sonnet for analysis (better reasoning)

**Future Enhancement**:
- Replace TF-IDF with sentence-transformers or Claude embeddings
- Add clustering for multi-tender consolidation
- Temporal analysis (recurring similar tenders)

#### Component 5: INFORM

**Responsibility**: Alert stakeholders about intelligence

**Implementation**:
```
1. Route Alert (determine recipients)
   ↓
2. Format (Slack + Email)
   ↓
3. Send (with dry-run mode)
   ↓
4. Track Status
```

**Design Decisions**:
- Start with internal-only alerts (build trust)
- Dual channels: Slack (immediate) + Email (record)
- Dry-run mode for testing
- Rich formatting (Slack Block Kit, HTML email)

**Routing Logic**:
- CRITICAL/HIGH alerts → Deputy Director + Team
- MEDIUM alerts → Team only
- External alerts (future) → Department commercial contacts

### 3. Output Layer

**Channels**:
- Slack: Real-time alerts with rich formatting
- Email: Permanent record with HTML formatting
- CLI: Interactive analysis and reporting

## Data Models

### Tender Model

```python
class Tender:
    # Identity
    procurement_notice_id: str
    title: str
    description: str

    # Buyer
    buyer_organization: str
    buyer_category: Optional[str]

    # Financial
    value_high: Optional[float]
    value_low: Optional[float]
    award_value: Optional[float]

    # Dates
    publication_date: datetime
    submission_deadline: Optional[datetime]

    # Classification
    cpv_codes: List[str]
    ai_classification: Optional[ClassificationResult]

    # Supplier (if awarded)
    awarded_supplier: Optional[str]
```

### Alert Model

```python
class Alert:
    alert_id: str
    alert_type: AlertType  # DUPLICATION, CONSOLIDATION, etc.
    severity: AlertSeverity  # CRITICAL, HIGH, MEDIUM, LOW

    subject: str
    summary: str
    details: str
    recommendations: List[str]

    tenders: List[Tender]
    duplication_analysis: Optional[DuplicationAnalysis]
    estimated_savings: Optional[float]

    recipients: List[str]
    approved_for_external: bool
```

## LLM Integration Strategy

### Model Selection

| Use Case | Model | Rationale |
|----------|-------|-----------|
| Tender Classification | Claude Haiku | Fast, cost-effective, high accuracy |
| Duplication Verification | Claude Sonnet | Better reasoning, worth the cost |
| Briefing Generation | Claude Sonnet | Requires narrative synthesis |

### Prompt Engineering

**Classification Prompt Structure**:
```
1. Clear role definition
2. Structured input (title, description, CPV)
3. Explicit categories
4. JSON output format
5. Confidence scoring requirement
```

**Duplication Analysis Prompt Structure**:
```
1. Expert role (procurement strategy)
2. Tender A vs Tender B comparison
3. Structured questions (5-7 specific questions)
4. JSON output with reasoning
5. Savings calculation guidance
```

### Cost Management

**Strategies**:
1. Keyword pre-filtering reduces LLM calls by ~90%
2. Use Haiku for simple tasks (20x cheaper than Sonnet)
3. Batch processing where possible
4. Cache common prompts
5. Monitor token usage

**Estimated Monthly Costs** (1000 new tenders):
- Classification: ~$10 (most filtered by keywords)
- Duplication analysis: ~$20 (only on matches)
- Briefing generation: ~$5
- **Total: ~$35/month**

## Similarity Calculation

### Hybrid Approach

**Components** (weighted):
1. Semantic similarity (embeddings): 50%
2. Keyword overlap: 20%
3. Department match: 10%
4. CPV code overlap: 10%
5. Value similarity: 10%

**Rationale**:
- Semantic captures meaning beyond keywords
- Keyword overlap catches exact matches
- Different departments = higher duplication concern
- CPV overlap indicates similar procurement type
- Similar values suggest comparable scale

### Thresholds

| Score | Severity | Action |
|-------|----------|--------|
| 0.95+ | CRITICAL | Immediate alert, likely exact duplicate |
| 0.85-0.95 | HIGH | Alert for review, strong duplication signal |
| 0.70-0.85 | MEDIUM | Monitor, potential overlap |
| < 0.70 | LOW | No alert, track for trends |

## Security & Privacy

### Data Handling

- No persistent data storage (MVP is stateless)
- Tender data processed in memory only
- API keys via environment variables
- No credentials in code or logs

### Commercial Sensitivity

- Alert recipients controlled via configuration
- External alerts disabled by default (feature flag)
- Approval workflow for department outreach
- Redact sensitive details in logs

### Audit Trail

- All alerts logged with timestamps
- Recipient lists recorded
- Classification decisions tracked
- Failed alerts flagged for review

## Deployment Architecture (Future)

```
┌─────────────────┐
│   API Gateway   │
│  (Rate Limiting)│
└────────┬────────┘
         │
┌────────▼────────┐
│  Procure API    │
│  (FastAPI)      │
└────────┬────────┘
         │
    ┌────┴────┬────────────┬──────────┐
    │         │            │          │
┌───▼───┐ ┌──▼──┐  ┌─────▼─────┐ ┌──▼────┐
│Filter │ │Analyse│ │  Inform   │ │Ingest │
└───┬───┘ └──┬──┘  └─────┬─────┘ └───┬───┘
    │         │            │           │
    └─────────┴────────────┴───────────┘
                     │
            ┌────────▼─────────┐
            │   PostgreSQL     │
            │ (Tender History) │
            └──────────────────┘
```

### Scaling Considerations

**Current (MVP)**:
- Single-process CLI tool
- In-memory processing
- Manual execution

**Future (Production)**:
- Containerized (Docker)
- Scheduled jobs (Airflow/Cron)
- Horizontal scaling for analysis
- Database for historical data
- Message queue for async processing

## Development Workflow

### MVP Iteration Cycle

```
1. Fetch/Load Tenders
   ↓
2. Filter (identify AI tenders)
   ↓
3. Analyse (detect duplications)
   ↓
4. Generate Alerts
   ↓
5. Review Manually
   ↓
6. Refine Thresholds/Prompts
   ↓
7. Repeat
```

### Testing Strategy

1. **Unit Tests**: Individual components
2. **Integration Tests**: Full pipeline with mock data
3. **Sample Data Tests**: Realistic tender scenarios
4. **Manual Review**: Stakeholder validation
5. **A/B Testing**: Compare threshold settings

## Performance Characteristics

### Processing Speed

| Operation | Time | Notes |
|-----------|------|-------|
| Load 100 tenders | < 1s | JSON parsing |
| Keyword filter | < 100ms | All tenders |
| LLM classify 10 tenders | ~5s | Parallel if possible |
| Generate embeddings | ~1s | 100 tenders |
| Similarity calc | ~500ms | Pairwise for 100 |
| Duplication analysis | ~2s per pair | LLM call |
| Full pipeline (100 tenders) | ~30s | End to end |

### Bottlenecks

1. LLM API calls (mitigated by filtering)
2. Pairwise similarity O(n²) (acceptable for n < 1000)
3. Network latency for API (retry logic)

## Future Enhancements

### Phase 2: Visualization

- Interactive dashboard (React/Next.js)
- Trend charts (Plotly)
- Department heatmaps
- Supplier network graphs

### Phase 3: Quality Assessment

- Score against government guidance
- Identify missing transparency measures
- Check for realistic budgets/timelines
- Requires user research first

### Phase 4: Advanced Analytics

- Predictive modeling (forecast duplication risk)
- Anomaly detection (unusual patterns)
- Network analysis (supplier relationships)
- Recommendation engine (suggest alternatives)

## Technology Choices

### Why Claude?

- Best-in-class reasoning for complex tasks
- Strong structured output capabilities
- UK-friendly (data residency considerations)
- API reliability and support

### Why TF-IDF for MVP?

- No external dependencies
- Fast and deterministic
- Good enough for MVP validation
- Easy to upgrade later

### Why Python?

- Rich ML/AI ecosystem
- Team expertise
- Rapid prototyping
- Excellent libraries

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| False positive duplications | High - erodes trust | LLM verification, manual review initially |
| API rate limits | Medium - delays processing | Exponential backoff, request throttling |
| Stakeholder rejection | High - no adoption | Start internal-only, iterate based on feedback |
| Cost overruns (LLM) | Medium - budget impact | Keyword pre-filtering, monitoring, Haiku for simple tasks |
| Data quality issues | Medium - poor results | Validation, fallbacks, graceful degradation |

## Success Metrics

### Technical Metrics

- Classification accuracy > 90%
- False positive rate < 10%
- Processing time < 1 minute per 100 tenders
- System uptime > 99%

### Business Metrics

- Duplications detected per month
- Estimated savings identified
- Alert response rate
- Department coordination instances

---

**Document Version**: 1.0
**Last Updated**: 2024-01-21
**Author**: i.AI Opportunities Scan Team
