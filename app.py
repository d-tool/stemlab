from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import uuid, subprocess, sys, json, shutil
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'projects'; DATA.mkdir(exist_ok=True)
app=FastAPI()
def save(p, **kw):
 f=p/'status.json'; d=json.loads(f.read_text()) if f.exists() else {}; d.update(kw); tmp=p/'status.tmp'; tmp.write_text(json.dumps(d)); tmp.replace(f)
def separate(p):
 try:
  save(p,state='processing')
  with (p/'engine.log').open('w') as log:
   subprocess.run(['ffmpeg','-y','-i',str(p/'source.mp3'),str(p/'original.wav')],stdout=log,stderr=log,check=True)
   subprocess.run([sys.executable,'-m','demucs','-n','htdemucs_6s','-o',str(p/'output'),str(p/'original.wav')],stdout=log,stderr=log,check=True)
  stems=[]
  for f in (p/'output'/'htdemucs_6s'/'original').glob('*.wav'):
   shutil.move(str(f),str(p/f.name)); stems.append(f.stem)
  if not stems: raise RuntimeError('No stems generated')
  save(p,state='complete',stems=stems)
 except Exception as e: save(p,state='error',error=str(e)+' — see engine.log in project folder')
@app.post('/api/projects')
async def upload(background:BackgroundTasks, file:UploadFile=File(...)):
 if Path(file.filename or '').suffix.lower() not in {'.mp3','.wav'}: raise HTTPException(400,'Use MP3 or WAV')
 p=DATA/uuid.uuid4().hex; p.mkdir(); size=0
 with (p/'source.mp3').open('wb') as out:
  while chunk:=await file.read(1024*1024):
   size+=len(chunk)
   if size>200*1024*1024: out.close(); shutil.rmtree(p); raise HTTPException(413,'Maximum 200 MB')
   out.write(chunk)
 save(p,id=p.name,name=file.filename,state='queued',stems=[]); background.add_task(separate,p); return {'id':p.name}
@app.get('/api/projects')
def projects():
 return [json.loads(f.read_text()) for f in DATA.glob('*/status.json')]
@app.get('/api/projects/{id}')
def status(id:str):
 if len(id)!=32 or any(c not in '0123456789abcdef' for c in id): raise HTTPException(404)
 f=DATA/id/'status.json'
 if not f.exists(): raise HTTPException(404)
 return json.loads(f.read_text())
app.mount('/audio',StaticFiles(directory=DATA),name='audio')
app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='ui')
