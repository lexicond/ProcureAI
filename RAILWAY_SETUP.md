# 🚂 Railway Deployment - Quick Fix Guide

## ✅ Required Environment Variable

You only need **ONE** environment variable:

```
ANTHROPIC_API_KEY=sk-ant-api03-...your-key-here
```

## ❌ Ignore All Other Variables

Railway auto-populated many variables from your `.env.example` - **you can delete them all except `ANTHROPIC_API_KEY`**.

The app will use sensible defaults for everything else.

## 🔧 Steps to Fix

### 1. Delete Extra Variables

In Railway's "Variables" tab, delete everything EXCEPT:
- `ANTHROPIC_API_KEY`

You can safely delete:
- ALERT_RECIPIENTS_INTERNAL
- BRIEFING_SCHEDULE_DAY
- DATABASE_URL
- DB_HOST, DB_NAME, DB_PASSWORD, etc.
- DUPLICATION_THRESHOLD_*
- EMAIL_*
- ENVIRONMENT
- INGESTION_SCHEDULE_HOURS
- LLM_*
- LOG_LEVEL
- OCDS_API_*
- SLACK_*
- All other variables

### 2. Redeploy

After deleting the extra variables:
1. Go to "Deployments" tab
2. Click the latest deployment
3. Click "Redeploy"

### 3. Get Your URL

Once deployed successfully:
1. Go to "Settings" tab
2. Under "Networking" → "Public Networking"
3. Click "Generate Domain"
4. Copy the URL (e.g., `procureai-production-xxxx.up.railway.app`)
5. Open it on your iPhone!

## 📱 Testing

Open the URL in Safari on your iPhone. You should see:

```
🔍 Procure
Government AI Procurement Intelligence

Number of Tenders: [10]
Threshold: [0.70] ━━━●━━━
☑ Fast Mode

[ Run Analysis ]
```

## 🐛 Still Having Issues?

### Check Deployment Logs

1. Go to Railway dashboard
2. Click on your deployment
3. View "Logs" tab
4. Look for any errors

### Common Issues

**"Application Error"**
- Make sure `ANTHROPIC_API_KEY` is set correctly
- Check that the key starts with `sk-ant-api03-`

**"Build Failed"**
- Check the build logs
- Make sure all files were committed to git

**"Port Error"**
- This should be fixed now with the new `start.py` file
- If you still see it, redeploy after pulling the latest code

## 💡 Quick Test

Once deployed, try this URL in your browser:

```
https://your-app-name.up.railway.app/health
```

You should see:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-21T...",
  "version": "1.0.0"
}
```

## 🎯 Next Steps

1. Open your Railway URL on iPhone
2. Toggle "Fast Mode" ON (for instant results)
3. Click "Run Analysis"
4. See duplication detection in action!

## 📊 Expected Results

With the sample data, you should see:
- Total Tenders: 10
- AI-Related: 10
- Duplications: 2
- Potential Savings: ~£575,000

---

**Questions?** Check the full [DEPLOY.md](DEPLOY.md) guide or open an issue on GitHub.
