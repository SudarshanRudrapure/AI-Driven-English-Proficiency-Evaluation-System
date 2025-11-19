import os
import io
import json
import time
import random

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, send_from_directory
)
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy

# Load .env file
load_dotenv()

# -----------------------------
# Flask Setup
# -----------------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret')

# Database setup
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///sdr_app.db')
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload folder
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# SQLAlchemy Init
db = SQLAlchemy(app)

# -----------------------------
# Optional OpenAI
# -----------------------------
OPENAI_KEY = os.getenv('OPENAI_API_KEY')
USE_OPENAI = bool(OPENAI_KEY)

if USE_OPENAI:
    import openai
    openai.api_key = OPENAI_KEY


# -----------------------------
# Database Models
# -----------------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=True)
    task = db.Column(db.String(100))
    raw_text = db.Column(db.Text)
    score = db.Column(db.Integer)
    created_at = db.Column(db.Float, default=time.time)


# Create tables
with app.app_context():
    db.create_all()


# -----------------------------
# Login Required Function
# -----------------------------
def require_login():
    if 'user' not in session:
        return redirect(url_for('login'))
    return None


# -----------------------------
# Routes
# -----------------------------
@app.route('/')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')


# -----------------------------
# Register
# -----------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        pwd = request.form.get('password')

        if not email or not pwd:
            return render_template('register.html', error='Provide email and password')

        if User.query.filter_by(email=email).first():
            return render_template('register.html', error='Email already exists')

        u = User(email=email, password=pwd)
        db.session.add(u)
        db.session.commit()

        session['user'] = u.email
        return redirect(url_for('home'))  # FIXED

    return render_template('register.html')


# -----------------------------
# Login
# -----------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        pwd = request.form.get('password')

        u = User.query.filter_by(email=email, password=pwd).first()
        if u:
            session['user'] = u.email
            return redirect(url_for('home'))  # FIXED

        return render_template('login.html', error='Invalid email or password')

    return render_template('login.html')


# -----------------------------
# Logout
# -----------------------------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))  # FIXED


# -----------------------------
# Protected Pages
# -----------------------------
@app.route('/readaloud')
def readaloud():
    check = require_login()
    if check: return check
    return render_template('read_aloud.html')


@app.route('/repeatsentence')
def repeatsentence():
    check = require_login()
    if check: return check
    return render_template('repeat_sentence.html')


@app.route('/summarize')
def summarize_page():
    check = require_login()
    if check: return check
    return render_template('summarize_gd.html')


@app.route('/typing')
def typing():
    check = require_login()
    if check: return check
    return render_template('typing.html')


@app.route('/correct')
def correct_page():
    check = require_login()
    if check: return check
    return render_template('correction.html')


# -----------------------------
# Uploads
# -----------------------------
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# -----------------------------
# API Helpers
# -----------------------------
def simulated_score(text):
    words = text.split()
    wcount = len(words)

    fluency = max(40, min(95, 70 + (wcount - 10)))
    pronunciation = random.randint(50, 90)
    content = int(min(100, 50 + len(set(words))))
    overall = int((fluency * 0.4 + pronunciation * 0.3 + content * 0.3))

    return {
        'fluency': fluency,
        'pronunciation': pronunciation,
        'content': content,
        'overall': overall,
        'remark': 'simulated'
    }


# -----------------------------
# Score Text API
# -----------------------------
@app.route('/api/score_text', methods=['POST'])
def api_score_text():
    data = request.json or {}
    text = data.get('text', '').strip()

    if not text:
        return jsonify({'error': 'no text'}), 400

    if USE_OPENAI:
        try:
            prompt = f"You are an English evaluator. Score fluency, pronunciation, content (0–100). Return JSON.\n\n{text}"

            resp = openai.ChatCompletion.create(
                model='gpt-4o-mini',
                messages=[{'role': 'user', 'content': prompt}],
                max_tokens=200
            )

            raw = resp['choices'][0]['message']['content']

            import re
            m = re.search(r'\{.*\}', raw, re.S)
            if m:
                return jsonify(json.loads(m.group(0)))
        except Exception as e:
            print("OPENAI ERROR:", e)

    result = simulated_score(text)

    user = User.query.filter_by(email=session.get('user')).first() if session.get('user') else None
    r = Result(user_id=user.id if user else None,
               task='score_text', raw_text=text,
               score=result['overall'])
    db.session.add(r)
    db.session.commit()

    return jsonify(result)


# -----------------------------
# Summarize API
# -----------------------------
@app.route('/api/summarize', methods=['POST'])
def api_summarize():
    data = request.json or {}
    text = data.get('text', '').strip()

    if not text:
        return jsonify({'error': 'no text'}), 400

    if USE_OPENAI:
        try:
            resp = openai.ChatCompletion.create(
                model='gpt-4o-mini',
                messages=[{'role': 'user', 'content': f"Summarize this in 2–4 sentences:\n{text}"}],
                max_tokens=200
            )
            summary = resp['choices'][0]['message']['content'].strip()
            return jsonify({'summary': summary})
        except:
            pass

    summary = text.replace('\n', ' ')
    if len(summary) > 300:
        summary = summary[:300] + "..."

    return jsonify({'summary': summary})


# -----------------------------
# Grammar Correction API
# -----------------------------
@app.route('/api/correct', methods=['POST'])
def api_correct():
    data = request.json or {}
    text = data.get('text', '').strip()

    if not text:
        return jsonify({'error': 'no text'}), 400

    if USE_OPENAI:
        try:
            prompt = f"Correct grammar and improve clarity. Return JSON {{'corrected':..., 'notes':...}}\n\n{text}"

            resp = openai.ChatCompletion.create(
                model='gpt-4o-mini',
                messages=[{'role': 'user', 'content': prompt}],
                max_tokens=300
            )

            ans = resp['choices'][0]['message']['content']
            import re
            m = re.search(r'\{.*\}', ans, re.S)
            if m:
                return jsonify(json.loads(m.group(0)))

            return jsonify({'corrected': ans, 'notes': 'openai raw'})
        except:
            pass

    corrected = text.replace(' teh ', ' the ').replace(' dont ', " don't ")
    return jsonify({'corrected': corrected, 'notes': 'simulated'})


# -----------------------------
# Typing Test API
# -----------------------------
@app.route('/api/typing_eval', methods=['POST'])
def api_typing_eval():
    data = request.json or {}
    typed = data.get('text', '')
    elapsed = float(data.get('time', 1.0))

    words = len(typed.split())
    wpm = round((words / elapsed) * 60, 2)

    return jsonify({'wpm': wpm, 'accuracy': 100.0, 'words': words})


# -----------------------------
# Audio Upload API
# -----------------------------
ALLOWED_EXT = {'wav', 'mp3', 'm4a', 'webm', 'ogg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT


@app.route('/api/upload_audio', methods=['POST'])
def upload_audio():
    if 'file' not in request.files:
        return jsonify({'error': 'no file'}), 400

    f = request.files['file']
    if f.filename == '' or not allowed_file(f.filename):
        return jsonify({'error': 'invalid file'}), 400

    fname = secure_filename(f.filename)
    path = os.path.join(app.config['UPLOAD_FOLDER'], fname)
    f.save(path)

    transcription = ""

    if USE_OPENAI:
        try:
            with open(path, 'rb') as af:
                resp = openai.Audio.transcriptions.create(
                    file=af,
                    model="whisper-1"
                )
                transcription = resp.get("text", "")
        except:
            pass

    if not transcription:
        transcription = "(simulated) Set OPENAI_API_KEY to enable Whisper."

    return jsonify({'transcription': transcription, 'file': f'/uploads/{fname}'})


# -----------------------------
# Run App
# -----------------------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
