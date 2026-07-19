# 🚀 Deployment Guide - GSSoC Flask Tracker

## Quick Deployment Options

### 1. Docker (Easiest)

```bash
# Clone repository
git clone <your-repo>
cd gssoc-tracker-flask

# Create .env file
cp .env.example .env
# Edit .env with your credentials

# Build and run
docker-compose up -d

# Initialize database
docker-compose exec web flask init-db

# View logs
docker-compose logs -f web

# Stop
docker-compose down
```

### 2. Heroku (5 minutes)

```bash
# Install Heroku CLI
brew install heroku/brew/heroku  # macOS
# or download from https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Create app
heroku create your-app-name

# Add database
heroku addons:create heroku-postgresql:hobby-dev

# Set environment variables
heroku config:set GITHUB_CLIENT_ID=your_id
heroku config:set GITHUB_CLIENT_SECRET=your_secret
heroku config:set SECRET_KEY=your_secret_key
heroku config:set SMTP_USER=your_email@gmail.com
heroku config:set SMTP_PASS=your_app_password
heroku config:set APP_URL=https://your-app-name.herokuapp.com

# Deploy
git push heroku main

# Initialize database
heroku run flask init-db

# Open app
heroku open

# View logs
heroku logs -t
```

### 3. Railway (Modern Alternative)

```bash
# Install Railway
npm install -g @railway/cli

# Login
railway login

# Initialize
railway init

# Deploy
railway up
```

### 4. PythonAnywhere (No Terminal Required)

1. Sign up at https://www.pythonanywhere.com
2. Upload project files
3. Create web app (Flask)
4. Configure Python 3.9
5. Set environment variables in web app config
6. Enable HTTPS
7. Done!

### 5. DigitalOcean / Linode (Ubuntu VPS)

```bash
# SSH into server
ssh root@your_ip

# Update system
apt update && apt upgrade -y

# Install dependencies
apt install python3.9 python3-pip python3-venv nginx supervisor git

# Clone repository
cd /home
git clone <your-repo>
cd gssoc-tracker-flask

# Setup virtual environment
python3.9 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn

# Create .env file
cp .env.example .env
nano .env  # Edit with your credentials

# Initialize database
flask init-db

# Create supervisor config
sudo nano /etc/supervisor/conf.d/gssoc.conf
```

Add to supervisor config:
```ini
[program:gssoc]
directory=/home/gssoc-tracker-flask
command=/home/gssoc-tracker-flask/venv/bin/gunicorn -w 4 -b 127.0.0.1:8000 app:app
user=www-data
autostart=true
autorestart=true
```

Continue:
```bash
# Start supervisor
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start gssoc

# Configure Nginx
sudo nano /etc/nginx/sites-available/gssoc
```

Add to Nginx config:
```nginx
server {
    listen 80;
    server_name your_domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Enable and restart:
```bash
sudo ln -s /etc/nginx/sites-available/gssoc /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Get SSL certificate (Let's Encrypt)
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your_domain.com
```

---

## Environment Variables Needed

Before deployment, gather these credentials:

### GitHub OAuth
1. Go to https://github.com/settings/developers
2. Create New OAuth App
3. Get: **Client ID** and **Client Secret**

### Gmail (for emails)
1. Enable 2FA: https://myaccount.google.com/security
2. App Passwords: https://myaccount.google.com/apppasswords
3. Get: **16-character App Password**

### Other
- **SECRET_KEY**: Generate with `python -c "import secrets; print(secrets.token_hex(32))"`
- **APP_URL**: Your deployment URL (http://localhost:5000, https://yourdomain.com, etc)

---

## Post-Deployment Checklist

- [ ] Database initialized (`flask init-db`)
- [ ] All environment variables set
- [ ] GitHub OAuth callback URL updated
- [ ] HTTPS enabled (for production)
- [ ] Email alerts working
- [ ] Logs accessible
- [ ] Monitoring set up
- [ ] Backups configured
- [ ] Domain DNS pointing to server
- [ ] SSL certificate valid

---

## Monitoring & Maintenance

### Check Application Status
```bash
# Docker
docker-compose ps

# Heroku
heroku ps

# VPS
sudo supervisorctl status gssoc
```

### View Logs
```bash
# Docker
docker-compose logs -f web

# Heroku
heroku logs -t

# VPS
tail -f /var/log/supervisor/gssoc-stdout.log
```

### Database Backup
```bash
# Docker
docker-compose exec web sqlite3 /app/instance/tracker.db ".backup '/backup/tracker.db'"

# Heroku (PostgreSQL)
heroku pg:backups:capture
heroku pg:backups:download

# VPS
sqlite3 /path/to/tracker.db ".backup '/backup/tracker.db'"
```

### Update Application
```bash
# Docker
git pull
docker-compose up -d --build

# Heroku
git push heroku main

# VPS
cd /home/gssoc-tracker-flask
git pull
source venv/bin/activate
pip install -r requirements.txt
flask init-db
sudo supervisorctl restart gssoc
```

---

## Troubleshooting Deployment

### Issue: Port already in use
```bash
# Find process using port
lsof -i :5000

# Kill process
kill -9 <PID>
```

### Issue: Database locked
```bash
# Docker
docker-compose exec web flask init-db

# VPS
rm /path/to/tracker.db
flask init-db
```

### Issue: Environment variables not loading
```bash
# Docker - restart
docker-compose down
docker-compose up -d

# Heroku
heroku config
heroku config:set KEY=value

# VPS - check .env file exists and has correct permissions
ls -la /home/gssoc-tracker-flask/.env
```

### Issue: Emails not sending
```bash
# Test SMTP
python -c "
import smtplib
from email.mime.text import MIMEText

msg = MIMEText('Test')
msg['From'] = 'your_email@gmail.com'
msg['To'] = 'recipient@example.com'
msg['Subject'] = 'Test'

with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
    server.login('your_email@gmail.com', 'your_app_password')
    server.send_message(msg)
    print('Email sent!')
"
```

---

## Production Best Practices

### 1. Use PostgreSQL
```bash
# Docker Compose - uncomment postgres section
# VPS - install: sudo apt install postgresql postgresql-contrib
```

### 2. Enable HTTPS
```bash
# Heroku - automatic
# Docker - use nginx reverse proxy
# VPS - use Let's Encrypt: certbot
```

### 3. Set up monitoring
```bash
# Application monitoring
# - Error tracking (Sentry)
# - Performance monitoring (New Relic)
# - Uptime monitoring (UptimeRobot)
```

### 4. Regular backups
```bash
# Automated backup script
0 2 * * * /home/backup_db.sh >> /var/log/backup.log 2>&1
```

### 5. Security hardening
```bash
# Update dependencies regularly
pip install --upgrade -r requirements.txt

# Run security checks
bandit app.py
safety check
```

---

## Scaling Tips

### For High Traffic
1. Use PostgreSQL (not SQLite)
2. Add Redis caching
3. Use load balancer (Nginx, HAProxy)
4. Horizontal scaling (multiple instances)
5. CDN for static files
6. Database connection pooling

### Database Optimization
```python
# Add indexes
class PR(db.Model):
    __table_args__ = (
        db.Index('idx_user_id_merged', 'user_id', 'merged_at'),
    )
```

### API Rate Limiting
```python
from flask_limiter import Limiter

limiter = Limiter(app)

@app.route('/api/track')
@limiter.limit("5 per minute")
def track_prs():
    pass
```

---

## Getting Help

- 📖 Check SETUP.md for setup details
- 📺 Watch tutorials for your platform
- 💬 Join community Discord/Slack
- 🐛 GitHub Issues for bugs
- 📧 Email support team

---

**Last Updated**: July 2026  
**Version**: 2.5  
**Status**: Production Ready ✅
