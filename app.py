from flask import Flask, render_template, request, jsonify
import boto3, os, mysql.connector, uuid
from datetime import datetime
from urllib.parse import urljoin
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
S3_BUCKET = os.environ.get("S3_BUCKET")
REGION = os.environ.get("AWS_REGION","us-east-1")
CLOUDFRONT_DOMAIN = os.environ.get("CLOUDFRONT_DOMAIN", "")
s3 = boto3.client("s3", region_name=REGION)

def get_db_conn():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST"),
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASS"),
        database=os.environ.get("DB_NAME"),
        port=int(os.environ.get("DB_PORT", "3306"))
    )

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    name = request.form.get("name","")
    caption = request.form.get("caption","")
    file = request.files.get("image")
    if not file or file.filename == "":
        return jsonify({"ok":False, "error":"No file provided"}), 400
    ext = file.filename.rsplit(".",1)[-1].lower() if "." in file.filename else "jpg"
    key = f"uploads/{datetime.utcnow().strftime('%Y%m%d')}/{uuid.uuid4().hex}.{ext}"
    file.seek(0)
    s3.put_object(Bucket=S3_BUCKET, Key=key, Body=file, ContentType=file.content_type, ACL="public-read")
    if CLOUDFRONT_DOMAIN:
        public_url = urljoin(f"https://{CLOUDFRONT_DOMAIN}/", key)
    else:
        public_url = f"https://{S3_BUCKET}.s3.{REGION}.amazonaws.com/{key}"
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO images (uploader_name, caption, s3_key, public_url) VALUES (%s,%s,%s,%s)",
                (name, caption, key, public_url))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"ok":True, "message":"Successfully uploaded!","url":public_url})
