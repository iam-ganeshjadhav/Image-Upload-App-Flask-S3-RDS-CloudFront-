# 📸 Image Upload Web App (EC2 + S3 + RDS + CloudFront + IAM)

A complete AWS-based project where users can upload an image along with **name** and **caption** through a beautiful HTML UI.

The application uses the following AWS services:

- **EC2** → Runs the Flask backend  
- **S3** → Stores uploaded images  
- **RDS (MySQL)** → Stores image metadata (name, caption, file path)  
- **CloudFront** → Delivers images with low latency  
- **IAM** → Provides secure access to AWS services

This project demonstrates full-stack cloud deployment with a clean UI and smooth image upload workflow.


## 🚀 Project Architecture
```bash
User → HTML Form → EC2 Flask App → Uploads to S3 → Saves Data into RDS → Served via CloudFront
```

![a](IMG/1.png)


## 🛠️ AWS Services Used

| Service          | Purpose                                                |
|------------------|--------------------------------------------------------|
| **EC2**          | Hosts the Flask backend + Nginx                        |
| **S3**           | Stores uploaded images                                 |
| **RDS (MySQL)**  | Saves image metadata (name, caption, URL, timestamp)  |
| **IAM Role**     | Allows EC2 to securely access S3                       |
| **CloudFront**   | Speeds up global image delivery                        |
| **Security Groups** | Allow SSH, HTTP, and EC2 → RDS communication       |

## 📚 What You Will Learn

✔ Hosting a full web application on **EC2**  
✔ Connecting EC2 with **S3** using IAM roles  
✔ Creating and connecting to an **RDS MySQL** database  
✔ Uploading files from **Flask** to **S3**  
✔ Storing image metadata inside **RDS**  
✔ Building a glamorous **HTML upload page**  
✔ Displaying success animation + sparkles after upload  
✔ Running the production app using **Nginx + Gunicorn**  
✔ Configuring **CloudFront** for fast global image delivery  

## 🌟 Project Features

- Upload image with **Name**, **Caption**, and **File**
- Beautiful UI with **thumbnail preview**
- Success message with **sparkles animation**
- Images automatically stored in **Amazon S3**
- Image URLs saved in **RDS (MySQL)** database
- Images delivered publicly through **CloudFront**
- Backend developed using **Flask**

## 📂 Project File Structure
```bash
/opt/image_upload/
│── app.py
│── requirements.txt
│── .env
│── templates/
│     └── index.html
└── systemd + nginx configs
```

## 📝 Step-by-Step Project Instructions

### 1️⃣ Create S3 Bucket

1. Open **AWS S3** from the AWS Console  
2. Click **Create bucket**  
3. Enter a bucket name (example: `ganesh-image-upload-bucket`)  
4. Keep **Block Public Access = ON**  
5. Versioning (optional)  
6. Click **Create bucket**


### 2️⃣ Create IAM Policy for S3 Access

Create a custom policy allowing EC2 to Put/Get/Delete objects.

Example policy:
```bash
{
  "Version":"2012-10-17",
  "Statement":[
    {
      "Effect":"Allow",
      "Action":["s3:ListBucket"],
      "Resource":["arn:aws:s3:::ganesh-image-upload-bucket"]
    },
    {
      "Effect":"Allow",
      "Action":["s3:PutObject","s3:GetObject","s3:DeleteObject"],
      "Resource":["arn:aws:s3:::ganesh-image-upload-bucket/*"]
    }
  ]
}
```
### 3️⃣ Create IAM Role for EC2

- Create a new role → **EC2**
- Attach the previously created S3 access policy
- Role Name: **EC2S3ImageUploadRole**

---

### 4️⃣ Create RDS MySQL Database

- Go to **RDS → Create database**
- Engine: **MySQL**
- Instance class: **db.t3.micro**
- DB Name: **image_app**
- Username: **appuser**
- Note the **RDS endpoint** (used later in the `.env` file)

### 🗄️ Create Table
```bash 
CREATE DATABASE image_app;
USE image_app;

CREATE TABLE images (
  id INT AUTO_INCREMENT PRIMARY KEY,
  uploader_name VARCHAR(255),
  caption VARCHAR(1024),
  s3_key VARCHAR(1024),
  public_url VARCHAR(2048),
  uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```
### 5️⃣ Launch EC2 Instance

- **OS:** Amazon Linux 2023  
- Attach IAM Role → **EC2S3ImageUploadRole**

**Security Group Rules:**
- SSH (22) → Your IP  
- HTTP (80) → 0.0.0.0/0

**SSH into EC2:**
```bash
ssh -i key.pem ec2-user@EC2_PUBLIC_IP
```

### 6️⃣ Install Software on EC2
```bash 
sudo dnf update -y
sudo dnf install -y python3 python3-pip nginx git mysql
```

### 7️⃣ Create Project Directory
```bash 
sudo mkdir -p /opt/image_upload
sudo chown ec2-user:ec2-user /opt/image_upload
cd /opt/image_upload
```

### 8️⃣ Add Project Files
**requirements.txt**
```bash 
Flask
boto3
mysql-connector-python
gunicorn
python-dotenv
```
**app.py**
```bash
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
```

### 9️⃣ Add .env File

**Create:**
```bash 
S3_BUCKET=ganesh-image-upload-bucket
AWS_REGION=us-east-1
DB_HOST=<your RDS endpoint>
DB_PORT=3306
DB_NAME=image_app
DB_USER=appuser
DB_PASS=yourpassword
CLOUDFRONT_DOMAIN=
```
### 🔟 Install Python Dependencies
```bash
python3 -m pip install --upgrade pip
pip3 install -r requirements.txt
```

### 1️⃣1️⃣ Add HTML UI
```bash 
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Image Upload</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  body{font-family:Inter,system-ui,Arial;margin:0;background:linear-gradient(135deg,#0f172a,#00284d);color:#fff;display:flex;min-height:100vh;align-items:center;justify-content:center;padding:20px}
  .card{background:linear-gradient(180deg,rgba(255,255,255,0.04),rgba(255,255,255,0.02));padding:28px;border-radius:18px;box-shadow:0 8px 30px rgba(2,6,23,0.6);width:100%;max-width:720px}
  h1{margin:0 0 12px;font-size:22px}
  label{display:block;margin-top:12px;font-size:14px;color:#cfe8ff}
  input[type="text"], textarea{width:100%;padding:10px;border-radius:8px;border:1px solid rgba(255,255,255,0.06);background:rgba(255,255,255,0.03);color:#fff;box-sizing:border-box}
  input[type="file"]{margin-top:10px;color:#fff}
  .row{display:flex;gap:12px}
  button{margin-top:14px;padding:10px 16px;border-radius:10px;border:none;background:linear-gradient(90deg,#06b6d4,#7c3aed);color:white;font-weight:600;cursor:pointer;box-shadow:0 6px 18px rgba(79,70,229,0.2)}
  .preview{margin-top:14px;display:flex;gap:12px;align-items:center}
  .imgthumb{width:120px;height:120px;object-fit:cover;border-radius:10px;border:1px solid rgba(255,255,255,0.06)}
  .success{margin-top:12px;padding:10px;border-radius:12px;background:linear-gradient(90deg,#052c65,#08345a);display:flex;align-items:center;gap:10px;opacity:0;transform:translateY(8px);transition:all .4s}
  .success.show{opacity:1;transform:translateY(0)}
  .sparkles{position:relative;display:inline-block;padding:6px 10px;border-radius:999px;background:linear-gradient(90deg,#ffffff11,#ffffff00);box-shadow:0 4px 20px rgba(8,8,50,0.4)}
  .sparkles:after, .sparkles:before{content:"";position:absolute;border-radius:50%;width:6px;height:6px;background:linear-gradient(90deg,#fff,#ffd700);opacity:0;animation:pop 1s infinite}
  .sparkles:before{left:-6px;top:-6px;animation-delay:.1s}
  .sparkles:after{right:-6px;bottom:-6px;animation-delay:.5s}
  @keyframes pop{0%{transform:scale(.6);opacity:0}50%{transform:scale(1.1);opacity:1}100%{transform:scale(.8);opacity:0}}
  footer{margin-top:16px;font-size:12px;color:#9fbce8}
</style>
</head>
<body>
  <div class="card">
    <h1>Upload Image</h1>
    <form id="uploadForm">
      <label for="name">Name</label>
      <input id="name" name="name" type="text" placeholder="Your name" required />
      <label for="caption">Caption</label>
      <textarea id="caption" name="caption" rows="3" placeholder="Write a short caption..." ></textarea>
      <label for="image">Select Image</label>
      <input id="image" name="image" type="file" accept="image/*" required />
      <div class="preview" id="preview"></div>
      <button type="submit">Upload</button>
    </form>

    <div id="result" class="success" role="status">
      <div class="sparkles" id="spark">✨</div>
      <div id="msg">Successfully uploaded!</div>
    </div>

    <footer>Uploaded images will be stored in S3 and served by CloudFront.</footer>
  </div>

<script>
const form = document.getElementById('uploadForm');
const preview = document.getElementById('preview');
const result = document.getElementById('result');
const msg = document.getElementById('msg');

document.getElementById('image').addEventListener('change', e=>{
  preview.innerHTML = '';
  const f = e.target.files[0];
  if(!f) return;
  const img = document.createElement('img');
  img.className = 'imgthumb';
  img.src = URL.createObjectURL(f);
  preview.appendChild(img);
});

form.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const fd = new FormData(form);
  const btn = form.querySelector('button');
  btn.disabled = true;
  btn.textContent = 'Uploading...';
  try {
    const r = await fetch('/upload', {method:'POST', body:fd});
    const j = await r.json();
    if(j.ok){
      msg.textContent = 'Successfully uploaded!';
      result.classList.add('show');
      setTimeout(()=> result.classList.remove('show'), 4000);
      // open image in new tab
      window.open(j.url, '_blank');
    } else {
      msg.textContent = j.error || 'Upload failed';
      result.classList.add('show');
      setTimeout(()=> result.classList.remove('show'), 5000);
    }
  } catch(err){
    msg.textContent = 'Network or server error';
    result.classList.add('show');
    setTimeout(()=> result.classList.remove('show'), 5000);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Upload';
    form.reset();
    preview.innerHTML = '';
  }
});
</script>
</body>
</html>
```

### 1️⃣2️⃣ Create systemd Service
```bash 
sudo nano /etc/systemd/system/image_upload.service
```
**paste:**
```bash
[Unit]
Description=Gunicorn instance to serve image_upload
After=network.target

[Service]
User=ec2-user
WorkingDirectory=/opt/image_upload
EnvironmentFile=/opt/image_upload/.env
ExecStart=/usr/bin/gunicorn --workers 3 --bind 127.0.0.1:8000 app:app

[Install]
WantedBy=multi-user.target
```
**Start service:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now image_upload.service
```

### 1️⃣3️⃣ Configure Nginx Reverse Proxy
```bash 
sudo nano /etc/nginx/conf.d/image_upload.conf
```

**Add:**
```bash
server {
    listen 80;
    location / {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

**Restart:**
```
sudo nginx -t
sudo systemctl restart nginx
```
**Now visit:**
```
http://EC2_PUBLIC_IP/
```

### 1️⃣4️⃣ Create CloudFront Distribution 

- **Origin:** S3 bucket  
- Set **OAI/OAC** for secure access  
- Use the CloudFront domain in your `.env` file
```
CLOUDFRONT_DOMAIN=d12345abcd.cloudfront.net
```

### 🔎 Note About Port 5000

In this project, the Flask application is running directly on **port 5000**.  
The app is started using the built-in Flask development server, for example:
```
python3 app.py
```
**and accessed using:**
```
http://EC2_PUBLIC_IP:5000/
```

Because of this:

- **Port 5000 must be opened** in the EC2 security group  
- **Nginx + Gunicorn are not used** in this setup  
- The upload page and APIs are served **directly by Flask**  
- All requests go through **port 5000** instead of port 80  

If you switch to a production setup later, you can replace this with **Nginx (port 80) + Gunicorn (port 8000)**.  
For now, the application works completely on **port 5000**.

## 🧪 Testing

- Open browser → Go to **EC2 Public IP**
- Enter:
  - **Name**
  - **Caption**
  - **Image**
- Click **Upload**

You should see:

✔ "Successfully uploaded!"  
✔ Sparkles animation  
✔ Thumbnail preview  
✔ Image opens in a new tab  

Check **S3** and **RDS** — data should be stored successfully.


## 🖼️ Screenshots

| Step               | Image |
|--------------------|--------|
| **Upload Page**    | ![b](IMG/2.png) |
| **S3 Upload**      | <![c](IMG/3.png)|
| **RDS Table**      | <![d](IMG/4.png) |
| **CloudFront URL** | <![e](IMG/5.png) |
| **EC2 App Running**| <![f](IMG/6.png) |

## 📌 Project Status

🟢 Working Successfully


## 🏁 Conclusion

This project gives hands-on experience with building a real-world AWS full-stack cloud application using **EC2, S3, RDS, IAM, and CloudFront**.  
It covers both frontend and backend, teaches file storage pipelines, and introduces best practices for production deployments.


## 👨‍💻 Author

**Ganesh Jadhav**  
📧 Email: jadhavg9370@gmail.com
🔗 GitHub: https://github.com/iam-ganeshjadhav
