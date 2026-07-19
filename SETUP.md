# GSSoC PR Tracker - Flask Application Setup Guide

## 📦 Complete Flask Application with Rate Limiting, Auth & Email Alerts

### Features Implemented

✅ **GitHub OAuth 2.0 Authentication**
✅ **Automatic PR Sync with Pagination** (handles 1000+ PRs)
✅ **Rate Limiting Handling** (Smart API request management)
✅ **Email Alerts** (Score changes, achievements unlocked)
✅ **PR Validator** (Check any PR before submitting)
✅ **Data Persistence** (SQLite database)
✅ **Admin Dashboard** (Track all PRs and analytics)
✅ **Beautiful Modern UI** (Tailwind CSS + Animations)
✅ **Sync History Logs** (Track all API operations)
✅ **User Settings** (Alert preferences, email management)

---

## 🚀 Quick Start (5 Minutes)

### Prerequisites
- Python 3.8+
- pip
- GitHub OAuth Application

### 1. Create GitHub OAuth App

1. Go to https://github.com/settings/developers
2. Click "OAuth Apps" → "New OAuth App"
3. Fill in:
   - **Application name**: GSSoC Tracker
   - **Homepage URL**: `http://localhost:5000`
   - **Authorization callback URL**: `http://localhost:5000/authorize`
4. Copy your **Client ID** and **Client Secret**

### 2. Clone & Setup

```bash
# Clone repo
git clone <your-repo-url>
cd gssoc-tracker-flask

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env with your values
# GITHUB_CLIENT_ID=your_client_id
# GITHUB_CLIENT_SECRET=your_client_secret
# SECRET_KEY=your_secret_key
# SMTP_USER=your_email@gmail.com
# SMTP_PASS=your_app_password
```

### 3. Initialize Database

```bash
flask init-db
```

### 4. Run Application

```bash
flask run
```

Visit http://localhost:5000 🎉

---

## 📧 Email Setup (Gmail)

### 1. Enable 2FA on Gmail Account
https://myaccount.google.com/security

### 2. Generate App Password
- Go to https://myaccount.google.com/apppasswords
- Select "Mail" and "Windows Computer"
- Copy the 16-character password

### 3. Add to .env
```
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_16_char_app_password
```

### Test Email
```bash
# The app will send an email when syncing PRs
```

---

## 🔧 Configuration Options

### `.env` File Options

```
# Flask
FLASK_ENV=development          # development or production
SECRET_KEY=your-secret-key     # Change in production
DATABASE_URL=sqlite:///tracker.db

# GitHub OAuth
GITHUB_CLIENT_ID=your_id
GITHUB_CLIENT_SECRET=your_secret

# Email (Optional)
SMTP_USER=email@gmail.com
SMTP_PASS=app_password

# App Config
APP_URL=http://localhost:5000  # For production: https://yourdomain.com
HOST=0.0.0.0
PORT=5000

# API Rate Limiting
GITHUB_API_DELAY=0.1           # Delay between requests (seconds)
```

---

## 📊 Database Schema

### Users Table
- Stores GitHub user info
- Access tokens
- Score metrics
- Alert preferences
- Sync tracking

### PRs Table
- Individual PR data
- Points calculation
- Labels and validation
- Merge history

### Alerts Table
- Alert history
- Email delivery status
- Alert type tracking

### SyncLogs Table
- API sync operations
- Rate limit tracking
- Error logging
- Performance metrics

---

## 🌐 Deployment

### Option 1: Heroku

```bash
# Install Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli

# Login and create app
heroku login
heroku create your-app-name

# Add PostgreSQL
heroku addons:create heroku-postgresql:hobby-dev

# Set environment variables
heroku config:set GITHUB_CLIENT_ID=your_id
heroku config:set GITHUB_CLIENT_SECRET=your_secret
heroku config:set SECRET_KEY=your_key
heroku config:set SMTP_USER=email@gmail.com
heroku config:set SMTP_PASS=app_password

# Update DATABASE_URL in .env to use heroku
# Deploy
git push heroku main
```

### Option 2: Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

### Option 3: PythonAnywhere

1. Sign up at pythonanywhere.com
2. Upload files
3. Set up Web app (Flask)
4. Configure environment variables
5. Enable HTTPS

### Option 4: VPS (DigitalOcean, Linode, AWS)

```bash
# Install Python 3.9+
sudo apt update
sudo apt install python3.9 python3-pip nginx

# Clone repo
git clone <repo>
cd gssoc-tracker-flask

# Setup virtual environment
python3.9 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure Gunicorn
pip install gunicorn

# Create systemd service
sudo nano /etc/systemd/system/gssoc.service
```

---

## 🐛 Troubleshooting

### "Rate Limited" Error

**Problem**: API returns 403 errors

**Solution**:
1. Use GitHub personal access token (higher limits)
2. Increase `GITHUB_API_DELAY` in .env
3. Implement caching (see below)

**Fix**:
```python
# In app.py - Add token to queries
client = GitHubAPIClient(user.access_token)  # Uses user's token (5000 req/hr)
```

### "All PRs Not Showing"

**Problem**: Only showing first 100 PRs

**Solution**:
The app now handles pagination automatically!
- Fetches up to 10 pages (1000 PRs)
- Adds 0.1s delay between requests
- Handles rate limits gracefully

**Debug**:
```bash
# Check sync logs
flask shell
>>> from app import SyncLog, User
>>> user = User.query.first()
>>> logs = SyncLog.query.filter_by(user_id=user.id).all()
>>> for log in logs: print(f"Total found: {log.total_prs_found}, Added: {log.new_prs_added}")
```

### "Emails Not Sending"

**Problem**: Alert emails not received

**Solutions**:
1. Check SMTP credentials in .env
2. Verify Gmail app password (16 characters)
3. Check spam folder
4. Enable "Less secure app access" (Gmail)

**Test**:
```bash
flask shell
>>> from app import send_email_alert, User, Alert
>>> user = User.query.first()
>>> alert = Alert(user_id=user.id, title="Test", message="Test alert")
>>> send_email_alert(user, alert)  # True = success
```

### "Database Locked"

**Problem**: SQLAlchemy database error

**Solution**:
```bash
# Remove old database
rm tracker.db

# Reinitialize
flask init-db
```

---

## 📈 Usage Examples

### Sync PRs Programmatically

```python
from app import app, User, track_prs

with app.app_context():
    user = User.query.filter_by(username='octocat').first()
    # Sync is now done in the /api/track endpoint
```

### Send Email Alerts Manually

```bash
flask send-pending-alerts
```

### Query User Data

```python
from app import app, User, PR

with app.app_context():
    user = User.query.filter_by(username='username').first()
    prs = PR.query.filter_by(user_id=user.id).all()
    print(f"PRs: {len(prs)}, Points: {user.total_points}")
```

---

## 🔒 Security Best Practices

1. **Never commit .env** (add to .gitignore)
2. **Use HTTPS in production** (enable on your server)
3. **Rotate SECRET_KEY** regularly
4. **Use PostgreSQL for production** (not SQLite)
5. **Enable CORS only for trusted domains**
6. **Rate limit endpoints** (implement Flask-Limiter)
7. **Use environment variables** for all secrets
8. **Regular database backups**

---

## 📝 API Endpoints

### Authentication
- `GET /` - Home page
- `GET /login` - GitHub OAuth login
- `GET /authorize` - OAuth callback
- `GET /logout` - Logout

### Dashboard
- `GET /dashboard` - Main dashboard
- `POST /api/track` - Sync PRs
- `GET /api/user-data` - User profile & PR list
- `GET /api/alerts` - User alerts

### Validation
- `GET /pr-validator` - Validator page
- `POST /api/validate-pr` - Validate single PR

### Settings
- `GET /settings` - Settings page
- `POST /api/settings` - Update settings
- `GET /sync-status` - Sync history

---

## 📊 Monitoring

### Check Application Logs

```bash
# Production logs (Gunicorn)
sudo journalctl -u gssoc -f

# Application errors
tail -f app.log
```

### Monitor Database

```bash
python
>>> from app import db, User, PR, SyncLog
>>> user_count = User.query.count()
>>> pr_count = PR.query.count()
>>> print(f"Users: {user_count}, PRs: {pr_count}")
```

---

## 🎯 Advanced Features

### Enable Caching

```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'redis'})

@app.route('/api/user-data')
@cache.cached(timeout=300)  # Cache for 5 minutes
def get_user_data():
    pass
```

### Add Rate Limiting

```python
from flask_limiter import Limiter

limiter = Limiter(app)

@app.route('/api/track', methods=['POST'])
@limiter.limit("5 per minute")  # Max 5 syncs per minute
def track_prs():
    pass
```

### Enable Background Jobs

```python
from celery import Celery

celery = Celery(app.name)

@celery.task
def send_daily_alerts():
    # Send alerts to all users
    pass
```

---

## 📚 Additional Resources

- Flask Docs: https://flask.palletsprojects.com/
- Authlib Docs: https://docs.authlib.org/
- SQLAlchemy Docs: https://docs.sqlalchemy.org/
- Tailwind CSS: https://tailwindcss.com/
- GitHub API: https://docs.github.com/en/rest

---

## 🤝 Contributing

Found a bug? Have suggestions?

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License - See LICENSE file for details

---

## 🙋 Support

For help, issues, or questions:
1. Check Troubleshooting section above
2. Review GitHub Issues
3. Contact maintainers

---

**Version**: 2.5  
**Last Updated**: July 2026  
**Status**: Production Ready ✅

Made with ❤️ for GSSoC 2026
