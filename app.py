"""
GSSoC PR Tracker - Flask Application
Enhanced with GitHub Auth, Data Tracking, PR Validator, Email Alerts, Rate Limiting, and Vercel Serverless Hardening
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, g
from flask_sqlalchemy import SQLAlchemy
from authlib.integrations.flask_client import OAuth
from functools import wraps
from cryptography.fernet import Fernet
import requests
import os
from datetime import datetime, timedelta
import base64
import math
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Automatically adapt to Supabase Postgres URL or fall back to local SQLite for fallback safety
database_url = os.getenv('DATABASE_URL')
if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///tracker.db'

# Security Hardening: Cookie configurations (Perfect for stateless Vercel cookies)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True, # Enforced secure cookies for Vercel HTTPS
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=timedelta(days=30)
)

# Add this right below app.config['SQLALCHEMY_DATABASE_URI'] = ...
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 300,
}

db = SQLAlchemy(app)

# NOTE: Local filesystem session engine removed so cookies are stored client-side securely.

# ============================================================================
# ENCRYPTION SETUP FOR TOKENS
# ============================================================================
_env_key = os.getenv('ENCRYPTION_KEY')
if not _env_key:
    _raw = app.config['SECRET_KEY'].encode('utf-8')
    _padded = _raw.ljust(32, b'0')[:32]
    _env_key = base64.urlsafe_b64encode(_padded)

cipher_suite = Fernet(_env_key)

def encrypt_token(token_str):
    if not token_str: return None
    return cipher_suite.encrypt(token_str.encode('utf-8')).decode('utf-8')

def decrypt_token(encrypted_str):
    if not encrypted_str: return None
    try:
        return cipher_suite.decrypt(encrypted_str.encode('utf-8')).decode('utf-8')
    except Exception:
        return None

# ============================================================================
# OAUTH CONFIGURATION
# ============================================================================
oauth = OAuth(app)
github = oauth.register(
    name='github',
    client_id=os.getenv('GITHUB_CLIENT_ID'),
    client_secret=os.getenv('GITHUB_CLIENT_SECRET'),
    access_token_url='https://github.com/login/oauth/access_token',
    authorize_url='https://github.com/login/oauth/authorize',
    api_base_url='https://api.github.com/',
    client_kwargs={'scope': 'user:email public_repo'},
)

# ============================================================================
# DATABASE MODELS
# ============================================================================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    github_id = db.Column(db.Integer, unique=True, nullable=False)
    username = db.Column(db.String(120), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    avatar_url = db.Column(db.String(255))
    access_token = db.Column(db.Text) 
    total_points = db.Column(db.Integer, default=0)
    pr_count = db.Column(db.Integer, default=0)
    badge_tier = db.Column(db.String(50), default='Participant')
    predicted_rank = db.Column(db.Integer)
    percentile = db.Column(db.Integer)
    quality_rate = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_tracked = db.Column(db.DateTime)
    
    enable_alerts = db.Column(db.Boolean, default=True)
    alert_frequency = db.Column(db.String(20), default='daily')
    last_alert_sent = db.Column(db.DateTime)
    last_notified_points = db.Column(db.Integer, default=0)
    
    last_api_call = db.Column(db.DateTime)
    total_prs_synced = db.Column(db.Integer, default=0)
    
    prs = db.relationship('PR', backref='user', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='user', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'avatar_url': self.avatar_url,
            'total_points': self.total_points,
            'pr_count': self.pr_count,
            'badge_tier': self.badge_tier,
            'predicted_rank': self.predicted_rank,
            'percentile': self.percentile,
            'quality_rate': self.quality_rate,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'total_prs_synced': self.total_prs_synced,
        }

class PR(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    github_pr_id = db.Column(db.BigInteger)
    title = db.Column(db.String(255))
    url = db.Column(db.String(255))
    repo_name = db.Column(db.String(255))
    merged_at = db.Column(db.DateTime)
    points = db.Column(db.Integer, default=0)
    difficulty_level = db.Column(db.String(50))
    quality_label = db.Column(db.String(50))
    type_labels = db.Column(db.JSON)
    is_valid = db.Column(db.Boolean, default=True)
    blocking_labels = db.Column(db.JSON)
    tracked_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'url': self.url,
            'repo_name': self.repo_name,
            'merged_at': self.merged_at.isoformat() if self.merged_at else None,
            'points': self.points,
            'difficulty_level': self.difficulty_level,
            'quality_label': self.quality_label,
            'type_labels': self.type_labels,
            'is_valid': self.is_valid,
        }

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    alert_type = db.Column(db.String(50))
    title = db.Column(db.String(255))
    message = db.Column(db.Text)
    old_value = db.Column(db.String(255))
    new_value = db.Column(db.String(255))
    email_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime)

class SyncLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_prs_found = db.Column(db.Integer, default=0)
    new_prs_added = db.Column(db.Integer, default=0)
    points_changed = db.Column(db.Integer, default=0)
    rate_limit_remaining = db.Column(db.Integer)
    sync_duration = db.Column(db.Float)
    status = db.Column(db.String(20))
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ============================================================================
# CONSTANTS & STRATEGIES
# ============================================================================
DIFFICULTY_MAP = {"level:beginner": 20, "level:intermediate": 35, "level:advanced": 55, "level:critical": 80}
QUALITY_MAP = {"quality:clean": 1.2, "quality:exceptional": 1.5}
TYPE_MAP = {"type:bug": 10, "type:feature": 10, "type:docs": 5, "type:testing": 10, "type:refactor": 10, "type:design": 10, "type:accessibility": 15, "type:performance": 15, "type:security": 20, "type:devops": 15, "type:cloud": 20, "type:ui/ux": 15, "type:web3": 20, "type:ml-ai": 20}
BLOCKING_LABELS = ["gssoc:invalid", "gssoc:spam", "gssoc:ai-slop"]

# ============================================================================
# AUTHENTICATION & DECORATORS
# ============================================================================
@app.before_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = User.query.get(user_id)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None:
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================================
# GITHUB API HELPERS
# ============================================================================
class GitHubAPIClient:
    def __init__(self, access_token=None):
        self.access_token = access_token
        self.base_url = "https://api.github.com"
        self.rate_limit_reset = None
        self.rate_limit_remaining = None
        self.page_delay = float(os.getenv('GITHUB_API_DELAY', 0.1))
    
    def _get_headers(self):
        headers = {'Accept': 'application/vnd.github.v3+json'}
        if self.access_token:
            headers['Authorization'] = f'token {self.access_token}'
        return headers
    
    def _handle_rate_limit(self, response):
        self.rate_limit_remaining = int(response.headers.get('X-RateLimit-Remaining', 0))
        self.rate_limit_reset = int(response.headers.get('X-RateLimit-Reset', 0))
        
        if response.status_code == 403:
            reset_time = datetime.fromtimestamp(self.rate_limit_reset)
            wait_time = (reset_time - datetime.utcnow()).total_seconds()
            if wait_time > 0:
                time.sleep(min(wait_time, 3600))
    
    def get_user_prs(self, username, page=1, per_page=100):
        query = f"author:{username} type:pr is:merged label:gssoc:approved created:>=2026-05-01"
        url = f"{self.base_url}/search/issues"
        params = {'q': query, 'per_page': per_page, 'page': page, 'sort': 'updated', 'order': 'desc'}
        try:
            resp = requests.get(url, headers=self._get_headers(), params=params, timeout=10)
            self._handle_rate_limit(resp)
            if resp.status_code == 200:
                return resp.json(), True
            elif resp.status_code == 403:
                return {'error': 'Rate limited'}, False
            else:
                return {'error': f'API error: {resp.status_code}'}, False
        except Exception as e:
            return {'error': str(e)}, False
    
    def get_pr_details(self, owner, repo, pr_number):
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}"
        try:
            resp = requests.get(url, headers=self._get_headers(), timeout=10)
            self._handle_rate_limit(resp)
            if resp.status_code == 200:
                return resp.json(), True
            else:
                return {'error': f'API error: {resp.status_code}'}, False
        except Exception as e:
            return {'error': str(e)}, False

def calculate_pr_score(labels):
    labels_lower = [l.lower() for l in labels]
    if any(bl in labels_lower for bl in BLOCKING_LABELS):
        return 0, False, None
    
    base = 50
    diff_score = 20
    difficulty_level = None
    for level, points in DIFFICULTY_MAP.items():
        if level in labels_lower:
            diff_score = max(diff_score, points)
            difficulty_level = level.replace('level:', '')
    
    multiplier = 1.0
    quality_label = None
    for quality, mult in QUALITY_MAP.items():
        if quality in labels_lower:
            multiplier = max(multiplier, mult)
            quality_label = quality.replace('quality:', '')
    
    type_score = 0
    type_labels = []
    for type_label, points in TYPE_MAP.items():
        if type_label in labels_lower:
            type_score += points
            type_labels.append(type_label.replace('type:', ''))
    
    final_score = base + (diff_score * multiplier) + type_score
    if final_score > 175: final_score = 175
    
    return final_score, True, {'difficulty': difficulty_level, 'quality': quality_label, 'types': type_labels}

def predict_rank(total_points):
    TOTAL_CONTRIBUTORS = 40000
    if total_points >= 500: percentile = 95
    elif total_points >= 300: percentile = 80
    elif total_points >= 150: percentile = 50
    elif total_points >= 75: percentile = 25
    else: percentile = 10
    estimated_rank = round(TOTAL_CONTRIBUTORS * (100 - percentile) / 100)
    return estimated_rank, percentile

def get_badge_tier(points):
    if points >= 500: return "Trailblazer 🔥", "text-red-500"
    elif points >= 300: return "Expert 🚀", "text-orange-500"
    elif points >= 200: return "Adventurer 🎯", "text-blue-500"
    elif points >= 100: return "Explorer 🌟", "text-yellow-500"
    elif points >= 50: return "Contributor ⭐", "text-green-500"
    return "Participant 🤝", "text-gray-500"

# ============================================================================
# EMAIL ALERTS
# ============================================================================
def send_email_alert(user, alert):
    try:
        SMTP_USER = os.getenv('SMTP_USER')
        SMTP_PASS = os.getenv('SMTP_PASS')
        if not SMTP_USER or not SMTP_PASS: return False
        
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = user.email
        msg['Subject'] = f"🎯 GSSoC Alert: {alert.title}"
        
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f5f5f5; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 10px;">
                    <h2 style="color: #ff6b6b;">{alert.title}</h2>
                    <p>{alert.message}</p>
                    <hr style="border: none; border-top: 1px solid #eee;">
                    <p><a href="{os.getenv('APP_URL', 'http://localhost:5000')}/dashboard" 
                           style="background-color: #ff6b6b; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                        View Your Profile
                    </a></p>
                </div>
            </body>
        </html>
        """
        msg.attach(MIMEText(body, 'html'))
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        
        alert.email_sent = True
        alert.sent_at = datetime.utcnow()
        db.session.commit()
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def should_send_alert(user):
    if not user.last_alert_sent: return True
    if user.alert_frequency == 'instant': return True
    elif user.alert_frequency == 'daily': return (datetime.utcnow() - user.last_alert_sent) >= timedelta(days=1)
    elif user.alert_frequency == 'weekly': return (datetime.utcnow() - user.last_alert_sent) >= timedelta(weeks=1)
    return False

# ============================================================================
# VERCEL INITIALIZATION HOOK
# ============================================================================
# This ensures tables are automatically generated on Supabase when Vercel boots up the serverless context
with app.app_context():
    db.create_all()

# ============================================================================
# ROUTES
# ============================================================================
@app.route('/')
def index():
    if g.user:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login')
def login():
    redirect_uri = url_for('authorize', _external=True)
    return github.authorize_redirect(redirect_uri)

@app.route('/authorize')
def authorize():
    try:
        token = github.authorize_access_token()
        resp = requests.get('https://api.github.com/user', headers={'Authorization': f'token {token["access_token"]}'})
        user_info = resp.json()
        
        encrypted_token = encrypt_token(token['access_token'])
        
        user = User.query.filter_by(github_id=user_info['id']).first()
        if not user:
            user = User(
                github_id=user_info['id'],
                username=user_info['login'],
                email=user_info['email'] or f"{user_info['login']}@github.com",
                avatar_url=user_info['avatar_url'],
                access_token=encrypted_token
            )
            db.session.add(user)
        else:
            user.access_token = encrypted_token
            user.updated_at = datetime.utcnow()
        
        db.session.commit()
        session.permanent = True
        session['user_id'] = user.id
        
        return redirect(url_for('dashboard'))
    except Exception as e:
        print(f"Authorization error: {e}")
        return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=g.user)

# Anti-AdBlock Neutral endpoint name
@app.route('/api/update-data', methods=['POST'])
@login_required
def track_prs():
    user = g.user
    start_time = time.time()
    try:
        raw_token = decrypt_token(user.access_token)
        client = GitHubAPIClient(raw_token)
        
        old_points = user.total_points
        total_points = 0
        pr_count = 0
        quality_count = 0
        new_prs = 0
        page = 1
        max_pages = 10
        total_found = 0
        
        while page <= max_pages:
            data, success = client.get_user_prs(user.username, page=page, per_page=100)
            if not success:
                sync_log = SyncLog(user_id=user.id, status='failed', error_message=data.get('error', 'Unknown error'), rate_limit_remaining=client.rate_limit_remaining, sync_duration=time.time() - start_time)
                db.session.add(sync_log)
                db.session.commit()
                return jsonify({'error': data.get('error', 'API error')}), 400
            
            if 'items' not in data or not data['items']: break
            total_found = data.get('total_count', 0)
            
            for pr_item in data['items']:
                labels = [l['name'] for l in pr_item.get('labels', [])]
                score, is_valid, label_info = calculate_pr_score(labels)
                existing_pr = PR.query.filter_by(user_id=user.id, github_pr_id=pr_item['id']).first()
                
                if not existing_pr:
                    try: merged_at = datetime.fromisoformat(pr_item['closed_at'].replace('Z', '+00:00')) if pr_item.get('closed_at') else None
                    except: merged_at = None
                    pr = PR(
                        user_id=user.id, github_pr_id=pr_item['id'], title=pr_item.get('title', 'N/A'),
                        url=pr_item.get('html_url', ''), repo_name=pr_item.get('repository_url', '').split('/')[-1] if pr_item.get('repository_url') else 'N/A',
                        merged_at=merged_at, points=score, difficulty_level=label_info.get('difficulty') if label_info else None,
                        quality_label=label_info.get('quality') if label_info else None, type_labels=label_info.get('types', []) if label_info else [],
                        is_valid=is_valid, blocking_labels=[l for l in labels if l in BLOCKING_LABELS]
                    )
                    db.session.add(pr)
                    new_prs += 1
                else:
                    existing_pr.points = score
                    existing_pr.is_valid = is_valid
                    existing_pr.updated_at = datetime.utcnow()
                
                if is_valid:
                    total_points += score
                    pr_count += 1
                    if label_info and label_info.get('quality'): quality_count += 1
            
            if page < max_pages and data['items']: time.sleep(client.page_delay)
            page += 1
        
        if pr_count > 0: total_points += 25
        
        quality_rate = (quality_count / pr_count * 100) if pr_count > 0 else 0
        predicted_rank, percentile = predict_rank(total_points)
        badge_tier, _ = get_badge_tier(total_points)
        
        points_changed = total_points - old_points
        achievements_unlocked = []
        
        if points_changed != 0:
            old_tier, _ = get_badge_tier(old_points)
            if old_tier != badge_tier: achievements_unlocked.append(f"🎖️ Reached {badge_tier} tier!")
            alert = Alert(
                user_id=user.id, alert_type='score_change', title=f'Score Updated: {old_points} → {total_points}',
                message=f'Your GSSoC score has increased by {points_changed} points! ({pr_count} valid PRs found)',
                old_value=str(old_points), new_value=str(total_points)
            )
            db.session.add(alert)
            
            # Executed synchronously to avoid SQLite/Postgres threading transaction context errors on serverless
            if should_send_alert(user): 
                send_email_alert(user, alert)
                user.last_alert_sent = datetime.utcnow()
        
        user.total_points = total_points
        user.pr_count = pr_count
        user.quality_rate = quality_rate
        user.predicted_rank = predicted_rank
        user.percentile = percentile
        user.badge_tier = badge_tier
        user.last_tracked = datetime.utcnow()
        user.total_prs_synced = total_found
        
        sync_log = SyncLog(user_id=user.id, total_prs_found=total_found, new_prs_added=new_prs, points_changed=points_changed, rate_limit_remaining=client.rate_limit_remaining, sync_duration=time.time() - start_time, status='success')
        db.session.add(sync_log)
        db.session.commit()
        
        return jsonify({
            'success': True, 'user': user.to_dict(), 'achievements': achievements_unlocked,
            'total_found': total_found, 'total_pages': math.ceil(total_found / 100) if total_found > 0 else 1,
            'sync_time': round(time.time() - start_time, 2), 'rate_limit_remaining': client.rate_limit_remaining
        })
    except Exception as e:
        sync_log = SyncLog(user_id=user.id, status='failed', error_message=str(e), sync_duration=time.time() - start_time)
        db.session.add(sync_log)
        db.session.commit()
        return jsonify({'error': str(e)}), 500

@app.route('/api/validate-pr', methods=['POST'])
def validate_pr():
    try:
        pr_url = request.json.get('url', '').strip()
        if not pr_url: 
            return jsonify({'error': 'PR URL is empty'}), 400
        
        # Robust URL Parsing
        # Supports: https://github.com/owner/repo/pull/123 or github.com/owner/repo/pull/123
        clean_url = pr_url.replace('https://', '').replace('http://', '').replace('github.com/', '')
        parts = clean_url.strip('/').split('/')
        
        if len(parts) < 4 or parts[2] != 'pull':
            return jsonify({'error': 'Invalid URL. Format: github.com/owner/repo/pull/number'}), 400
            
        owner, repo, pr_number = parts[0], parts[1], parts[3]
        
        client = GitHubAPIClient()
        pr_data, success = client.get_pr_details(owner, repo, pr_number)
        
        if not success: 
            return jsonify({'error': f'Could not fetch PR. {pr_data.get("error", "Check URL")}'}), 404
        
        # Safely handle missing labels or fields
        labels = [l['name'] for l in pr_data.get('labels', [])]
        created_at_str = pr_data.get('created_at')
        
        # Safely determine date
        is_after_may = False
        if created_at_str:
            try:
                # GitHub date format is YYYY-MM-DDTHH:MM:SSZ
                created_dt = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                is_after_may = created_dt >= datetime(2026, 5, 1, tzinfo=created_dt.tzinfo)
            except:
                is_after_may = False

        checks = {
            'merged': pr_data.get('merged', False),
            'has_gssoc_approved': 'gssoc:approved' in [l.lower() for l in labels],
            'no_blocking_labels': not any(bl in [l.lower() for l in labels] for bl in BLOCKING_LABELS),
            'created_after_may': is_after_may
        }
        
        is_valid = all(checks.values())
        score, _, label_info = calculate_pr_score(labels) if is_valid else (0, False, None)
        
        return jsonify({
            'valid': is_valid, 
            'checks': checks, 
            'title': pr_data.get('title', 'N/A'),
            'url': pr_data.get('html_url', pr_url), 
            'repo': f"{owner}/{repo}", 
            'labels': labels,
            'points': score, 
            'label_info': label_info,
            'reason': '✅ PR is valid!' if is_valid else '❌ PR does not meet criteria',
            'merged_at': pr_data.get('merged_at', 'N/A'), 
            'author': pr_data.get('user', {}).get('login', 'Unknown')
        })
    except Exception as e: 
        print(f"DEBUG VALIDATE ERROR: {str(e)}") # This will show up in Vercel logs
        return jsonify({'error': f'Validation error: {str(e)}'}), 500

@app.route('/api/user-data')
@login_required
def get_user_data():
    prs = PR.query.filter_by(user_id=g.user.id).order_by(PR.merged_at.desc()).all()
    difficulty_dist = {}
    type_dist = {}
    for pr in prs:
        if pr.difficulty_level: difficulty_dist[pr.difficulty_level] = difficulty_dist.get(pr.difficulty_level, 0) + 1
        if pr.type_labels:
            for t in pr.type_labels: type_dist[t] = type_dist.get(t, 0) + 1
    
    return jsonify({
        'user': g.user.to_dict(), 'prs': [pr.to_dict() for pr in prs],
        'analytics': {'difficulty_distribution': difficulty_dist, 'type_distribution': type_dist, 'total_prs': len(prs), 'valid_prs': len([p for p in prs if p.is_valid])}
    })

@app.route('/api/alerts')
@login_required
def get_alerts():
    alerts = Alert.query.filter_by(user_id=g.user.id).order_by(Alert.created_at.desc()).limit(10).all()
    return jsonify({'alerts': [{'id': a.id, 'type': a.alert_type, 'title': a.title, 'message': a.message, 'created_at': a.created_at.isoformat(), 'email_sent': a.email_sent} for a in alerts]})

@app.route('/settings')
@login_required
def settings():
    return render_template('settings.html', user=g.user)

@app.route('/api/settings', methods=['POST'])
@login_required
def update_settings():
    data = request.json
    if 'enable_alerts' in data: g.user.enable_alerts = data['enable_alerts']
    if 'alert_frequency' in data: g.user.alert_frequency = data['alert_frequency']
    if 'email' in data: g.user.email = data['email']
    db.session.commit()
    return jsonify({'success': True, 'user': g.user.to_dict()})

@app.route('/pr-validator')
def pr_validator():
    return render_template('pr_validator.html')

@app.route('/sync-status')
@login_required
def sync_status():
    logs = SyncLog.query.filter_by(user_id=g.user.id).order_by(SyncLog.created_at.desc()).limit(5).all()
    return jsonify({'logs': [{'id': l.id, 'status': l.status, 'total_prs_found': l.total_prs_found, 'new_prs_added': l.new_prs_added, 'points_changed': l.points_changed, 'sync_duration': l.sync_duration, 'rate_limit_remaining': l.rate_limit_remaining, 'created_at': l.created_at.isoformat(), 'error_message': l.error_message} for l in logs]})

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    db.session.rollback()
    return render_template('500.html'), 500

@app.cli.command()
def init_db():
    db.create_all()
    print('Database initialized!')

@app.errorhandler(404)
def not_found(e):
    try:
        return render_template('404.html'), 404
    except:
        return "404 - Page Not Found", 404

@app.errorhandler(500)
def server_error(e):
    try:
        db.session.rollback()
    except:
        pass
    
    # Try to render 500.html, but default to text if it's missing
    try:
        if request.path.startswith('/api/'):
             return jsonify({'success': False, 'error': 'Server error'}), 500
        return render_template('500.html'), 500
    except:
        return "500 - Internal Server Error", 500

if __name__ == '__main__':
    app.run(
        debug=os.getenv('FLASK_ENV') == 'development', 
        host=os.getenv('HOST', '0.0.0.0'), 
        port=int(os.getenv('PORT', 5000)),
        use_reloader=False
    )