import os, sqlite3, uuid
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import Flask, g, render_template_string, request, redirect, url_for, flash, session, send_from_directory

APP_NAME = 'Joy Winners Education Consultancy'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(BASE_DIR, 'instance', 'joywinners.db'))
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-secret-before-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

BLUE='#0b4ea2'; RED='#e21d2f'

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exc):
    con = g.pop('db', None)
    if con: con.close()

def q(sql, args=(), one=False):
    cur = db().execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows

def execute(sql, args=()):
    cur = db().execute(sql, args); db().commit(); return cur.lastrowid

def slugify(s):
    return ''.join(c.lower() if c.isalnum() else '-' for c in s).strip('-').replace('--','-')

def save_file(field):
    f = request.files.get(field)
    if not f or not f.filename: return ''
    name = secure_filename(f.filename)
    ext = os.path.splitext(name)[1]
    new = f"{uuid.uuid4().hex}{ext}"
    f.save(os.path.join(UPLOAD_DIR, new))
    return '/static/uploads/' + new

def init_db():
    con = sqlite3.connect(DB_PATH); cur = con.cursor()
    cur.executescript('''
    CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY, username TEXT, email TEXT UNIQUE, password_hash TEXT, last_login TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS countries(id INTEGER PRIMARY KEY, name TEXT, slug TEXT UNIQUE, flag_image TEXT, banner_image TEXT, description TEXT, cost_living TEXT, tuition_fees TEXT, visa_requirements TEXT, scholarships TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS universities(id INTEGER PRIMARY KEY, country_id INTEGER, name TEXT, slug TEXT UNIQUE, ranking TEXT, website TEXT, logo TEXT, brochure TEXT, description TEXT, courses TEXT, tuition_fees TEXT, entry_requirements TEXT, scholarships_available TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS scholarships(id INTEGER PRIMARY KEY, country_id INTEGER, university_id INTEGER, title TEXT, category TEXT, description TEXT, eligibility TEXT, deadline TEXT, amount TEXT, application_link TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, title TEXT, description TEXT, event_date TEXT, event_time TEXT, venue TEXT, banner TEXT, registration_link TEXT, status TEXT, featured_universities TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS event_registrations(id INTEGER PRIMARY KEY, event_id INTEGER, name TEXT, email TEXT, phone TEXT, message TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, full_name TEXT, email TEXT UNIQUE, phone TEXT, country TEXT, password_hash TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, student_id INTEGER, country_id INTEGER, university_id INTEGER, course TEXT, status TEXT, remarks TEXT, passport TEXT, certificates TEXT, cv TEXT, english_test TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS news(id INTEGER PRIMARY KEY, title TEXT, slug TEXT UNIQUE, category TEXT, content TEXT, image TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY, name TEXT, email TEXT, phone TEXT, message TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
    ''')
    con.commit()
    if cur.execute('SELECT COUNT(*) FROM admins').fetchone()[0] == 0:
        cur.execute('INSERT INTO admins(username,email,password_hash,created_at) VALUES(?,?,?,?)', ('superadmin','admin@joywinners.com', generate_password_hash('ChangeMe123!'), datetime.utcnow().isoformat()))
    if cur.execute('SELECT COUNT(*) FROM countries').fetchone()[0] == 0:
        countries=[('Canada','Study in Canada with globally respected colleges, post-study opportunities and multicultural communities.','CAD 12,000–20,000/year','CAD 15,000–35,000/year','Study permit, proof of funds, admission letter and biometrics.','Entrance awards, merit awards and provincial scholarships.'),('Australia','World-class universities, practical courses and excellent graduate outcomes.','AUD 18,000–30,000/year','AUD 20,000–45,000/year','Subclass 500 student visa, OSHC, proof of funds and GTE/GS.','Destination Australia and university merit scholarships.'),('United Kingdom','Prestigious universities, short degree durations and rich career pathways.','GBP 10,000–18,000/year','GBP 12,000–35,000/year','CAS, student visa, proof of funds and English requirement.','Chevening, GREAT and university awards.'),('United States','Flexible education system, research excellence and vast course options.','USD 15,000–25,000/year','USD 20,000–55,000/year','I-20, F-1 visa interview, SEVIS and proof of funds.','Merit aid, assistantships and institutional grants.'),('Germany','Affordable tuition, engineering excellence and strong industry links.','EUR 10,000–13,000/year','Low to EUR 20,000/year','Admission letter, blocked account, health insurance and visa appointment.','DAAD and university scholarships.'),('Ireland','Friendly English-speaking destination with technology and business opportunities.','EUR 10,000–18,000/year','EUR 10,000–25,000/year','Irish student visa, finances, insurance and admission proof.','Government of Ireland and university awards.'),('New Zealand','Safe environment, quality education and work-friendly policies.','NZD 15,000–25,000/year','NZD 22,000–38,000/year','Fee paying student visa, funds, medical and insurance.','University excellence scholarships.')]
        for name,desc,cost,fees,visa,sch in countries:
            cur.execute('INSERT INTO countries(name,slug,description,cost_living,tuition_fees,visa_requirements,scholarships,created_at) VALUES(?,?,?,?,?,?,?,?)',(name,slugify(name),desc,cost,fees,visa,sch,datetime.utcnow().isoformat()))
    if cur.execute('SELECT COUNT(*) FROM universities').fetchone()[0] == 0:
        ids={r[1]:r[0] for r in cur.execute('SELECT id,name FROM countries').fetchall()}
        unis=[('University of Toronto','Canada','Top 25 global','Business, Computer Science, Engineering, Health Sciences','CAD 30,000+','Strong academics, English proficiency','Merit awards'),('University of Melbourne','Australia','Top 40 global','Business, IT, Engineering, Arts','AUD 35,000+','Academic transcripts, English proficiency','International merit'),('University of Manchester','United Kingdom','Top 35 global','Business, Law, Engineering, Medicine','GBP 24,000+','A-levels/equivalent, IELTS','Global Futures'),('Arizona State University','United States','Top innovation ranking','Business, Engineering, Computer Science','USD 32,000+','Transcripts, English proficiency','New American University'),('Technical University of Munich','Germany','Top European university','Engineering, Data Science, Management','EUR 6,000+','Degree prerequisites, English/German','DAAD options'),('Trinity College Dublin','Ireland','Top Irish university','Business, Science, Arts','EUR 20,000+','Transcripts, English proficiency','Global excellence'),('University of Auckland','New Zealand','Top NZ university','Business, Engineering, Health','NZD 35,000+','Transcripts, English proficiency','International excellence')]
        for name,country,rank,courses,fees,entry,sch in unis:
            cur.execute('INSERT INTO universities(country_id,name,slug,ranking,website,description,courses,tuition_fees,entry_requirements,scholarships_available,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(ids[country],name,slugify(name),rank,'https://example.com',f'{name} is a trusted Joy Winners partner option for international students.',courses,fees,entry,sch,datetime.utcnow().isoformat()))
    if cur.execute('SELECT COUNT(*) FROM events').fetchone()[0] == 0:
        events=[('Global Education Fair 2026','Meet university representatives and learn how to apply with Joy Winners.','2026-08-15','10:00','Joy Winners Office / Online','Open','Canada, UK, Australia'),('Visa Success Seminar','Practical guidance on student visa documents, interviews and timelines.','2026-09-05','14:00','Online Webinar','Open','All destinations'),('Scholarship Webinar','Discover fully funded and partial scholarships for upcoming intakes.','2026-10-12','16:00','Zoom','Open','Partner universities')]
        for e in events: cur.execute('INSERT INTO events(title,description,event_date,event_time,venue,status,featured_universities,created_at) VALUES(?,?,?,?,?,?,?,?)', (*e, datetime.utcnow().isoformat()))
    if cur.execute('SELECT COUNT(*) FROM scholarships').fetchone()[0] == 0:
        cid=cur.execute('SELECT id FROM countries LIMIT 1').fetchone()[0]; uid=cur.execute('SELECT id FROM universities LIMIT 1').fetchone()[0]
        cur.execute('INSERT INTO scholarships(country_id,university_id,title,category,description,eligibility,deadline,amount,application_link,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(cid,uid,'International Merit Scholarship','Partial Scholarships','Tuition discount for high-achieving international applicants.','Strong academic record and admission offer.','2026-12-01','Up to 50% tuition','/apply',datetime.utcnow().isoformat()))
    if cur.execute('SELECT COUNT(*) FROM news').fetchone()[0] == 0:
        cur.execute('INSERT INTO news(title,slug,category,content,created_at) VALUES(?,?,?,?,?)',('How to Start Your Study Abroad Journey','how-to-start-your-study-abroad-journey','Study Abroad News','Start early, choose the right course, prepare documents and speak with a licensed consultant for a stronger application.',datetime.utcnow().isoformat()))
    defaults={'phone':'+233 000 000 000','email':'info@joywinnersconsultancy.com','whatsapp':'233000000000','address':'Joy Winners Education Consultancy, Main Branch','facebook':'#','instagram':'#','linkedin':'#'}
    for k,v in defaults.items(): cur.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)',(k,v))
    con.commit(); con.close()

init_db()

def setting(k, default=''):
    r=q('SELECT value FROM settings WHERE key=?',(k,),True); return r['value'] if r else default

@app.context_processor
def inject():
    return dict(app_name=APP_NAME, setting=setting, blue=BLUE, red=RED, year=datetime.now().year)

def admin_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get('admin_id'): return redirect(url_for('admin_login'))
        return f(*a, **kw)
    return w

def student_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get('student_id'): return redirect(url_for('student_login'))
        return f(*a, **kw)
    return w

BASE='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{ title or app_name }}</title><meta name="description" content="Joy Winners Education Consultancy helps students apply to universities worldwide with visa, scholarship and application support."><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet"><style>:root{--blue:#0b4ea2;--red:#e21d2f;--light:#f5f8ff}body{font-family:Inter,Arial,sans-serif;color:#172033}.navbar{box-shadow:0 8px 25px #001a4412}.navbar-brand b{color:var(--blue)}.accent{color:var(--red)}.btn-primary{background:var(--blue);border-color:var(--blue)}.btn-danger,.bg-danger{background:var(--red)!important;border-color:var(--red)!important}.hero{background:linear-gradient(110deg,#062b5d,#0b4ea2 62%,#e21d2f);color:white;padding:95px 0;position:relative;overflow:hidden}.hero:after{content:"";position:absolute;right:-90px;top:-70px;width:360px;height:360px;background:#fff2;border-radius:50%}.section{padding:70px 0}.card{border:0;box-shadow:0 12px 35px #07285b14;border-radius:18px}.pill{display:inline-block;background:#eef5ff;color:var(--blue);padding:7px 13px;border-radius:999px;font-weight:700}.destination{min-height:210px;background:linear-gradient(145deg,#fff,#edf5ff)}.footer{background:#061b3b;color:#dbe8ff}.footer a{color:#fff}.stat{background:var(--light);border-left:5px solid var(--red);border-radius:12px;padding:18px}.table-wrap{overflow:auto}.logo-box{height:78px;display:flex;align-items:center;justify-content:center;background:#fff;border-radius:14px;font-weight:800;color:var(--blue);border:1px solid #e4ecfa}.admin-sidebar a{display:block;padding:10px 12px;border-radius:10px;color:#17325f;text-decoration:none}.admin-sidebar a:hover,.admin-sidebar a.active{background:#eaf3ff;color:var(--blue)}.form-control,.form-select{border-radius:12px;padding:11px}.badge-blue{background:#eaf3ff;color:#0b4ea2}.testimonial{border-top:4px solid var(--red)}</style></head><body><nav class="navbar navbar-expand-lg bg-white sticky-top"><div class="container"><a class="navbar-brand" href="{{ url_for('home') }}"><b>Joy Winners</b> <span class="accent">Education</span></a><button class="navbar-toggler" data-bs-toggle="collapse" data-bs-target="#nav"><span class="navbar-toggler-icon"></span></button><div id="nav" class="collapse navbar-collapse"><ul class="navbar-nav ms-auto"><li class="nav-item"><a class="nav-link" href="/">Home</a></li><li class="nav-item"><a class="nav-link" href="/about">About</a></li><li class="nav-item"><a class="nav-link" href="/destinations">Destinations</a></li><li class="nav-item"><a class="nav-link" href="/universities">Universities</a></li><li class="nav-item"><a class="nav-link" href="/services">Services</a></li><li class="nav-item"><a class="nav-link" href="/scholarships">Scholarships</a></li><li class="nav-item"><a class="nav-link" href="/events">Events</a></li><li class="nav-item"><a class="nav-link" href="/blog">Blogs</a></li><li class="nav-item"><a class="nav-link" href="/contact">Contact</a></li></ul><a class="btn btn-danger ms-lg-3" href="/apply">Apply Now</a></div></div></nav>{% with messages=get_flashed_messages(with_categories=true) %}{% if messages %}<div class="container mt-3">{% for cat,msg in messages %}<div class="alert alert-{{ 'danger' if cat=='error' else cat }}">{{ msg }}</div>{% endfor %}</div>{% endif %}{% endwith %}{{ body|safe }}<footer class="footer section pb-4"><div class="container"><div class="row g-4"><div class="col-md-4"><h4>Joy Winners Education Consultancy</h4><p>Trusted study abroad guidance, university applications, visa support and scholarship assistance.</p></div><div class="col-md-2"><h6>Explore</h6><a href="/destinations">Destinations</a><br><a href="/universities">Universities</a><br><a href="/events">Events</a><br><a href="/faqs">FAQs</a></div><div class="col-md-3"><h6>Contact</h6><p>{{ setting('address') }}<br>{{ setting('phone') }}<br>{{ setting('email') }}</p></div><div class="col-md-3"><h6>Quick Action</h6><a class="btn btn-danger" href="https://wa.me/{{ setting('whatsapp') }}">WhatsApp Us</a><a class="btn btn-outline-light ms-2" href="/student/login">Student Portal</a></div></div><hr><div class="d-flex justify-content-between flex-wrap"><small>© {{ year }} Joy Winners. All rights reserved.</small><small><a href="/admin/login">Admin</a></small></div></div></footer><script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script></body></html>'''

def page(body, title=None): return render_template_string(BASE, body=body, title=title)

@app.route('/')
def home():
    countries=q('SELECT * FROM countries LIMIT 7'); events=q('SELECT * FROM events WHERE status!="Closed" ORDER BY event_date LIMIT 3'); unis=q('SELECT * FROM universities LIMIT 8')
    body=render_template_string('''<section class="hero"><div class="container position-relative"><div class="row align-items-center"><div class="col-lg-7"><span class="pill bg-white">Global Study Opportunities</span><h1 class="display-4 fw-bold mt-3">Your trusted pathway to world-class education.</h1><p class="lead">Joy Winners Education Consultancy supports students with course selection, applications, scholarships, visas and pre-departure preparation.</p><a href="/apply" class="btn btn-danger btn-lg me-2">Apply Now</a><a href="/consultation" class="btn btn-light btn-lg me-2">Book Consultation</a><a href="/events" class="btn btn-outline-light btn-lg">Upcoming Events</a></div><div class="col-lg-5"><div class="card p-4 text-dark"><h4>Start your journey today</h4><p>Tell us your dream destination and our consultants will guide your next steps.</p><form method="post" action="/contact"><input class="form-control mb-2" name="name" placeholder="Full name" required><input class="form-control mb-2" name="email" type="email" placeholder="Email" required><input class="form-control mb-2" name="phone" placeholder="Phone"><textarea class="form-control mb-2" name="message" placeholder="Preferred destination"></textarea><button class="btn btn-primary w-100">Request a Call</button></form></div></div></div></div></section><section class="section"><div class="container"><div class="row g-4 align-items-center"><div class="col-lg-5"><span class="pill">About Joy Winners</span><h2 class="fw-bold mt-2">Professional education consultancy for ambitious students.</h2><p>We connect students with international universities and guide them from counselling to arrival. Our process is transparent, student-focused and built around successful outcomes.</p><a href="/about" class="btn btn-primary">Learn More</a></div><div class="col-lg-7"><div class="row g-3">{% for x in ['Licensed Consultants','Global University Partners','Visa Guidance','Scholarship Assistance','High Success Rate','Post-Arrival Support'] %}<div class="col-md-6"><div class="stat"><b>{{ x }}</b><p class="mb-0 small">Reliable support for every stage of your application.</p></div></div>{% endfor %}</div></div></div></div></section><section class="section bg-light"><div class="container"><div class="text-center mb-4"><span class="pill">Popular Study Destinations</span><h2 class="fw-bold">Choose your destination</h2></div><div class="row g-4">{% for c in countries %}<div class="col-md-4 col-lg-3"><a class="text-decoration-none text-dark" href="/destinations/{{ c.slug }}"><div class="card destination p-4 h-100"><h4>{{ c.name }}</h4><p>{{ c.description[:110] }}...</p><span class="text-danger fw-bold">Explore →</span></div></a></div>{% endfor %}</div></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-lg-7"><span class="pill">Upcoming Events</span><h2 class="fw-bold">Meet universities and consultants</h2>{% for e in events %}<div class="card p-3 mb-3"><div class="d-flex justify-content-between"><div><h5>{{ e.title }}</h5><p class="mb-1">{{ e.description }}</p><small>{{ e.event_date }} • {{ e.event_time }} • {{ e.venue }}</small></div><a class="btn btn-primary align-self-center" href="/events/{{ e.id }}">Register</a></div></div>{% endfor %}</div><div class="col-lg-5"><span class="pill">Success Stories</span><div class="card testimonial p-4 mt-2"><p class="fs-5">“Joy Winners helped me select the right university, prepare my documents and secure admission. Their visa guidance made the process clear.”</p><b>Akosua Mensah</b><br><small>Canada • Business Management</small></div><div class="card testimonial p-4 mt-3"><p>“The scholarship advice saved my family money and gave me confidence.”</p><b>Daniel Osei</b><br><small>United Kingdom • Computer Science</small></div></div></div></div></section><section class="section bg-light"><div class="container"><div class="text-center mb-4"><span class="pill">Partner Universities</span><h2 class="fw-bold">Universities we can help you apply to</h2></div><div class="row g-3">{% for u in unis %}<div class="col-6 col-md-3"><div class="logo-box">{{ u.name }}</div></div>{% endfor %}</div></div></section><section class="section"><div class="container"><div class="card p-4 p-md-5 bg-primary text-white"><div class="row align-items-center"><div class="col-md-8"><h2>Ready to win your admission?</h2><p class="mb-md-0">Apply now or book a consultation with Joy Winners Education Consultancy.</p></div><div class="col-md-4 text-md-end"><a class="btn btn-danger btn-lg" href="/apply">Apply Now</a></div></div></div></div></section>''', countries=countries, events=events, unis=unis)
    return page(body,'Home - Joy Winners')

@app.route('/about')
def about():
    body='''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">About Joy Winners</h1><p class="lead">Trusted education consultancy creating global opportunities for students.</p></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-lg-7"><h2>Company Profile</h2><p>Joy Winners Education Consultancy provides end-to-end support for students pursuing international education. We help with career counselling, destination selection, university applications, scholarships, visa documentation, accommodation and pre-departure guidance.</p><h3>Mission</h3><p>To empower students to access quality global education through honest, professional and personalized guidance.</p><h3>Vision</h3><p>To become a leading education consultancy recognized for successful outcomes and life-changing opportunities.</p></div><div class="col-lg-5"><div class="card p-4"><h3>CEO / Director Message</h3><p>“Our promise is to guide every student with integrity, clarity and care from first consultation to arrival on campus.”</p><b>Director, Joy Winners Education Consultancy</b></div></div></div><hr><h3>Core Values</h3><div class="row g-3">''' + ''.join([f'<div class="col-md-3"><div class="stat"><b>{x}</b><p class="mb-0 small">We practice this in every student interaction.</p></div></div>' for x in ['Integrity','Excellence','Student Success','Global Mindset']]) + '''</div><h3 class="mt-5">Our Team</h3><p>Our counsellors, admissions officers and visa support team work together to make your application journey smooth.</p><h3>Accreditation & Partnerships</h3><p>We collaborate with reputable universities, colleges and service partners across popular study destinations.</p></div></section>'''
    return page(body,'About Us')

@app.route('/destinations')
def destinations():
    rows=q('SELECT * FROM countries ORDER BY name')
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Study Destinations</h1><p class="lead">Compare countries, costs, visa requirements, scholarships and universities.</p></div></section><section class="section"><div class="container"><div class="row g-4">{% for c in rows %}<div class="col-md-6 col-lg-4"><div class="card p-4 h-100"><h3>Study in {{ c.name }}</h3><p>{{ c.description }}</p><a class="btn btn-primary" href="/destinations/{{ c.slug }}">View Details</a></div></div>{% endfor %}</div></div></section>''', rows=rows)
    return page(body,'Study Destinations')

@app.route('/destinations/<slug>')
def destination_detail(slug):
    c=q('SELECT * FROM countries WHERE slug=?',(slug,),True)
    if not c: return page('<section class="section"><div class="container"><h1>Destination not found</h1></div></section>'),404
    unis=q('SELECT * FROM universities WHERE country_id=?',(c['id'],))
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Study in {{ c.name }}</h1><p class="lead">{{ c.description }}</p><a href="/apply" class="btn btn-danger btn-lg">Apply for {{ c.name }}</a></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-md-3"><div class="stat"><b>Cost of Living</b><p>{{ c.cost_living }}</p></div></div><div class="col-md-3"><div class="stat"><b>Tuition Fees</b><p>{{ c.tuition_fees }}</p></div></div><div class="col-md-3"><div class="stat"><b>Visa Requirements</b><p>{{ c.visa_requirements }}</p></div></div><div class="col-md-3"><div class="stat"><b>Scholarships</b><p>{{ c.scholarships }}</p></div></div></div><h2 class="mt-5">Universities in {{ c.name }}</h2><div class="row g-4">{% for u in unis %}<div class="col-md-4"><div class="card p-4 h-100"><h4>{{ u.name }}</h4><p>{{ u.courses }}</p><a href="/universities/{{ u.slug }}" class="btn btn-outline-primary">View University</a></div></div>{% endfor %}</div></div></section>''',c=c,unis=unis)
    return page(body,f'Study in {c["name"]}')

@app.route('/universities')
def universities():
    country=request.args.get('country',''); course=request.args.get('course',''); scholarship=request.args.get('scholarship','')
    sql='SELECT u.*,c.name country FROM universities u LEFT JOIN countries c ON c.id=u.country_id WHERE 1=1'; args=[]
    if country: sql+=' AND c.name=?'; args.append(country)
    if course: sql+=' AND u.courses LIKE ?'; args.append('%'+course+'%')
    if scholarship: sql+=' AND u.scholarships_available LIKE ?'; args.append('%'+scholarship+'%')
    rows=q(sql,args); countries=q('SELECT name FROM countries ORDER BY name')
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Universities</h1><p class="lead">Search by country, course and scholarship availability.</p></div></section><section class="section"><div class="container"><form class="card p-3 mb-4"><div class="row g-2"><div class="col-md"><select name="country" class="form-select"><option value="">All Countries</option>{% for c in countries %}<option {{ 'selected' if request.args.get('country')==c.name }}>{{ c.name }}</option>{% endfor %}</select></div><div class="col-md"><input class="form-control" name="course" value="{{ request.args.get('course','') }}" placeholder="Course e.g. Business"></div><div class="col-md"><input class="form-control" name="scholarship" value="{{ request.args.get('scholarship','') }}" placeholder="Scholarship"></div><div class="col-md-auto"><button class="btn btn-primary">Filter</button></div></div></form><div class="row g-4">{% for u in rows %}<div class="col-md-6 col-lg-4"><div class="card p-4 h-100"><h3>{{ u.name }}</h3><span class="badge badge-blue mb-2">{{ u.country }}</span><p><b>Ranking:</b> {{ u.ranking }}</p><p><b>Courses:</b> {{ u.courses }}</p><p><b>Fees:</b> {{ u.tuition_fees }}</p><a class="btn btn-primary" href="/universities/{{ u.slug }}">Profile</a></div></div>{% endfor %}</div></div></section>''',rows=rows,countries=countries)
    return page(body,'Universities')

@app.route('/universities/<slug>')
def university_detail(slug):
    u=q('SELECT u.*,c.name country FROM universities u LEFT JOIN countries c ON c.id=u.country_id WHERE u.slug=?',(slug,),True)
    if not u: return page('<section class="section"><div class="container"><h1>University not found</h1></div></section>'),404
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">{{ u.name }}</h1><p class="lead">{{ u.country }} • {{ u.ranking }}</p><a class="btn btn-danger btn-lg" href="/apply?university={{ u.id }}">Apply Button</a> <a class="btn btn-light btn-lg" href="{{ u.website }}">Website Link</a></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-lg-8"><h2>University Information</h2><p>{{ u.description }}</p><ul class="list-group"><li class="list-group-item"><b>Courses Offered:</b> {{ u.courses }}</li><li class="list-group-item"><b>Tuition Fees:</b> {{ u.tuition_fees }}</li><li class="list-group-item"><b>Entry Requirements:</b> {{ u.entry_requirements }}</li><li class="list-group-item"><b>Scholarships Available:</b> {{ u.scholarships_available }}</li></ul></div><div class="col-lg-4"><div class="card p-4"><h4>Need help applying?</h4><p>Joy Winners can review your documents and submit a strong application.</p><a href="/consultation" class="btn btn-primary">Book Consultation</a></div></div></div></div></section>''',u=u)
    return page(body,u['name'])

@app.route('/services')
def services():
    items=['Course Selection Guidance','Career Counseling','University Applications','Scholarship Assistance','Student Visa Processing','English Language Test Booking: IELTS, PTE, TOEFL, Duolingo','Accommodation Assistance','Airport Pickup Services','Pre-Departure Briefing','Post-Arrival Support']
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Our Services</h1><p class="lead">Complete educational services from planning to arrival.</p></div></section><section class="section"><div class="container"><div class="row g-4">{% for i in items %}<div class="col-md-6 col-lg-4"><div class="card p-4 h-100"><h4>{{ i }}</h4><p>Professional, personalized guidance delivered by the Joy Winners team.</p><a href="/consultation" class="text-danger fw-bold">Request Service →</a></div></div>{% endfor %}</div></div></section>''',items=items)
    return page(body,'Services')

@app.route('/scholarships')
def scholarships():
    rows=q('SELECT s.*,c.name country,u.name university FROM scholarships s LEFT JOIN countries c ON c.id=s.country_id LEFT JOIN universities u ON u.id=s.university_id ORDER BY deadline')
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Scholarships Portal</h1><p class="lead">Find fully funded, partial, government and university scholarships.</p></div></section><section class="section"><div class="container"><div class="mb-4">{% for cat in ['Fully Funded','Partial Scholarships','Government Scholarships','University Scholarships'] %}<span class="pill me-2 mb-2">{{ cat }}</span>{% endfor %}</div><div class="row g-4">{% for s in rows %}<div class="col-md-6"><div class="card p-4 h-100"><h3>{{ s.title }}</h3><span class="badge bg-danger">{{ s.category }}</span><p class="mt-2">{{ s.description }}</p><p><b>Eligibility:</b> {{ s.eligibility }}<br><b>Deadline:</b> {{ s.deadline }}<br><b>Country:</b> {{ s.country }}<br><b>University:</b> {{ s.university }}<br><b>Amount:</b> {{ s.amount }}</p><a class="btn btn-primary" href="{{ s.application_link or '/apply' }}">Application Link</a></div></div>{% endfor %}</div></div></section>''',rows=rows)
    return page(body,'Scholarships')

@app.route('/events')
def events():
    rows=q('SELECT * FROM events ORDER BY event_date')
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Events</h1><p class="lead">Education fairs, university visits, visa seminars, scholarship webinars and career guidance sessions.</p></div></section><section class="section"><div class="container"><div class="row g-4">{% for e in rows %}<div class="col-md-6 col-lg-4"><div class="card p-4 h-100"><h3>{{ e.title }}</h3><p>{{ e.description }}</p><p><b>{{ e.event_date }}</b> • {{ e.event_time }}<br>{{ e.venue }}</p><span class="badge badge-blue">{{ e.status }}</span><a class="btn btn-primary mt-3" href="/events/{{ e.id }}">Register</a></div></div>{% endfor %}</div></div></section>''',rows=rows)
    return page(body,'Events')

@app.route('/events/<int:id>', methods=['GET','POST'])
def event_detail(id):
    e=q('SELECT * FROM events WHERE id=?',(id,),True)
    if not e: return page('<h1>Event not found</h1>'),404
    if request.method=='POST':
        execute('INSERT INTO event_registrations(event_id,name,email,phone,message,created_at) VALUES(?,?,?,?,?,?)',(id,request.form['name'],request.form['email'],request.form.get('phone',''),request.form.get('message',''),datetime.utcnow().isoformat()))
        flash('Registration received. We will contact you soon.','success'); return redirect(url_for('event_detail',id=id))
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">{{ e.title }}</h1><p class="lead">{{ e.event_date }} • {{ e.event_time }} • {{ e.venue }}</p></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-lg-7"><h2>Event Description</h2><p>{{ e.description }}</p><p><b>Featured Universities:</b> {{ e.featured_universities }}</p></div><div class="col-lg-5"><div class="card p-4"><h3>Event Registration Form</h3><form method="post"><input class="form-control mb-2" name="name" placeholder="Student name" required><input class="form-control mb-2" type="email" name="email" placeholder="Email" required><input class="form-control mb-2" name="phone" placeholder="Phone"><textarea class="form-control mb-2" name="message" placeholder="Message"></textarea><button class="btn btn-danger w-100">Register Now</button></form></div></div></div></div></section>''',e=e)
    return page(body,e['title'])

@app.route('/blog')
def blog():
    rows=q('SELECT * FROM news ORDER BY created_at DESC')
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">News & Blogs</h1><p class="lead">Visa updates, study abroad news, scholarship news, immigration news and success stories.</p></div></section><section class="section"><div class="container"><div class="row g-4">{% for n in rows %}<div class="col-md-6 col-lg-4"><div class="card p-4 h-100"><span class="pill">{{ n.category }}</span><h3 class="mt-2">{{ n.title }}</h3><p>{{ n.content[:130] }}...</p><a href="/blog/{{ n.slug }}" class="btn btn-primary">Read More</a></div></div>{% endfor %}</div></div></section>''',rows=rows)
    return page(body,'News & Blogs')

@app.route('/blog/<slug>')
def blog_detail(slug):
    n=q('SELECT * FROM news WHERE slug=?',(slug,),True)
    if not n: return page('<h1>Article not found</h1>'),404
    body=render_template_string('<section class="hero"><div class="container"><span class="pill bg-white">{{ n.category }}</span><h1 class="display-5 fw-bold mt-2">{{ n.title }}</h1></div></section><section class="section"><div class="container"><div class="card p-4"><p class="fs-5">{{ n.content }}</p></div></div></section>',n=n)
    return page(body,n['title'])

@app.route('/success-stories')
def success_stories():
    body='''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Success Stories</h1><p class="lead">Real student journeys supported by Joy Winners.</p></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-md-4"><div class="card testimonial p-4"><h4>Akosua Mensah</h4><p><b>Canada</b> • University of Toronto</p><p>Joy Winners helped me move from confusion to admission success.</p></div></div><div class="col-md-4"><div class="card testimonial p-4"><h4>Daniel Osei</h4><p><b>United Kingdom</b> • University of Manchester</p><p>The team guided my application and scholarship documents perfectly.</p></div></div><div class="col-md-4"><div class="card testimonial p-4"><h4>Linda Boateng</h4><p><b>Australia</b> • University of Melbourne</p><p>I received step-by-step support until arrival.</p></div></div></div></div></section>'''
    return page(body,'Success Stories')

@app.route('/faqs')
def faqs():
    groups={'Applications':['When should I apply? Start 6–12 months before intake.','Can Joy Winners apply for me? Yes, after counselling and document review.'],'Scholarships':['Are scholarships guaranteed? No, but we help you submit strong applications.'],'Visas':['Do you process visas? We guide documentation and preparation.'],'Accommodation':['Can you help with housing? Yes, we assist with accommodation options.'],'Travel':['Do you provide pre-departure briefing? Yes, including packing, arrival and airport guidance.']}
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">FAQs</h1></div></section><section class="section"><div class="container">{% for g,items in groups.items() %}<h3>{{ g }}</h3><div class="accordion mb-4" id="a{{ loop.index }}">{% for item in items %}<div class="accordion-item"><h2 class="accordion-header"><button class="accordion-button collapsed" data-bs-toggle="collapse" data-bs-target="#c{{ g }}{{ loop.index }}">{{ item.split('?')[0] }}?</button></h2><div id="c{{ g }}{{ loop.index }}" class="accordion-collapse collapse"><div class="accordion-body">{{ item }}</div></div></div>{% endfor %}</div>{% endfor %}</div></section>''',groups=groups)
    return page(body,'FAQs')

@app.route('/contact', methods=['GET','POST'])
def contact():
    if request.method=='POST':
        execute('INSERT INTO contacts(name,email,phone,message,created_at) VALUES(?,?,?,?,?)',(request.form['name'],request.form['email'],request.form.get('phone',''),request.form.get('message',''),datetime.utcnow().isoformat()))
        flash('Thank you. Joy Winners will contact you shortly.','success'); return redirect('/contact')
    body='''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Contact Us</h1><p class="lead">Talk to our consultants today.</p></div></section><section class="section"><div class="container"><div class="row g-4"><div class="col-lg-5"><div class="card p-4"><h3>Branch Information</h3><p><b>Address:</b> {{ setting('address') }}<br><b>Phone:</b> {{ setting('phone') }}<br><b>Email:</b> {{ setting('email') }}</p><a class="btn btn-danger" href="https://wa.me/{{ setting('whatsapp') }}">WhatsApp Integration</a><div class="mt-3"><a href="{{ setting('facebook') }}">Facebook</a> • <a href="{{ setting('instagram') }}">Instagram</a> • <a href="{{ setting('linkedin') }}">LinkedIn</a></div><div class="mt-4 ratio ratio-16x9 bg-light rounded d-flex align-items-center justify-content-center"><b>Google Maps Embed Area</b></div></div></div><div class="col-lg-7"><div class="card p-4"><h3>Contact Form</h3><form method="post"><input class="form-control mb-2" name="name" placeholder="Full name" required><input class="form-control mb-2" type="email" name="email" placeholder="Email" required><input class="form-control mb-2" name="phone" placeholder="Phone"><textarea class="form-control mb-2" name="message" rows="5" placeholder="How can we help?" required></textarea><button class="btn btn-primary">Send Message</button></form></div></div></div></div></section>'''
    return page(render_template_string(body),'Contact')

@app.route('/consultation')
def consultation(): return redirect('/contact')

@app.route('/student/register', methods=['GET','POST'])
def student_register():
    if request.method=='POST':
        try:
            sid=execute('INSERT INTO students(full_name,email,phone,country,password_hash,created_at) VALUES(?,?,?,?,?,?)',(request.form['full_name'],request.form['email'],request.form.get('phone',''),request.form.get('country',''),generate_password_hash(request.form['password']),datetime.utcnow().isoformat()))
            session['student_id']=sid; flash('Account created. You can now submit your application.','success'); return redirect('/apply')
        except sqlite3.IntegrityError: flash('Email already registered. Please log in.','error')
    body='''<section class="section"><div class="container"><div class="card p-4 mx-auto" style="max-width:520px"><h2>Create Student Account</h2><form method="post"><input class="form-control mb-2" name="full_name" placeholder="Full name" required><input class="form-control mb-2" type="email" name="email" placeholder="Email" required><input class="form-control mb-2" name="phone" placeholder="Phone"><input class="form-control mb-2" name="country" placeholder="Preferred country"><input class="form-control mb-2" type="password" name="password" placeholder="Password" required><button class="btn btn-primary w-100">Create Account</button></form><p class="mt-3">Already registered? <a href="/student/login">Login</a></p></div></div></section>'''
    return page(body,'Student Register')

@app.route('/student/login', methods=['GET','POST'])
def student_login():
    if request.method=='POST':
        s=q('SELECT * FROM students WHERE email=?',(request.form['email'],),True)
        if s and check_password_hash(s['password_hash'], request.form['password']): session['student_id']=s['id']; return redirect('/portal')
        flash('Invalid login details','error')
    return page('''<section class="section"><div class="container"><div class="card p-4 mx-auto" style="max-width:480px"><h2>Student Portal Login</h2><form method="post"><input class="form-control mb-2" type="email" name="email" placeholder="Email" required><input class="form-control mb-2" type="password" name="password" placeholder="Password" required><button class="btn btn-primary w-100">Login</button></form><p class="mt-3"><a href="/student/register">Create account</a></p></div></div></section>''','Student Login')

@app.route('/student/logout')
def student_logout(): session.pop('student_id',None); return redirect('/')

@app.route('/apply', methods=['GET','POST'])
def apply():
    if not session.get('student_id'): return redirect('/student/register')
    countries=q('SELECT * FROM countries ORDER BY name'); universities=q('SELECT * FROM universities ORDER BY name')
    if request.method=='POST':
        files={k:save_file(k) for k in ['passport','certificates','cv','english_test']}
        execute('INSERT INTO applications(student_id,country_id,university_id,course,status,remarks,passport,certificates,cv,english_test,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(session['student_id'],request.form.get('country_id'),request.form.get('university_id'),request.form.get('course',''),'Submitted','Application received',files['passport'],files['certificates'],files['cv'],files['english_test'],datetime.utcnow().isoformat()))
        flash('Application submitted successfully. Track progress in your portal.','success'); return redirect('/portal')
    body=render_template_string('''<section class="hero"><div class="container"><h1 class="display-5 fw-bold">Student Application Portal</h1><p class="lead">Submit your application and upload required documents.</p></div></section><section class="section"><div class="container"><div class="card p-4"><form method="post" enctype="multipart/form-data"><div class="row g-3"><div class="col-md-4"><label>Country</label><select name="country_id" class="form-select">{% for c in countries %}<option value="{{ c.id }}">{{ c.name }}</option>{% endfor %}</select></div><div class="col-md-4"><label>University</label><select name="university_id" class="form-select">{% for u in universities %}<option value="{{ u.id }}" {{ 'selected' if request.args.get('university')==u.id|string }}>{{ u.name }}</option>{% endfor %}</select></div><div class="col-md-4"><label>Preferred Course</label><input class="form-control" name="course" required></div><div class="col-md-3"><label>Passport</label><input class="form-control" type="file" name="passport"></div><div class="col-md-3"><label>Academic Certificates</label><input class="form-control" type="file" name="certificates"></div><div class="col-md-3"><label>CV</label><input class="form-control" type="file" name="cv"></div><div class="col-md-3"><label>English Test Results</label><input class="form-control" type="file" name="english_test"></div></div><button class="btn btn-danger mt-4">Submit Application</button></form></div></div></section>''',countries=countries,universities=universities)
    return page(body,'Apply Now')

@app.route('/portal')
@student_required
def portal():
    apps=q('SELECT a.*,c.name country,u.name university FROM applications a LEFT JOIN countries c ON c.id=a.country_id LEFT JOIN universities u ON u.id=a.university_id WHERE student_id=? ORDER BY a.created_at DESC',(session['student_id'],))
    body=render_template_string('''<section class="section"><div class="container"><div class="d-flex justify-content-between"><h1>Student Portal</h1><a href="/student/logout">Logout</a></div><a class="btn btn-danger mb-3" href="/apply">New Application</a><div class="card p-4 table-wrap"><table class="table"><thead><tr><th>Country</th><th>University</th><th>Course</th><th>Status</th><th>Remarks</th><th>Date</th></tr></thead><tbody>{% for a in apps %}<tr><td>{{ a.country }}</td><td>{{ a.university }}</td><td>{{ a.course }}</td><td><span class="badge bg-primary">{{ a.status }}</span></td><td>{{ a.remarks }}</td><td>{{ a.created_at[:10] }}</td></tr>{% endfor %}</tbody></table></div></div></section>''',apps=apps)
    return page(body,'Student Portal')

# Admin
ADMIN_BASE='''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin - Joy Winners</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet"><style>:root{--blue:#0b4ea2;--red:#e21d2f}body{background:#f5f8ff}.card{border:0;border-radius:16px;box-shadow:0 10px 30px #001a4412}.sidebar{background:#fff;min-height:100vh}.sidebar a{display:block;color:#17325f;padding:10px 14px;text-decoration:none;border-radius:10px}.sidebar a:hover{background:#eaf3ff}.btn-primary{background:var(--blue);border-color:var(--blue)}.btn-danger{background:var(--red);border-color:var(--red)}</style></head><body><div class="container-fluid"><div class="row"><aside class="col-md-2 sidebar p-3"><h5>Joy Winners Admin</h5><a href="/admin">Dashboard</a><a href="/admin/countries">Countries</a><a href="/admin/universities">Universities</a><a href="/admin/events">Events</a><a href="/admin/scholarships">Scholarships</a><a href="/admin/news">News</a><a href="/admin/applications">Applications</a><a href="/admin/contacts">Contacts</a><a href="/admin/settings">Settings</a><a href="/admin/logout">Logout</a><a href="/">View Website</a></aside><main class="col-md-10 p-4">{% with messages=get_flashed_messages(with_categories=true) %}{% for cat,msg in messages %}<div class="alert alert-{{ 'danger' if cat=='error' else cat }}">{{ msg }}</div>{% endfor %}{% endwith %}{{ body|safe }}</main></div></div></body></html>'''
def admin_page(body): return render_template_string(ADMIN_BASE, body=body)

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        a=q('SELECT * FROM admins WHERE email=?',(request.form['email'],),True)
        if a and check_password_hash(a['password_hash'], request.form['password']):
            session['admin_id']=a['id']; execute('UPDATE admins SET last_login=? WHERE id=?',(datetime.utcnow().isoformat(),a['id'])); return redirect('/admin')
        flash('Invalid admin credentials','error')
    return render_template_string('''<!doctype html><html><head><title>Admin Login</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet"></head><body class="bg-light"><div class="container"><div class="card p-4 mx-auto mt-5" style="max-width:420px"><h3>Joy Winners Admin Login</h3><p>Default: admin@joywinners.com / ChangeMe123!</p><form method="post"><input class="form-control mb-2" type="email" name="email" placeholder="Email"><input class="form-control mb-2" type="password" name="password" placeholder="Password"><button class="btn btn-primary w-100">Login</button></form></div></div></body></html>''')

@app.route('/admin/logout')
def admin_logout(): session.pop('admin_id',None); return redirect('/admin/login')

@app.route('/admin')
@admin_required
def admin_dashboard():
    stats=[('Total Students','students'),('Total Applications','applications'),('Total Countries','countries'),('Total Universities','universities'),('Total Scholarships','scholarships'),('Total Events','events'),('Total News Articles','news')]
    vals=[(name,q(f'SELECT COUNT(*) n FROM {table}',one=True)['n']) for name,table in stats]
    body=render_template_string('''<h1>Dashboard Overview</h1><div class="row g-3">{% for name,val in vals %}<div class="col-md-3"><div class="card p-4"><h6>{{ name }}</h6><h2>{{ val }}</h2></div></div>{% endfor %}</div><div class="card p-4 mt-4"><h4>Welcome Super Admin</h4><p>Manage countries, universities, scholarships, events, news, applications and website content from this dashboard.</p></div>''',vals=vals)
    return admin_page(body)

def admin_list(table, title, cols, form_fields, joins=''):
    rows=q(f'SELECT * FROM {table} ORDER BY id DESC')
    body=render_template_string('''<div class="d-flex justify-content-between"><h1>{{ title }}</h1><a class="btn btn-primary" href="{{ request.path }}/new">Add {{ title[:-1] }}</a></div><div class="card p-3 table-responsive"><table class="table"><thead><tr>{% for c in cols %}<th>{{ c }}</th>{% endfor %}<th>Actions</th></tr></thead><tbody>{% for r in rows %}<tr>{% for c in cols %}<td>{{ r[c] }}</td>{% endfor %}<td><a class="btn btn-sm btn-outline-primary" href="{{ request.path }}/{{ r.id }}/edit">Edit</a> <a class="btn btn-sm btn-outline-danger" href="{{ request.path }}/{{ r.id }}/delete" onclick="return confirm('Delete?')">Delete</a></td></tr>{% endfor %}</tbody></table></div>''',title=title,cols=cols,rows=rows)
    return admin_page(body)

def simple_crud(table, path, title, fields, list_cols):
    @app.route(f'/admin/{path}', endpoint=f'list_{path}')
    @admin_required
    def list_view(table=table,title=title,fields=fields,list_cols=list_cols): return admin_list(table,title,list_cols,fields)
    @app.route(f'/admin/{path}/new', methods=['GET','POST'], endpoint=f'new_{path}')
    @admin_required
    def new_view(table=table,title=title,fields=fields,path=path):
        if request.method=='POST':
            data=[]; cols=[]
            for f in fields:
                cols.append(f); data.append(slugify(request.form[f]) if f=='slug' and request.form.get(f) else request.form.get(f,''))
            if 'created_at' not in cols: cols.append('created_at'); data.append(datetime.utcnow().isoformat())
            execute(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join(['?']*len(cols))})",data); flash('Created successfully','success'); return redirect(f'/admin/{path}')
        return admin_page(render_template_string(FORM_TMPL,title='Add '+title[:-1],fields=fields,row={}))
    @app.route(f'/admin/{path}/<int:id>/edit', methods=['GET','POST'], endpoint=f'edit_{path}')
    @admin_required
    def edit_view(id,table=table,title=title,fields=fields,path=path):
        row=q(f'SELECT * FROM {table} WHERE id=?',(id,),True)
        if request.method=='POST':
            data=[request.form.get(f,'') for f in fields]+[id]
            execute(f"UPDATE {table} SET {','.join([f+'=?' for f in fields])} WHERE id=?",data); flash('Updated successfully','success'); return redirect(f'/admin/{path}')
        return admin_page(render_template_string(FORM_TMPL,title='Edit '+title[:-1],fields=fields,row=row))
    @app.route(f'/admin/{path}/<int:id>/delete', endpoint=f'delete_{path}')
    @admin_required
    def delete_view(id,table=table,path=path): execute(f'DELETE FROM {table} WHERE id=?',(id,)); flash('Deleted','success'); return redirect(f'/admin/{path}')

FORM_TMPL='''<h1>{{ title }}</h1><div class="card p-4"><form method="post">{% for f in fields %}<label class="form-label text-capitalize">{{ f.replace('_',' ') }}</label>{% if f in ['description','content','visa_requirements','entry_requirements','eligibility','remarks'] %}<textarea class="form-control mb-3" name="{{ f }}" rows="4">{{ row[f] if row else '' }}</textarea>{% else %}<input class="form-control mb-3" name="{{ f }}" value="{{ row[f] if row else '' }}">{% endif %}{% endfor %}<button class="btn btn-primary">Save</button></form></div>'''

simple_crud('countries','countries','Countries',['name','slug','flag_image','banner_image','description','cost_living','tuition_fees','visa_requirements','scholarships'],['id','name','slug'])
simple_crud('universities','universities','Universities',['country_id','name','slug','ranking','website','logo','brochure','description','courses','tuition_fees','entry_requirements','scholarships_available'],['id','name','country_id','ranking'])
simple_crud('events','events','Events',['title','description','event_date','event_time','venue','banner','registration_link','status','featured_universities'],['id','title','event_date','venue','status'])
simple_crud('scholarships','scholarships','Scholarships',['country_id','university_id','title','category','description','eligibility','deadline','amount','application_link'],['id','title','category','deadline'])
simple_crud('news','news','News',['title','slug','category','content','image'],['id','title','category','created_at'])

@app.route('/admin/applications')
@admin_required
def admin_applications():
    rows=q('SELECT a.*,s.full_name student,c.name country,u.name university FROM applications a LEFT JOIN students s ON s.id=a.student_id LEFT JOIN countries c ON c.id=a.country_id LEFT JOIN universities u ON u.id=a.university_id ORDER BY a.created_at DESC')
    body=render_template_string('''<h1>Student Applications</h1><div class="card p-3 table-responsive"><table class="table"><tr><th>Student</th><th>Country</th><th>University</th><th>Course</th><th>Status</th><th>Actions</th></tr>{% for a in rows %}<tr><td>{{ a.student }}</td><td>{{ a.country }}</td><td>{{ a.university }}</td><td>{{ a.course }}</td><td>{{ a.status }}</td><td><form method="post" action="/admin/applications/{{ a.id }}" class="d-flex gap-1"><select name="status" class="form-select form-select-sm"><option>Submitted</option><option>Approved</option><option>Rejected</option><option>Request Documents</option><option>In Progress</option></select><input name="remarks" class="form-control form-control-sm" placeholder="Remarks"><button class="btn btn-sm btn-primary">Update</button></form></td></tr>{% endfor %}</table></div>''',rows=rows)
    return admin_page(body)

@app.route('/admin/applications/<int:id>', methods=['POST'])
@admin_required
def update_application(id):
    execute('UPDATE applications SET status=?, remarks=? WHERE id=?',(request.form['status'],request.form.get('remarks',''),id)); flash('Application updated','success'); return redirect('/admin/applications')

@app.route('/admin/contacts')
@admin_required
def admin_contacts():
    rows=q('SELECT * FROM contacts ORDER BY created_at DESC')
    return admin_page(render_template_string('<h1>Contacts</h1><div class="card p-3 table-responsive"><table class="table"><tr><th>Name</th><th>Email</th><th>Phone</th><th>Message</th><th>Date</th></tr>{% for r in rows %}<tr><td>{{ r.name }}</td><td>{{ r.email }}</td><td>{{ r.phone }}</td><td>{{ r.message }}</td><td>{{ r.created_at[:10] }}</td></tr>{% endfor %}</table></div>',rows=rows))

@app.route('/admin/settings', methods=['GET','POST'])
@admin_required
def admin_settings():
    keys=['phone','email','whatsapp','address','facebook','instagram','linkedin']
    if request.method=='POST':
        for k in keys: execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)',(k,request.form.get(k,'')))
        flash('Settings updated','success'); return redirect('/admin/settings')
    vals={k:setting(k) for k in keys}
    return admin_page(render_template_string('''<h1>Website Content Management</h1><div class="card p-4"><form method="post">{% for k,v in vals.items() %}<label class="form-label text-capitalize">{{ k }}</label><input class="form-control mb-3" name="{{ k }}" value="{{ v }}">{% endfor %}<button class="btn btn-primary">Save Settings</button></form></div>''',vals=vals))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=os.environ.get('FLASK_DEBUG')=='1')
