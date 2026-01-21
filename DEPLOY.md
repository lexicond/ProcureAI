# 📱 Deploy Procure to Railway (iPhone/Mobile Access)

This guide shows you how to deploy Procure to Railway so you can test it from your iPhone (or any device).

## 🚀 Quick Deploy (5 Minutes)

### Step 1: Fork or Clone the Repository

1. **From your iPhone or computer**, go to the repository on GitHub
2. Click "Fork" to create your own copy (or use the existing repo)

### Step 2: Deploy to Railway

1. **Go to [Railway.app](https://railway.app)** on your iPhone or computer
2. Click **"Start a New Project"**
3. Select **"Deploy from GitHub repo"**
4. Choose the **ProcureAI** repository
5. Railway will automatically detect the `Dockerfile` and start building

### Step 3: Add Environment Variable

1. In your Railway project, go to **"Variables"** tab
2. Click **"Add Variable"**
3. Add:
   - **Name**: `ANTHROPIC_API_KEY`
   - **Value**: Your Anthropic API key (get from [console.anthropic.com](https://console.anthropic.com))
4. Click **"Save"**
5. Railway will automatically redeploy with the new variable

### Step 4: Get Your URL

1. Go to the **"Settings"** tab
2. Under **"Domains"**, click **"Generate Domain"**
3. Railway will give you a URL like: `procure-production-xxxx.up.railway.app`
4. **Copy this URL** and open it on your iPhone! 📱

## 🎉 That's It!

Open the Railway URL on your iPhone and you'll see:
- 🔍 Beautiful mobile-optimized interface
- 📊 Interactive analysis controls
- ⚡ Real-time duplication detection
- 💰 Savings calculations

## 📱 Using on iPhone

### Main Screen
```
┌─────────────────────────────┐
│  🔍 Procure                 │
│  Government AI Procurement  │
│                             │
│  Number of Tenders: [10]    │
│  Threshold: [0.70] ▬▬●▬▬   │
│  ☑ Fast Mode               │
│                             │
│  [  Run Analysis  ]        │
└─────────────────────────────┘
```

### Results Screen
```
┌─────────────────────────────┐
│  📊 Results                 │
│                             │
│  Total Tenders: 10          │
│  AI-Related: 10             │
│  Duplications: 2            │
│  Savings: £575,000          │
│                             │
│  ⚠️ Alerts                  │
│  ┌─────────────────────┐   │
│  │ HIGH PRIORITY       │   │
│  │ Duplicate: Dept A & │   │
│  │ Dept B              │   │
│  │ Savings: £287,500   │   │
│  └─────────────────────┘   │
└─────────────────────────────┘
```

## 🔧 Configuration Options

### Adjust Analysis Parameters

**Number of Tenders** (5-50)
- More tenders = longer analysis but more comprehensive

**Threshold** (0.60-0.95)
- **0.60-0.70**: Catch more potential duplicates (may have false positives)
- **0.70-0.85**: Balanced (recommended)
- **0.85-0.95**: Only very similar duplicates (high confidence)

**Fast Mode**
- ✅ **On**: Keyword-only classification (instant, free)
- ❌ **Off**: Full LLM classification (slower, uses API credits)

## 💡 Alternative Deployment Options

### Option 2: Render

1. Go to [render.com](https://render.com)
2. Create **"New Web Service"**
3. Connect GitHub repository
4. Render auto-detects Dockerfile
5. Add `ANTHROPIC_API_KEY` environment variable
6. Deploy!

**Free tier**: Yes (with limitations)
**URL**: `procure.onrender.com`

### Option 3: Fly.io

1. Install Fly CLI: `brew install flyctl` (Mac) or download
2. Login: `fly auth login`
3. From project directory: `fly launch`
4. Set secret: `fly secrets set ANTHROPIC_API_KEY=your_key`
5. Deploy: `fly deploy`

**Free tier**: Yes (3 apps)
**URL**: `procure.fly.dev`

### Option 4: Heroku

1. Go to [heroku.com](https://heroku.com)
2. Create new app
3. Connect GitHub repository
4. Add `ANTHROPIC_API_KEY` config var
5. Enable automatic deploys
6. Deploy!

**Free tier**: No (starts at $5/month)
**URL**: `procure.herokuapp.com`

## 🎯 Recommended for iPhone: Railway

**Why Railway?**
- ✅ Easiest to set up (no CLI needed)
- ✅ Generous free tier ($5 free credit/month)
- ✅ Automatic HTTPS
- ✅ Fast deployment
- ✅ Great mobile dashboard
- ✅ Auto-deploys from GitHub

## 🔒 Security Notes

### Environment Variables
Your `ANTHROPIC_API_KEY` is stored securely in Railway and never exposed in the code.

### HTTPS
All Railway deployments use HTTPS by default, so your data is encrypted.

### API Usage
- Fast mode: **$0** (no API calls)
- Full analysis (10 tenders): **~$0.10**
- Monthly estimate (daily analysis): **~$3**

## 🐛 Troubleshooting

### "Application Error" on Railway

**Solution**: Check the logs
1. Go to Railway dashboard
2. Click on your deployment
3. View "Logs" tab
4. Look for errors

Common issues:
- Missing `ANTHROPIC_API_KEY` → Add in Variables tab
- Out of Railway credits → Add payment method or wait for monthly reset

### Analysis Taking Too Long

**Solution**: Use Fast Mode
- Toggle "Fast Mode" checkbox ON
- This uses keyword-only classification (instant)
- Perfect for testing and demos

### Can't Access URL on iPhone

**Solution**:
1. Make sure you're using the Railway-generated domain
2. Try HTTPS (https://your-app.up.railway.app)
3. Clear Safari cache and try again

## 📊 API Endpoints

If you want to build your own mobile app or integrations:

### Start Analysis
```bash
POST /api/analyze
{
  "num_tenders": 10,
  "threshold": 0.70,
  "fast_mode": true,
  "send_alerts": false
}

Response: {"analysis_id": "analysis_20240121_123456"}
```

### Get Results
```bash
GET /api/analysis/{analysis_id}

Response: {
  "status": "completed",
  "total_tenders": 10,
  "ai_tenders": 10,
  "duplications_found": 2,
  "total_savings": 575000,
  "alerts": [...]
}
```

### Health Check
```bash
GET /health

Response: {"status": "healthy"}
```

## 🎨 Customization

### Change Colors
Edit `app.py`, search for `background: linear-gradient` and change the color codes:
```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

### Add Your Logo
Edit the HTML in `app.py`, replace `🔍` emoji with:
```html
<img src="your-logo-url.png" alt="Logo">
```

## 🚀 Next Steps

Once deployed, you can:
1. Share the URL with colleagues
2. Add to iPhone home screen (tap Share → Add to Home Screen)
3. Run analyses on the go
4. Monitor government procurement duplications in real-time

## 💪 Pro Tips

1. **Add to iPhone Home Screen**: Makes it feel like a native app!
2. **Use Fast Mode for demos**: Instant results, no API cost
3. **Bookmark the URL**: Quick access whenever you need it
4. **Share with team**: Everyone can access from their phone

---

**Questions?** Open an issue on GitHub or contact the i.AI team.

**Made with ❤️ for mobile-first government procurement intelligence**
