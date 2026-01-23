# 🤖 Procure Slack Bot Setup Guide

## Overview

Transform Procure into an automated Slack bot that monitors government tenders 24/7 and posts intelligence directly to your Slack workspace.

**Features**:
- 🔍 Daily automated tender scanning
- 🚨 Real-time duplication alerts
- 📊 Weekly intelligence briefings
- 💰 Automatic savings calculations
- 📱 Rich, formatted Slack messages

---

## 🚀 Quick Setup (30 Minutes)

### Part 1: Create Slack App

1. **Go to [api.slack.com/apps](https://api.slack.com/apps)**
   - Click **"Create New App"**
   - Choose **"From scratch"**
   - Name: `Procure Bot`
   - Workspace: Your workspace
   - Click **"Create App"**

2. **Add Bot Scopes**
   - Go to **"OAuth & Permissions"**
   - Scroll to **"Scopes"**
   - Under **"Bot Token Scopes"**, add:
     - `chat:write` (send messages)
     - `chat:write.public` (post to public channels)
     - `files:write` (upload files if needed)

3. **Install App to Workspace**
   - Go to **"Install App"**
   - Click **"Install to Workspace"**
   - Review permissions
   - Click **"Allow"**
   - Copy the **"Bot User OAuth Token"** (starts with `xoxb-`)

4. **Create Slack Channels**
   - Create `#procure-alerts` for daily tender posts
   - Create `#procure-briefings` for weekly summaries
   - Invite the bot: `/invite @Procure Bot` in each channel

### Part 2: Configure Environment

Add these to your deployment (Railway/GitHub):

```bash
# Required
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token

# Optional (defaults shown)
SLACK_CHANNEL_ALERTS=#procure-alerts
SLACK_CHANNEL_BRIEFINGS=#procure-briefings
```

### Part 3: Choose Automation Method

Pick ONE of these options:

#### Option A: GitHub Actions (Recommended)

**Pros**: Free, reliable, no server needed
**Setup**:

1. Go to your GitHub repo → **Settings** → **Secrets and variables** → **Actions**
2. Add secrets:
   - `ANTHROPIC_API_KEY`
   - `SLACK_BOT_TOKEN`
   - `SLACK_CHANNEL_ALERTS` (optional)
3. Enable GitHub Actions in repo settings
4. Done! Workflows will run automatically

**Schedule**:
- Daily scan: Every day at 9 AM UTC
- Weekly briefing: Every Monday at 9 AM UTC

**Manual trigger**: Go to **Actions** tab → Select workflow → **Run workflow**

#### Option B: Railway Cron

**Pros**: If you're already on Railway
**Setup**:

1. In Railway dashboard, go to your service
2. Add environment variables (see Part 2 above)
3. Use Railway Cron or external cron service
4. Set up cron jobs:

**Daily scan** (9 AM every day):
```bash
curl -X POST https://your-app.up.railway.app/api/cron/daily-scan
```

**Weekly briefing** (9 AM every Monday):
```bash
curl -X POST https://your-app.up.railway.app/api/cron/weekly-briefing
```

#### Option C: External Cron Service

Use services like [cron-job.org](https://cron-job.org) or [EasyCron](https://www.easycron.com):

1. Create account
2. Add two jobs:
   - **Daily**: `POST https://your-app.com/api/cron/daily-scan` at 9:00 AM
   - **Weekly**: `POST https://your-app.com/api/cron/weekly-briefing` on Mondays at 9:00 AM
3. Done!

---

## 📱 What Gets Posted to Slack

### Daily Tender Posts

**Summary Header:**
```
🔍 5 New AI Tenders Detected

Total Tenders: 5
Total Value: £2,450,000
Categories: 3
Date: 2024-01-21

Category Breakdown:
• Adoption & Deployment: 2
• Compute & Infrastructure: 2
• Skills & Workforce: 1
```

**Individual Tenders:**
```
🚀 Machine Learning Operations Platform
Department for Transport

Category: Adoption & Deployment
Value: £2,500,000
Published: 2024-03-15
Confidence: ●●●●○ 85%

Description: Deployment of comprehensive machine learning
operations (MLOps) platform including model training...

⏰ Deadline: 2024-05-15 17:00

[View Tender]
```

### Duplication Alerts

```
🚨 HIGH PRIORITY ALERT

Duplicate AI Procurement: Department for Education & Home Office

Department for Education and Home Office are procuring similar
AI capabilities. Duplication risk: 87/100. Potential savings: £287,500.

Potential Savings: £287,500
Duplication Risk: 87/100
Affected Departments: DfE, Home Office

Affected Tenders:
1. Department for Education - AI-Powered Chatbot... (£850,000)
2. Home Office - Conversational AI Assistant... (£920,000)

Recommendations:
1. Coordinate cross-department procurement
2. Explore framework agreement
3. Assign lead department

[View Full Analysis]
```

### Weekly Briefings

```
📊 Weekly Procurement Intelligence Briefing

Week of 2024-01-15

Total Tenders: 42
AI Tenders: 15
Total Value: £12,500,000
Duplications: 3

Executive Summary:
This week we identified 15 AI-related tenders worth £12.5M across
4 categories. 3 potential duplications were detected...

Key Insights:
1. Top category: Adoption & Deployment with 8 tenders
2. Average tender value: £833,333
3. 2 high-priority duplication alerts

Recommended Actions:
1. Review high-priority duplication alerts
2. Monitor emerging AI procurement trends
3. Coordinate with affected departments
```

---

## 🧪 Testing

### Manual Test via CLI

```bash
# Test daily scan with mock data
python workflows/daily_tender_scan.py --mock

# Test weekly briefing
python workflows/daily_tender_scan.py --weekly --mock
```

### Test via API

```bash
# Test daily scan endpoint
curl -X POST http://localhost:8000/api/cron/daily-scan

# Test weekly briefing endpoint
curl -X POST http://localhost:8000/api/cron/weekly-briefing

# Check status
curl http://localhost:8000/api/cron/status
```

### Verify in Slack

1. Check `#procure-alerts` channel
2. You should see tender posts and duplication alerts
3. Check `#procure-briefings` for weekly summary

---

## ⚙️ Configuration Options

### Adjust Thresholds

Edit `.env` or environment variables:

```bash
# Duplication detection sensitivity
DUPLICATION_THRESHOLD_CRITICAL=0.95  # 95%+ similarity = CRITICAL
DUPLICATION_THRESHOLD_HIGH=0.85      # 85%+ similarity = HIGH
DUPLICATION_THRESHOLD_MEDIUM=0.70    # 70%+ similarity = MEDIUM
```

Lower thresholds = more alerts (may include false positives)
Higher thresholds = fewer alerts (only obvious duplications)

### Customize Channels

```bash
SLACK_CHANNEL_ALERTS=#your-alerts-channel
SLACK_CHANNEL_BRIEFINGS=#your-briefings-channel
```

### Enable LLM Classification

For more accurate classification (costs more):

```bash
# In workflows/daily_tender_scan.py, line 67
# Change:
ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=True)

# To:
ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=False)
```

**Cost impact**:
- Fast mode (keyword-only): $0
- LLM mode: ~$0.01 per tender (~$3/month for 300 tenders)

---

## 📊 Expected Costs

### GitHub Actions (Recommended)

- **Compute**: FREE (2,000 minutes/month)
- **Anthropic API** (fast mode): $0/month
- **Anthropic API** (LLM mode): ~$3-5/month
- **Total**: $0-5/month

### Railway

- **Hosting**: $5/month credit (free tier)
- **Anthropic API**: $0-5/month
- **Total**: $0-10/month

### Slack

- **Free** (standard workspace plan works fine)

---

## 🐛 Troubleshooting

### No Messages Appearing in Slack

**Check**:
1. Is the bot invited to the channel? (`/invite @Procure Bot`)
2. Is `SLACK_BOT_TOKEN` set correctly?
3. Check application logs for errors
4. Verify bot has `chat:write` permission

### "Channel not found" Error

**Fix**:
1. Ensure channels exist (`#procure-alerts`, `#procure-briefings`)
2. Invite bot to channels
3. Make sure channel names match environment variables

### Too Many/Too Few Alerts

**Adjust threshold**:
```bash
# For more alerts (catch more potential duplications):
DUPLICATION_THRESHOLD_MEDIUM=0.65

# For fewer alerts (only obvious duplications):
DUPLICATION_THRESHOLD_MEDIUM=0.80
```

### GitHub Actions Not Running

**Check**:
1. Are workflows enabled in repo settings?
2. Are secrets configured correctly?
3. Check **Actions** tab for error logs
4. Try manual trigger to test

---

## 🎯 Best Practices

### 1. Start Conservative

- Use **fast mode** initially (no API costs)
- Set **higher thresholds** (fewer false positives)
- Monitor for 1-2 weeks
- Adjust based on feedback

### 2. Test Before Production

```bash
# Always test with mock data first
python workflows/daily_tender_scan.py --mock

# Check output in Slack
# Adjust as needed
```

### 3. Monitor Costs

- Check Anthropic dashboard monthly
- GitHub Actions shows usage in Settings
- Railway shows costs in dashboard

### 4. Collect Feedback

- Ask Slack users which alerts are useful
- Track alert response rates
- Adjust thresholds based on engagement

---

## 📈 Scaling Up

### Add More Channels

Create topic-specific channels:

```bash
#procure-compute      # Compute & Infrastructure tenders
#procure-adoption     # Adoption & Deployment
#procure-duplicates   # Only duplication alerts
```

Update `slack_bot.py` to route by category.

### Add More Departments

Customize filters in `daily_tender_scan.py`:

```python
# Filter by specific departments
priority_depts = ['Home Office', 'DfE', 'DSIT']
priority_tenders = [t for t in ai_tenders if t.buyer_organization in priority_depts]
```

### Historical Analysis

Run on past data:

```bash
# Analyze last 6 months
python workflows/daily_tender_scan.py --hours 4320  # 180 days
```

---

## 🎉 You're All Set!

Your automated Slack bot will now:

✅ Monitor government tenders 24/7
✅ Post new AI tenders daily
✅ Alert on duplications immediately
✅ Send weekly intelligence briefings
✅ Calculate potential cost savings
✅ Help coordinate cross-government procurement

**Next steps**:
1. Monitor `#procure-alerts` for a few days
2. Adjust thresholds if needed
3. Share with stakeholders
4. Collect feedback and iterate

**Questions?** Check the main [README.md](README.md) or open an issue on GitHub.

---

**Made with ❤️ to prevent wasteful government spending**
