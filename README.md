# Procure: Government AI Procurement Intelligence System

**Prevent duplication and unnecessary tenders across UK Government by identifying overlapping procurements, poor tender choices, and opportunities for consolidation.**

Procure transforms government procurement transparency, maximizing purchasing power and reducing taxpayer costs through AI-powered intelligence.

---

## 🎯 Mission

Position the i.AI Opportunities Scan team as the central intelligence hub for all AI and technology procurement across government, enabling proactive coordination and strategic decision-making.

## 🚀 Quick Start

### 🤖 Option 1: Automated Slack Bot (Recommended)

**Monitor tenders 24/7 and post to Slack automatically!**

1. **Create Slack App**: Get bot token from [api.slack.com/apps](https://api.slack.com/apps)
2. **Setup GitHub Actions**: Add `ANTHROPIC_API_KEY` and `SLACK_BOT_TOKEN` as secrets
3. **Done**: Bot runs automatically every day + weekly briefings

**What you get**:
- 🔍 Daily tender posts to `#procure-alerts`
- 🚨 Real-time duplication alerts
- 📊 Weekly intelligence briefings
- 💰 Automatic savings calculations

👉 **[Full Slack bot setup →](SLACK_BOT_SETUP.md)** (30 minutes)

### 📱 Option 2: Deploy to Railway (Test on iPhone/Mobile)

**Fastest way to test from any device!**

1. **Deploy**: Go to [Railway.app](https://railway.app) → New Project → Deploy from GitHub
2. **Configure**: Add `ANTHROPIC_API_KEY` in Variables tab
3. **Access**: Get your URL and open on any device (iPhone, Android, laptop)

👉 **[Full deployment guide →](DEPLOY.md)**

### 💻 Option 3: Run Locally

```bash
# Clone the repository
git clone https://github.com/i-dot-ai/procure.git
cd procure

# Set up Python environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Run CLI
python scripts/run_analysis.py --sample

# OR run web interface
python app.py
# Open http://localhost:8000 in your browser
```

## 📋 Table of Contents

- [Features](#features)
- [Deploy to Railway (iPhone/Mobile)](#deploy-to-railway)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Core Components](#core-components)
- [Development](#development)
- [Testing](#testing)
- [Contributing](#contributing)
- [License](#license)

## ✨ Features

### Phase 1 (MVP) - Available Now

#### 🤖 Automated Slack Bot
- **24/7 Monitoring**: Continuous scanning of government tender platforms
- **Daily Tender Posts**: New AI tenders posted to Slack every morning
- **Duplication Alerts**: Real-time notifications when overlapping procurements detected
- **Weekly Briefings**: Automated intelligence summaries every Monday
- **Rich Formatting**: Beautiful, actionable Slack messages with all key details
- **GitHub Actions**: Free, automated scheduling (no server required)

#### 🔍 Intelligence Capabilities
- **Smart Filtering**: Identify AI-related tenders using keyword + semantic analysis
- **Duplication Detection**: Detect overlapping procurements across departments
- **Cost Analysis**: Calculate potential savings from consolidation (£575K+ detected in samples)
- **Categorization**: 7 AI categories aligned with government strategy
- **Confidence Scoring**: Know how confident the system is in each classification

#### 📱 Access Methods
- **Mobile Web Interface**: Beautiful, responsive UI for iPhone/mobile access
- **CLI Tool**: Command-line interface for local analysis
- **REST API**: Programmatic access for integrations
- **☁️ Cloud Deployment**: One-click deploy to Railway, Render, Fly.io, or Heroku

### Roadmap (Future Phases)

- **📉 Visualization Dashboard**: Interactive charts and trend analysis
- **✅ Quality Assessment**: Evaluate tenders against government AI guidance
- **🤝 Department Outreach**: Direct coordination with procurement teams
- **🔮 Predictive Analytics**: Forecast procurement patterns and needs

## 📱 Deploy to Railway

**Test Procure on your iPhone in 5 minutes!**

The system includes a mobile-optimized web interface that you can deploy to Railway (or any cloud platform):

1. Go to [Railway.app](https://railway.app)
2. Create new project from GitHub
3. Add `ANTHROPIC_API_KEY` environment variable
4. Get your URL and test on any device!

**Features**:
- 🎨 Beautiful mobile-first design
- ⚡ Real-time analysis
- 📊 Interactive results
- 🔧 Adjustable thresholds
- 💰 Savings calculator

**[→ Full deployment guide](DEPLOY.md)**

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    DATA INGESTION LAYER                 │
│  - Find a Tender API (OCDS)                            │
│  - Mock Data (for testing)                             │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                  PROCESSING LAYER                       │
│  ┌───────────┐  ┌──────────┐  ┌──────────────────────┐│
│  │  FILTER   │→ │ ANALYSE  │→ │     INFORM           ││
│  │ Component │  │Component │  │     Component        ││
│  └───────────┘  └──────────┘  └──────────────────────┘│
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                   OUTPUT LAYER                          │
│  - Slack Notifications                                  │
│  - Email Alerts                                         │
│  - CLI Reports                                          │
└─────────────────────────────────────────────────────────┘
```

### Technology Stack

- **Backend**: Python 3.12+
- **AI/ML**: Anthropic Claude API, scikit-learn
- **Data Processing**: pandas, numpy
- **Notifications**: Slack SDK, SMTP email
- **Data Models**: Pydantic
- **Testing**: pytest

## 📥 Installation

### Prerequisites

- Python 3.12 or higher
- Anthropic API key (get from [console.anthropic.com](https://console.anthropic.com))
- Git

### Step-by-Step Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/i-dot-ai/procure.git
   cd procure
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and configure:
   ```bash
   # Required
   ANTHROPIC_API_KEY=your_api_key_here

   # Optional
   SLACK_BOT_TOKEN=your_slack_token
   SLACK_CHANNEL_ALERTS=#procure-alerts
   ```

5. **Verify installation**
   ```bash
   python scripts/run_analysis.py --sample
   ```

## ⚙️ Configuration

### Environment Variables

All configuration is managed through environment variables (`.env` file):

#### Required Settings

- `ANTHROPIC_API_KEY`: Your Anthropic API key for Claude

#### Alert Configuration

- `DUPLICATION_THRESHOLD_CRITICAL`: Similarity threshold for critical alerts (default: 0.95)
- `DUPLICATION_THRESHOLD_HIGH`: Threshold for high priority (default: 0.85)
- `DUPLICATION_THRESHOLD_MEDIUM`: Threshold for medium priority (default: 0.70)

#### Notification Settings

- `SLACK_BOT_TOKEN`: Slack bot token (optional)
- `SLACK_CHANNEL_ALERTS`: Channel for alerts (default: #procure-alerts)
- `EMAIL_SMTP_HOST`: SMTP server (default: smtp.gmail.com)
- `EMAIL_FROM`: Sender email address

#### Feature Flags

- `ENABLE_EXTERNAL_ALERTS`: Send alerts to departments (default: False)
- `ENABLE_QUALITY_ASSESSMENT`: Enable quality scoring (default: False)

See `.env.example` for all available options.

## 🖥️ Usage

### Command Line Interface

The main interface is through `scripts/run_analysis.py`:

#### Run Full Analysis Pipeline

```bash
# Analyze with sample data
python scripts/run_analysis.py --sample

# Fetch last 7 days and analyze
python scripts/run_analysis.py --full-pipeline --days=7

# Use custom similarity threshold
python scripts/run_analysis.py --sample --threshold=0.80

# Actually send alerts (default is dry-run)
python scripts/run_analysis.py --sample --send
```

#### Individual Components

```bash
# Just fetch tenders
python scripts/run_analysis.py --fetch --days=7

# Just analyze existing data
python scripts/run_analysis.py --analyse --sample

# Use fast keyword-only classification
python scripts/run_analysis.py --sample --fast
```

### Python API Usage

```python
from src.ingestion.ocds_client import fetch_mock_tenders
from src.processing.filter import TenderFilter
from src.processing.analyse import DuplicationAnalyser
from src.processing.inform import AlertManager

# 1. Fetch tenders
tenders = fetch_mock_tenders(count=20)

# 2. Filter for AI-related
filter_component = TenderFilter()
ai_tenders = filter_component.filter_and_classify(tenders)

# 3. Detect duplications
analyser = DuplicationAnalyser()
alerts = analyser.detect_duplicates(ai_tenders, threshold=0.75)

# 4. Send alerts
alert_manager = AlertManager()
alert_manager.send_alerts(alerts, dry_run=True)
```

## 🧩 Core Components

### Component 1: FILTER

**Purpose**: Identify AI-related tenders from all government procurement

**Features**:
- Keyword-based pre-filtering for efficiency
- Claude-powered semantic classification
- Categorization into 7 AI categories (Compute, Adoption, Skills, etc.)
- Confidence scoring

**Usage**:
```python
from src.processing.filter import TenderFilter

filter = TenderFilter()
classification = filter.classify_tender(tender)
print(f"AI-related: {classification.is_ai_related}")
print(f"Category: {classification.category}")
print(f"Confidence: {classification.confidence}")
```

### Component 2: ANALYSE

**Purpose**: Detect duplication and consolidation opportunities

**Features**:
- Semantic similarity matching using embeddings
- LLM-based duplication verification
- Potential savings calculation
- Clustering for multi-tender opportunities

**Usage**:
```python
from src.processing.analyse import DuplicationAnalyser

analyser = DuplicationAnalyser()
alerts = analyser.detect_duplicates(tenders, threshold=0.85)

for alert in alerts:
    print(f"Duplication: {alert.subject}")
    print(f"Savings: £{alert.estimated_savings:,.0f}")
```

### Component 5: INFORM

**Purpose**: Alert stakeholders via Slack and email

**Features**:
- Smart alert routing
- Rich Slack formatting with Block Kit
- HTML email templates
- Dry-run mode for testing

**Usage**:
```python
from src.processing.inform import AlertManager

alert_manager = AlertManager()
alert_manager.send_alert(alert, dry_run=False)
```

## 🔧 Development

### Project Structure

```
procure/
├── src/
│   ├── config.py              # Configuration management
│   ├── ingestion/             # Data ingestion
│   │   └── ocds_client.py     # OCDS API client
│   ├── processing/            # Core processing
│   │   ├── filter.py          # AI classification
│   │   ├── analyse.py         # Duplication detection
│   │   └── inform.py          # Alert management
│   ├── models/                # Data models
│   │   ├── tender.py          # Tender models
│   │   └── alert.py           # Alert models
│   └── utils/                 # Utilities
│       ├── llm.py             # Claude API wrapper
│       ├── embeddings.py      # Embedding generation
│       ├── similarity.py      # Similarity calculations
│       └── notifications.py   # Slack/Email
├── scripts/
│   └── run_analysis.py        # CLI tool
├── tests/                     # Test suite
├── data/
│   ├── sample/                # Sample data
│   └── guidance/              # Government guidance docs
└── docs/                      # Documentation
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_filter.py

# Verbose output
pytest -v
```

### Code Quality

```bash
# Format code
black src/ tests/ scripts/

# Lint
flake8 src/ tests/

# Type checking
mypy src/
```

## 📊 Example Output

```
================================================================================
PROCURE - Government AI Procurement Intelligence System
================================================================================

[STEP 1] Fetching tenders...
INFO - Loaded 10 sample tenders

[STEP 2] Filtering and classifying tenders...
INFO - Identified 10 AI-related tenders
INFO - Category distribution:
INFO -   Adoption & Deployment: 4
INFO -   Compute & Infrastructure: 3
INFO -   Skills & Workforce: 1
INFO -   Data Management & Enablement: 1
INFO -   Innovation & Frontier AI: 1

[STEP 3] Analysing for duplications...
INFO - Detecting duplicates among 10 tenders (threshold=0.7)
INFO - Generating embeddings...
INFO - Finding similar pairs...
INFO - Found 2 similar pairs
INFO - Created 2 duplication alerts

--------------------------------------------------------------------------------
Alert: Duplicate AI Procurement: Department for Education & Home Office
Severity: HIGH
Summary: Department for Education and Home Office are procuring similar AI
         capabilities. Duplication risk: 87/100. Potential savings: £287,500.
Risk Score: 87/100
Potential Savings: £287,500

[STEP 4] Sending alerts...
INFO - [DRY RUN] Would send alert to:
INFO -   Email: ['scan-team@i.ai.gov.uk']
INFO -   Slack: #procure-alerts

================================================================================
ANALYSIS COMPLETE
================================================================================
Total tenders processed: 10
AI-related tenders: 10
Duplication alerts: 2
Total potential savings: £575,000
```

## 🧪 Testing

### Run Sample Analysis

```bash
# Quick test with sample data
python scripts/run_analysis.py --sample --verbose

# Test with different thresholds
python scripts/run_analysis.py --sample --threshold=0.90

# Test alert sending (dry run)
python scripts/run_analysis.py --sample --send
```

### Sample Data

Sample tender data is provided in `data/sample/sample_tenders.json`. This includes:
- 10 realistic AI procurement tenders
- Various government departments
- Mix of contract types and values
- Multiple AI categories represented

## 🤝 Contributing

We welcome contributions! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Run tests and linting
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## 📝 Success Metrics

- **Duplication Prevention**: Measurable reduction in overlapping government AI tenders
- **Cost Savings**: Quantifiable savings through consolidated procurement
- **Intelligence Quality**: Positive senior leadership feedback on briefing quality
- **Department Engagement**: Number of coordinated procurements

## 🔒 Security & Privacy

- All data processing respects commercial sensitivity
- API keys and credentials managed via environment variables
- No data stored permanently (currently stateless)
- Audit logging of all alerts and actions

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details

## 👥 Team

Developed by the **i.AI Opportunities Scan Team**

For questions or feedback:
- Email: scan@i.ai.gov.uk
- Issues: [GitHub Issues](https://github.com/i-dot-ai/procure/issues)

## 🙏 Acknowledgments

- Based on OCDS (Open Contracting Data Standard)
- Powered by Anthropic Claude API
- Built on insights from the original tender tracking system

---

**Made with ❤️ by i.AI to prevent wasteful government spending and improve AI procurement across the UK**
