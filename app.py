import os
import sys
import logging
from functools import wraps
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from models import db, User, Design, Furniture, Booking
from tools.room_analyzer import RoomAnalyzer
from agents.interior_agent import InteriorDesignAgent
from PIL import Image
from flask_caching import Cache
from flask_socketio import SocketIO, emit
from itsdangerous import URLSafeSerializer
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
import cloudinary
import cloudinary.uploader
import uuid
import bleach
import filetype
import json

from config import config

app = Flask(__name__)
env = os.environ.get('FLASK_ENV', 'default')
app.config.from_object(config[env])

csrf = CSRFProtect(app)
share_serializer = URLSafeSerializer(app.config['SECRET_KEY'])
limiter = Limiter(get_remote_address, app=app, default_limits=["200 per day", "50 per hour"])

app.config['CACHE_TYPE'] = 'SimpleCache'
app.config['CACHE_DEFAULT_TIMEOUT'] = 300
cache = Cache(app)

socketio = SocketIO(app, cors_allowed_origins="*")

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
db.init_app(app)
# Ensure tables are created on startup (Fixes "Relation not found" errors)
with app.app_context():
    db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', 'No URI')
    masked_uri = db_uri.split('@')[-1] if db_uri and '@' in db_uri else 'No URI'
    sys.stderr.write(f"\n>>> DATABASE INIT START: {masked_uri}\n")
    try:
        db.create_all()
        sys.stderr.write(">>> DATABASE INIT: db.create_all() completed successfully.\n")
    except Exception as e:
        sys.stderr.write(f">>> DATABASE INIT ERROR: {str(e)}\n")
    sys.stderr.flush()

room_analyzer = RoomAnalyzer()
interior_agent = InteriorDesignAgent(room_analyzer)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    return dict(current_user=user)

@app.template_filter('from_json')
def from_json_filter(value):
    try:
        return json.loads(value)
    except:
        return {}

@app.route('/debug-db')
def debug_db():
    from sqlalchemy import inspect
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    return jsonify({
        'tables': tables,
        'uri_configured': bool(app.config.get('SQLALCHEMY_DATABASE_URI')),
        'env': os.environ.get('FLASK_ENV', 'default')
    })

@app.route('/api/init-db', methods=['POST'])
def manual_init_db():
    try:
        with app.app_context():
            db.create_all()
        return jsonify({'status': 'success', 'message': 'Database initialized manually'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = bleach.clean(request.form.get('username', ''))
        email = bleach.clean(request.form.get('email', ''))
        password = request.form.get('password')
        
        if not username or not email or not password:
            flash('Please fill out all fields.', 'error')
            return redirect(url_for('register'))
            
        if User.query.filter_by(email=email).first() or User.query.filter_by(username=username).first():
            flash('Email or username already exists.', 'error')
            return redirect(url_for('register'))
            
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            flash('Logged in successfully.', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('design'))
        else:
            flash('Invalid email or password.', 'error')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/design')
@login_required
def design():
    page = request.args.get('page', 1, type=int)
    pagination = Design.query.filter_by(user_id=session['user_id']).order_by(Design.id.desc()).paginate(page=page, per_page=6)
    
    user_designs = Design.query.filter_by(user_id=session['user_id']).all()
    recommended_styles = []
    if user_designs:
        style_counts = {}
        for d in user_designs:
            style_counts[d.style] = style_counts.get(d.style, 0) + 1
        top_style = max(style_counts, key=style_counts.get)
        complements = {
            'Modern Minimalist': ['Scandinavian', 'Industrial'],
            'Scandinavian': ['Modern Minimalist', 'Bohemian'],
            'Industrial': ['Modern Minimalist', 'Mid-Century'],
            'Bohemian': ['Scandinavian', 'Coastal'],
            'Mid-Century': ['Industrial', 'Traditional'],
            'Coastal': ['Bohemian', 'Farmhouse'],
            'Farmhouse': ['Coastal', 'Traditional'],
            'Traditional': ['Farmhouse', 'Mid-Century']
        }
        recommended_styles = complements.get(top_style, ['Modern Minimalist', 'Scandinavian'])[:2]
        
    return render_template('design.html', designs=pagination.items, pagination=pagination, recommended_styles=recommended_styles)

@app.route('/camera')
@login_required
def camera():
    return render_template('live_ar_camera.html')

@app.route('/api/upload_capture', methods=['POST'])
@login_required
@limiter.limit("5 per minute")
def upload_capture():
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
        
    file = request.files['image']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'No selected file or invalid extension'}), 400
        
    if file:
        socket_id = request.form.get('socket_id')
        def emit_progress(msg):
            if socket_id:
                socketio.emit('progress', {'message': msg}, room=socket_id)
                socketio.sleep(0)
        
        emit_progress('Saving uploaded image...')
        emit_progress('Uploading image to Cloudinary...')
        try:
            upload_result = cloudinary.uploader.upload(file, folder="gruha_alankara/rooms")
            filepath = upload_result.get('secure_url')
            public_id = upload_result.get('public_id')
            
            # For simplicity, we use the same URL for thumb (Cloudinary handles resizing)
            thumb_filepath = cloudinary.CloudinaryImage(public_id).build_url(width=300, height=300, crop="thumb")
        except Exception as e:
            print(f"Cloudinary Upload Error: {e}")
            return jsonify({'error': 'Cloud storage upload failed.'}), 500
        
        style_theme = bleach.clean(request.form.get('style_theme', 'Modern Minimalist'))
        room_type = bleach.clean(request.form.get('room_type', 'Living Room'))
        try:
            budget = float(request.form.get('budget', 5000))
        except ValueError:
            budget = 5000.0
        
        emit_progress(f'Initializing Vision Transformer for {style_theme} {room_type}...')
        
        @cache.memoize(timeout=3600)
        def get_ai_design(img_path, theme, bgtt, room_t):
            return interior_agent.generate_design(img_path, theme, bgtt, room_t)
            
        ai_result = get_ai_design(filepath, style_theme, budget, room_type)
        ai_result['input_image'] = filepath
        ai_result['thumb_image'] = thumb_filepath
        design_data_json = json.dumps(ai_result)
        
        emit_progress('Saving AI concepts to database...')
        
        new_design = Design(
            user_id=session['user_id'],
            title=f"{style_theme} {room_type}",
            room_type=room_type,
            style=style_theme,
            budget=budget,
            design_data=design_data_json
        )
        db.session.add(new_design)
        db.session.commit()
        
        return jsonify({
            'message': 'Image analyzed and design generated successfully', 
            'path': filepath,
            'design_id': new_design.id,
            'ai_result': ai_result
        }), 200

@app.route('/design/<int:design_id>')
@login_required
def view_design(design_id):
    design = Design.query.get_or_404(design_id)
    if design.user_id != session['user_id']:
        flash("You don't have permission to view that design.", "error")
        return redirect(url_for('design'))
        
    design_data = json.loads(design.design_data) if design.design_data else {}
    return render_template('design_detail.html', design=design, design_data=design_data)

@app.route('/design/<int:design_id>/delete', methods=['POST'])
@login_required
def delete_design(design_id):
    design = Design.query.get_or_404(design_id)
    if design.user_id == session['user_id']:
        db.session.delete(design)
        db.session.commit()
        flash("Design deleted successfully.", "success")
    return redirect(url_for('design'))

@app.route('/api/share/<int:design_id>', methods=['POST'])
@login_required
@limiter.limit("10 per minute")
def generate_share_link(design_id):
    design = Design.query.get_or_404(design_id)
    if design.user_id != session['user_id']:
        return jsonify({'error': 'Unauthorized'}), 403
    token = share_serializer.dumps(design.id)
    share_url = url_for('view_shared_design', token=token, _external=True)
    return jsonify({'url': share_url})

@app.route('/shared/<token>')
def view_shared_design(token):
    try:
        design_id = share_serializer.loads(token, max_age=None)
    except Exception:
        flash("Invalid or expired share link.", "error")
        return redirect(url_for('index'))
        
    design = Design.query.get_or_404(design_id)
    design_data = json.loads(design.design_data) if design.design_data else {}
    return render_template('design_detail.html', design=design, design_data=design_data, is_shared=True)

from gtts import gTTS

@app.route('/api/book_furniture', methods=['POST'])
@login_required
def book_furniture():
    data = request.json or {}
    item_id = data.get('item_id')
    item_name = data.get('item_name', 'furniture item')
    language = data.get('language', 'en')
    
    message = f"Excellent choice! Your {item_name} has been successfully added to your cart."
    if language == 'hi':
        message = f"बहुत बढ़िया! आपका {item_name} सफलतापूर्वक कार्ट में जुड़ गया है।"
    elif language == 'te':
        message = f"అద్భుతమైన ఎంపిక! మీ {item_name} కార్ట్‌కు విజయవంతంగా జోడించబడింది."
    elif language == 'ta':
        message = f"சிறந்த தேர்வு! உங்கள் {item_name} வெற்றிகரமாக சேர்க்கப்பட்டுள்ளது."
    elif language == 'mr':
        message = f"उत्कृष्ट निवड! तुमचे {item_name} यशस्वीरित्या कार्टमध्ये जोडले गेले आहे."
    elif language == 'bn':
        message = f"দারুণ পছন্দ! আপনার {item_name} সফলভাবে কার্টে যোগ করা হয়েছে।"
        
    try:
        tts = gTTS(text=message, lang=language)
        audio_filename = f"booking_{session['user_id']}_{item_id}_{language}.mp3"
        audio_path = os.path.join(app.config['UPLOAD_FOLDER'], audio_filename)
        tts.save(audio_path)
    except Exception as e:
        print(f"TTS Error: {e}")
        audio_filename = None
        
    return jsonify({
        'status': 'success',
        'message': message,
        'audio_url': f"/static/uploads/{audio_filename}" if audio_filename else None
    }), 200

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5002)
