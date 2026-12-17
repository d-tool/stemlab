from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import uuid, subprocess, sys, json, shutil, os
from threading import Lock
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'projects'; DATA.mkdir(exist_ok=True)
MODEL_CACHE=ROOT/'.cache'/'torch'
state_lock=Lock()
active_separations=0
active_projects=set()
app=FastAPI()
def save(p, **kw):
 f=p/'status.json'; d=json.loads(f.read_text()) if f.exists() else {}; d.update(kw); tmp=p/'status.tmp'; tmp.write_text(json.dumps(d)); tmp.replace(f)
def separate(p):
 global active_separations
 with state_lock:
  active_separations+=1
  active_projects.add(p.name)
 try:
  save(p,state='processing')
  with (p/'engine.log').open('w') as log:
   subprocess.run(['ffmpeg','-y','-i',str(p/'source.mp3'),str(p/'original.wav')],stdout=log,stderr=log,check=True)
   subprocess.run([sys.executable,'-m','demucs','-n','htdemucs_6s','-o',str(p/'output'),str(p/'original.wav')],stdout=log,stderr=log,check=True,env={**os.environ,'TORCH_HOME':str(MODEL_CACHE)})
  stems=[]
  for f in (p/'output'/'htdemucs_6s'/'original').glob('*.wav'):
   shutil.move(str(f),str(p/f.name)); stems.append(f.stem)
  if not stems: raise RuntimeError('No stems generated')
  save(p,state='complete',stems=stems)
 except Exception as e: save(p,state='error',error=str(e)+' — see engine.log in project folder')
 finally:
  with state_lock:
   active_separations-=1
   active_projects.discard(p.name)
@app.get('/api/model-cache')
def model_cache_status():
 with state_lock:
  files=[{'name':str(f.relative_to(MODEL_CACHE)), 'size':f.stat().st_size} for f in MODEL_CACHE.rglob('*') if f.is_file()]
  return {'files':files, 'size':sum(f['size'] for f in files), 'busy':active_separations>0}
@app.delete('/api/model-cache')
def clear_model_cache():
 with state_lock:
  if active_separations: raise HTTPException(409,'Cannot clear the model cache while separation is running.')
  if MODEL_CACHE.exists(): shutil.rmtree(MODEL_CACHE)
 return {'message':'Model cache cleared.'}
@app.post('/api/projects')
async def upload(background:BackgroundTasks, file:UploadFile=File(...)):
 if Path(file.filename or '').suffix.lower() not in {'.mp3','.wav'}: raise HTTPException(400,'Use MP3 or WAV')
 p=DATA/uuid.uuid4().hex; size=0; queued=False
 with state_lock:
  p.mkdir()
  active_projects.add(p.name)
 try:
  with (p/'source.mp3').open('wb') as out:
   while chunk:=await file.read(1024*1024):
    size+=len(chunk)
    if size>200*1024*1024: out.close(); shutil.rmtree(p); raise HTTPException(413,'Maximum 200 MB')
    out.write(chunk)
  save(p,id=p.name,name=file.filename,state='queued',stems=[]); background.add_task(separate,p); queued=True
  return {'id':p.name}
 finally:
  if not queued:
   with state_lock: active_projects.discard(p.name)
@app.get('/api/projects')
def projects():
 with state_lock: return [json.loads(f.read_text()) for f in DATA.glob('*/status.json')]
@app.get('/api/projects/{id}')
def status(id:str):
 if len(id)!=32 or any(c not in '0123456789abcdef' for c in id): raise HTTPException(404)
 with state_lock:
  f=DATA/id/'status.json'
  if not f.exists(): raise HTTPException(404)
  return json.loads(f.read_text())
@app.delete('/api/projects/{id}')
def delete_project(id:str):
 if len(id)!=32 or any(c not in '0123456789abcdef' for c in id): raise HTTPException(404)
 with state_lock:
  if id in active_projects: raise HTTPException(409,'Cannot delete a project while it is being uploaded or processed.')
  p=DATA/id
  if not p.is_dir(): raise HTTPException(404,'Project not found.')
  shutil.rmtree(p)
 return {'message':'Project deleted.'}
app.mount('/audio',StaticFiles(directory=DATA),name='audio')
app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='ui')
