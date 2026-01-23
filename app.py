"""
Procure Web API - FastAPI application for mobile/web access.

Simple web interface for running procurement analysis from any device.
"""

import logging
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import json

from src.ingestion.ocds_client import fetch_mock_tenders
from src.processing.filter import TenderFilter
from src.processing.analyse import DuplicationAnalyser
from src.processing.inform import AlertManager
from src.config import settings

# Set up logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Procure API",
    description="Government AI Procurement Intelligence System",
    version="1.0.0"
)

# Global state (in production, use a proper database)
analysis_results = {}


class AnalysisRequest(BaseModel):
    """Analysis request parameters."""
    num_tenders: int = 10
    threshold: float = 0.70
    fast_mode: bool = True
    send_alerts: bool = False


class AnalysisResponse(BaseModel):
    """Analysis response."""
    analysis_id: str
    status: str
    message: str
    total_tenders: Optional[int] = None
    ai_tenders: Optional[int] = None
    duplications_found: Optional[int] = None
    total_savings: Optional[float] = None
    categories: Optional[dict] = None
    alerts: Optional[list] = None


def run_analysis(
    analysis_id: str,
    num_tenders: int,
    threshold: float,
    fast_mode: bool,
    send_alerts: bool
):
    """Run analysis in background."""
    try:
        logger.info(f"Starting analysis {analysis_id}")

        # Update status
        analysis_results[analysis_id] = {
            "status": "running",
            "started_at": datetime.now().isoformat()
        }

        # Step 1: Fetch tenders
        logger.info("Fetching mock tenders...")
        tenders = fetch_mock_tenders(count=num_tenders)

        # Step 2: Filter and classify
        logger.info("Filtering and classifying...")
        filter_component = TenderFilter()
        ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=fast_mode)

        # Get category distribution
        categories = filter_component.get_category_counts(ai_tenders)

        # Step 3: Analyse for duplications
        logger.info("Analyzing for duplications...")
        analyser = DuplicationAnalyser()
        alerts = analyser.detect_duplicates(ai_tenders, threshold=threshold)

        # Calculate total savings
        total_savings = sum(a.estimated_savings or 0 for a in alerts)

        # Step 4: Send alerts (if requested)
        if send_alerts and alerts:
            logger.info("Sending alerts...")
            alert_manager = AlertManager()
            alert_manager.send_alerts(alerts, dry_run=not send_alerts)

        # Format alerts for response
        formatted_alerts = []
        for alert in alerts:
            formatted_alerts.append({
                "subject": alert.subject,
                "severity": alert.severity.value,
                "summary": alert.summary,
                "estimated_savings": alert.estimated_savings,
                "affected_departments": alert.affected_departments,
                "duplication_risk_score": (
                    alert.duplication_analysis.duplication_risk_score
                    if alert.duplication_analysis
                    else None
                )
            })

        # Store results
        analysis_results[analysis_id] = {
            "status": "completed",
            "started_at": analysis_results[analysis_id]["started_at"],
            "completed_at": datetime.now().isoformat(),
            "total_tenders": len(tenders),
            "ai_tenders": len(ai_tenders),
            "duplications_found": len(alerts),
            "total_savings": total_savings,
            "categories": categories,
            "alerts": formatted_alerts
        }

        logger.info(f"Analysis {analysis_id} completed successfully")

    except Exception as e:
        logger.error(f"Analysis {analysis_id} failed: {e}", exc_info=True)
        analysis_results[analysis_id] = {
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now().isoformat()
        }


@app.get("/", response_class=HTMLResponse)
async def home():
    """Serve simple HTML interface."""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Procure - AI Procurement Intelligence</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
                color: #333;
            }
            .container {
                max-width: 600px;
                margin: 0 auto;
            }
            .card {
                background: white;
                border-radius: 20px;
                padding: 30px;
                margin-bottom: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            }
            h1 {
                color: #667eea;
                margin-bottom: 10px;
                font-size: 28px;
            }
            .subtitle {
                color: #666;
                margin-bottom: 30px;
                font-size: 14px;
            }
            .form-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                margin-bottom: 8px;
                font-weight: 600;
                color: #555;
                font-size: 14px;
            }
            input[type="number"], input[type="range"] {
                width: 100%;
                padding: 12px;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                font-size: 16px;
                transition: border-color 0.3s;
            }
            input[type="number"]:focus {
                outline: none;
                border-color: #667eea;
            }
            input[type="range"] {
                padding: 0;
                height: 6px;
            }
            .range-value {
                display: inline-block;
                margin-left: 10px;
                font-weight: 600;
                color: #667eea;
            }
            .checkbox-group {
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 15px;
                background: #f8f9fa;
                border-radius: 10px;
            }
            input[type="checkbox"] {
                width: 20px;
                height: 20px;
                cursor: pointer;
            }
            button {
                width: 100%;
                padding: 16px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 18px;
                font-weight: 600;
                cursor: pointer;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            button:hover {
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(102, 126, 234, 0.4);
            }
            button:active {
                transform: translateY(0);
            }
            button:disabled {
                background: #ccc;
                cursor: not-allowed;
                transform: none;
            }
            .results {
                display: none;
            }
            .results.show {
                display: block;
            }
            .stat {
                padding: 15px;
                background: #f8f9fa;
                border-radius: 10px;
                margin-bottom: 10px;
            }
            .stat-label {
                font-size: 12px;
                color: #666;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            .stat-value {
                font-size: 24px;
                font-weight: 700;
                color: #667eea;
                margin-top: 5px;
            }
            .alert {
                padding: 15px;
                background: #fff3cd;
                border-left: 4px solid #ffc107;
                border-radius: 10px;
                margin-bottom: 10px;
            }
            .alert-high {
                background: #f8d7da;
                border-left-color: #dc3545;
            }
            .alert-critical {
                background: #721c24;
                border-left-color: #f5c6cb;
                color: white;
            }
            .alert-subject {
                font-weight: 600;
                margin-bottom: 5px;
            }
            .alert-summary {
                font-size: 14px;
                opacity: 0.9;
            }
            .loading {
                text-align: center;
                padding: 40px;
            }
            .spinner {
                border: 4px solid #f3f3f3;
                border-top: 4px solid #667eea;
                border-radius: 50%;
                width: 50px;
                height: 50px;
                animation: spin 1s linear infinite;
                margin: 0 auto 20px;
            }
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            .emoji {
                font-size: 48px;
                margin-bottom: 20px;
                display: block;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="card">
                <h1>🔍 Procure</h1>
                <p class="subtitle">Government AI Procurement Intelligence</p>

                <form id="analysisForm">
                    <div class="form-group">
                        <label for="numTenders">Number of Tenders to Analyze</label>
                        <input type="number" id="numTenders" value="10" min="5" max="50">
                    </div>

                    <div class="form-group">
                        <label for="threshold">
                            Duplication Threshold
                            <span class="range-value" id="thresholdValue">0.70</span>
                        </label>
                        <input type="range" id="threshold" value="0.70" min="0.60" max="0.95" step="0.05">
                    </div>

                    <div class="form-group">
                        <div class="checkbox-group">
                            <input type="checkbox" id="fastMode" checked>
                            <label for="fastMode" style="margin: 0;">Fast Mode (keyword-only classification)</label>
                        </div>
                    </div>

                    <button type="submit" id="analyzeBtn">
                        Run Analysis
                    </button>
                </form>
            </div>

            <div class="card results" id="results">
                <div class="loading" id="loading">
                    <div class="spinner"></div>
                    <p>Analyzing procurement data...</p>
                </div>

                <div id="resultsContent" style="display: none;">
                    <h2 style="margin-bottom: 20px;">📊 Results</h2>

                    <div class="stat">
                        <div class="stat-label">Total Tenders</div>
                        <div class="stat-value" id="totalTenders">-</div>
                    </div>

                    <div class="stat">
                        <div class="stat-label">AI-Related Tenders</div>
                        <div class="stat-value" id="aiTenders">-</div>
                    </div>

                    <div class="stat">
                        <div class="stat-label">Duplications Found</div>
                        <div class="stat-value" id="duplications">-</div>
                    </div>

                    <div class="stat">
                        <div class="stat-label">Potential Savings</div>
                        <div class="stat-value" id="savings">-</div>
                    </div>

                    <h3 style="margin: 20px 0 10px;">⚠️ Alerts</h3>
                    <div id="alertsList"></div>

                    <button onclick="location.reload()" style="margin-top: 20px;">
                        Run New Analysis
                    </button>
                </div>
            </div>
        </div>

        <script>
            const thresholdInput = document.getElementById('threshold');
            const thresholdValue = document.getElementById('thresholdValue');

            thresholdInput.addEventListener('input', (e) => {
                thresholdValue.textContent = e.target.value;
            });

            document.getElementById('analysisForm').addEventListener('submit', async (e) => {
                e.preventDefault();

                const analyzeBtn = document.getElementById('analyzeBtn');
                const results = document.getElementById('results');
                const loading = document.getElementById('loading');
                const resultsContent = document.getElementById('resultsContent');

                // Disable button and show loading
                analyzeBtn.disabled = true;
                results.classList.add('show');
                loading.style.display = 'block';
                resultsContent.style.display = 'none';

                // Get form values
                const data = {
                    num_tenders: parseInt(document.getElementById('numTenders').value),
                    threshold: parseFloat(document.getElementById('threshold').value),
                    fast_mode: document.getElementById('fastMode').checked,
                    send_alerts: false
                };

                try {
                    // Start analysis
                    const startResponse = await fetch('/api/analyze', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(data)
                    });

                    const startData = await startResponse.json();
                    const analysisId = startData.analysis_id;

                    // Poll for results
                    let completed = false;
                    while (!completed) {
                        await new Promise(resolve => setTimeout(resolve, 2000));

                        const statusResponse = await fetch(`/api/analysis/${analysisId}`);
                        const statusData = await statusResponse.json();

                        if (statusData.status === 'completed') {
                            completed = true;
                            displayResults(statusData);
                        } else if (statusData.status === 'failed') {
                            throw new Error(statusData.error || 'Analysis failed');
                        }
                    }
                } catch (error) {
                    alert('Error: ' + error.message);
                    analyzeBtn.disabled = false;
                    results.classList.remove('show');
                }
            });

            function displayResults(data) {
                document.getElementById('loading').style.display = 'none';
                document.getElementById('resultsContent').style.display = 'block';

                document.getElementById('totalTenders').textContent = data.total_tenders;
                document.getElementById('aiTenders').textContent = data.ai_tenders;
                document.getElementById('duplications').textContent = data.duplications_found;
                document.getElementById('savings').textContent =
                    data.total_savings ? '£' + data.total_savings.toLocaleString() : '£0';

                const alertsList = document.getElementById('alertsList');
                if (data.alerts && data.alerts.length > 0) {
                    alertsList.innerHTML = data.alerts.map(alert => `
                        <div class="alert ${alert.severity === 'HIGH' ? 'alert-high' : ''} ${alert.severity === 'CRITICAL' ? 'alert-critical' : ''}">
                            <div class="alert-subject">${alert.subject}</div>
                            <div class="alert-summary">${alert.summary}</div>
                            ${alert.estimated_savings ? '<div style="margin-top: 8px; font-weight: 600;">Savings: £' + alert.estimated_savings.toLocaleString() + '</div>' : ''}
                        </div>
                    `).join('');
                } else {
                    alertsList.innerHTML = '<p style="color: #666; text-align: center; padding: 20px;">No duplications detected 🎉</p>';
                }
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


@app.post("/api/analyze", response_model=AnalysisResponse)
async def start_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """Start a new procurement analysis."""
    # Generate analysis ID
    analysis_id = f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    # Start analysis in background
    background_tasks.add_task(
        run_analysis,
        analysis_id=analysis_id,
        num_tenders=request.num_tenders,
        threshold=request.threshold,
        fast_mode=request.fast_mode,
        send_alerts=request.send_alerts
    )

    return AnalysisResponse(
        analysis_id=analysis_id,
        status="started",
        message="Analysis started successfully"
    )


@app.get("/api/analysis/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis_status(analysis_id: str):
    """Get analysis status and results."""
    if analysis_id not in analysis_results:
        raise HTTPException(status_code=404, detail="Analysis not found")

    result = analysis_results[analysis_id]

    return AnalysisResponse(
        analysis_id=analysis_id,
        status=result["status"],
        message=f"Analysis is {result['status']}",
        total_tenders=result.get("total_tenders"),
        ai_tenders=result.get("ai_tenders"),
        duplications_found=result.get("duplications_found"),
        total_savings=result.get("total_savings"),
        categories=result.get("categories"),
        alerts=result.get("alerts")
    )


@app.get("/api/results")
async def list_results():
    """List all analysis results."""
    return {
        "results": [
            {
                "analysis_id": aid,
                "status": result["status"],
                "started_at": result.get("started_at"),
                "completed_at": result.get("completed_at")
            }
            for aid, result in analysis_results.items()
        ]
    }


@app.post("/api/cron/daily-scan")
async def trigger_daily_scan(background_tasks: BackgroundTasks):
    """
    Trigger daily tender scan (for cron jobs).

    This endpoint can be called by external cron services like:
    - Railway Cron
    - EasyCron
    - cron-job.org
    - GitHub Actions

    Just make a POST request to: https://your-app.com/api/cron/daily-scan
    """
    from workflows.daily_tender_scan import run_daily_scan

    logger.info("Daily scan triggered via cron endpoint")

    # Run scan in background
    background_tasks.add_task(run_daily_scan, use_mock_data=False, hours_lookback=24)

    return {
        "status": "started",
        "message": "Daily tender scan started",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/cron/weekly-briefing")
async def trigger_weekly_briefing(background_tasks: BackgroundTasks):
    """
    Trigger weekly briefing (for cron jobs).

    This endpoint can be called by external cron services every Monday.
    """
    from workflows.daily_tender_scan import run_weekly_briefing

    logger.info("Weekly briefing triggered via cron endpoint")

    # Run briefing in background
    background_tasks.add_task(run_weekly_briefing)

    return {
        "status": "started",
        "message": "Weekly briefing started",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/cron/status")
async def cron_status():
    """
    Health check endpoint for cron monitoring.

    Returns current system status and last scan time.
    """
    return {
        "status": "healthy",
        "system": "Procure - Government AI Procurement Intelligence",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "daily_scan": "/api/cron/daily-scan",
            "weekly_briefing": "/api/cron/weekly-briefing"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
