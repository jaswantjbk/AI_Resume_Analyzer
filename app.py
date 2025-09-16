# app.py

from flask import Flask, request
import os
from werkzeug.utils import secure_filename
import mysql.connector
from config import DB_CONFIG
import PyPDF2
import docx

# -----------------------------
# Predefined Skills Database
# -----------------------------
SKILLS_DB = [
    'Python', 'Java', 'C++', 'SQL', 'MySQL', 'Flask', 'Django',
    'React', 'Machine Learning', 'Data Analysis', 'NLP',
    'TensorFlow', 'PyTorch', 'Power BI', 'AWS', 'Azure'
]

# Example Job Description Skills
JOB_DESC_SKILLS = [
    'Python', 'SQL', 'Machine Learning', 'Flask', 'React'
]

# -----------------------------
# Flask App Setup
# -----------------------------
app = Flask(__name__)

# Upload folder and allowed file types
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'docx'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create upload folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# -----------------------------
# Helper Functions
# -----------------------------
def allowed_file(filename):
    """Check if uploaded file is PDF or DOCX"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(file_path):
    """Extract text from PDF or DOCX"""
    text = ''
    if file_path.endswith('.pdf'):
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + ' '
    elif file_path.endswith('.docx'):
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + ' '
    return text

def extract_skills(text):
    """Extract skills from resume text"""
    skills_found = []
    for skill in SKILLS_DB:
        if skill.lower() in text.lower():
            skills_found.append(skill)
    return skills_found

def calculate_match_score(candidate_skills, job_skills):
    """Compare candidate skills with job description skills and return match %"""
    if not candidate_skills:
        return 0
    candidate_set = set([skill.strip().lower() for skill in candidate_skills.split(',')])
    job_set = set([skill.lower() for skill in job_skills])
    matched_skills = candidate_set & job_set
    score = (len(matched_skills) / len(job_set)) * 100
    return round(score, 2)

def test_db():
    """Test MySQL Connection"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            print("Connected to MySQL database!")
            conn.close()
    except Exception as e:
        print(f"Error: {e}")

# -----------------------------
# Routes
# -----------------------------
@app.route('/')
def home():
    test_db()
    return "AI Resume Analyzer is Running and DB connection tested!"

@app.route('/upload', methods=['GET', 'POST'])
def upload_resume():
    if request.method == 'POST':
        file = request.files.get('resume')
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            # Extract text from resume
            text = extract_text(file_path)

            # Extract skills
            skills = ', '.join(extract_skills(text))

            # Save data to MySQL
            conn = mysql.connector.connect(**DB_CONFIG)
            cursor = conn.cursor()
            query = "INSERT INTO resumes (name, email, phone, skills, resume_path) VALUES (%s, %s, %s, %s, %s)"
            cursor.execute(query, (name, email, phone, skills, file_path))
            conn.commit()
            cursor.close()
            conn.close()

            return "Resume uploaded successfully!"
        else:
            return "Invalid file type. Only PDF and DOCX allowed."

    return '''
    <h2>Upload Resume</h2>
    <form method="post" enctype="multipart/form-data">
      Name: <input type="text" name="name" required><br><br>
      Email: <input type="email" name="email" required><br><br>
      Phone: <input type="text" name="phone" required><br><br>
      Resume: <input type="file" name="resume" required><br><br>
      <input type="submit" value="Upload">
    </form>
    '''

@app.route('/rank', methods=['GET'])
def rank_candidates():
    """Rank all candidates based on job description and optional search query"""
    search_query = request.args.get('search', '').strip().lower()

    # Fetch data from MySQL
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM resumes")
    candidates = cursor.fetchall()
    cursor.close()
    conn.close()

    # Filter candidates if search query is provided
    if search_query:
        candidates = [
            c for c in candidates
            if search_query in c['name'].lower() or
               search_query in c['email'].lower() or
               search_query in c['skills'].lower()
        ]

    # Rank candidates by match score
    ranked_candidates = []
    for c in candidates:
        score = calculate_match_score(c['skills'], JOB_DESC_SKILLS)
        ranked_candidates.append({
            'name': c['name'],
            'email': c['email'],
            'phone': c['phone'],
            'skills': c['skills'],
            'score': score
        })

    ranked_candidates = sorted(ranked_candidates, key=lambda x: x['score'], reverse=True)

    # Build Bootstrap HTML
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Candidate Ranking</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body class="bg-light">
        <div class="container mt-5">
            <h2 class="text-center mb-4">Candidate Ranking</h2>

            <!-- Search Bar -->
            <form method="get" class="mb-3">
                <div class="input-group">
                    <input type="text" name="search" class="form-control" placeholder="Search by name, email, or skill..." value="{search_query}">
                    <button class="btn btn-primary" type="submit">Search</button>
                    <a href="/rank" class="btn btn-secondary">Reset</a>
                </div>
            </form>

            <table class="table table-striped table-bordered table-hover">
                <thead class="table-dark">
                    <tr>
                        <th>Rank</th>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Phone</th>
                        <th>Skills</th>
                        <th>Match Score (%)</th>
                    </tr>
                </thead>
                <tbody>
    """.format(search_query=search_query)

    # Display ranked candidates
    if ranked_candidates:
        for idx, c in enumerate(ranked_candidates, start=1):
            html += f"""
            <tr>
                <td>{idx}</td>
                <td>{c['name']}</td>
                <td>{c['email']}</td>
                <td>{c['phone']}</td>
                <td>{c['skills']}</td>
                <td><strong>{c['score']}</strong></td>
            </tr>
            """
    else:
        html += """
        <tr>
            <td colspan="6" class="text-center">No candidates found</td>
        </tr>
        """

    html += """
                </tbody>
            </table>

            <div class="text-center mt-4">
                <a href="/upload" class="btn btn-primary">Upload More Resumes</a>
            </div>
        </div>
    </body>
    </html>
    """
    return html


# -----------------------------
# Run Flask App
# -----------------------------
if __name__ == '__main__':
    app.run(debug=True)

