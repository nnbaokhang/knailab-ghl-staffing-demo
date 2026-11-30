"""Local, synthetic CRM simulator. No external requests or message delivery."""
import sqlite3, json, csv, io, re
from datetime import datetime, timezone
from contextlib import contextmanager
STAGES=['New lead','Nurturing','Discovery booked','Discovery attended','Follow-up','Agreement sent','Closed won','Closed lost']
PODS=[('Alex','Jordan'),('Morgan','Taylor')]
def now(): return datetime.now(timezone.utc).isoformat()
class CRM:
 def __init__(self,path='demo.db'):
  self.path=path
  with self.db() as c:
   c.executescript('''CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,name TEXT,industry TEXT,source TEXT,campaign TEXT,adset TEXT,setter TEXT,closer TEXT,stage TEXT,consent INTEGER DEFAULT 0,legacy INTEGER DEFAULT 0,booked INTEGER DEFAULT 0,attended INTEGER DEFAULT 0,phone TEXT);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,lead INTEGER,kind TEXT,payload TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS outbox(key TEXT PRIMARY KEY,lead INTEGER,action TEXT,status TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT); INSERT OR IGNORE INTO settings VALUES('mode','hold');''')
 @contextmanager
 def db(self):
  c=sqlite3.connect(self.path,timeout=10);c.row_factory=sqlite3.Row
  try:
   with c: yield c
  finally:c.close()
 def mode(self,value):
  if value not in ('hold','live'):raise ValueError('Invalid mode')
  with self.db() as c:c.execute('UPDATE settings SET value=? WHERE key="mode"',(value,))
 def queue(self,c,lead,action,key):
  c.execute('INSERT OR IGNORE INTO outbox VALUES(?,?,?,?,?)',(key,lead,action,'simulated',now()))
 def lead(self,c,p,legacy=False):
  email=p.get('email','').strip().lower()
  if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise ValueError('Valid email required')
  existing=c.execute('SELECT * FROM leads WHERE email=?',(email,)).fetchone()
  if existing:return existing['id'],False
  setter,closer=PODS[c.execute('SELECT COUNT(*) FROM leads').fetchone()[0]%len(PODS)]
  cur=c.execute('INSERT INTO leads(email,name,industry,source,campaign,adset,setter,closer,stage,consent,legacy,phone) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(email,p.get('name',''),p.get('industry','Other'),p.get('source','Sheets' if legacy else 'Meta'),p.get('campaign',''),p.get('adset',''),setter,closer,'New lead',int(p.get('consent') is True),int(legacy),p.get('phone','')))
  return cur.lastrowid,True
 def event(self,e):
  eid=e['id'];kind=e['kind'];p=e.get('data',{})
  if kind not in ('lead','booked','attended','no_show','stage','call','sms','signed','unsubscribe'):raise ValueError('Unknown event')
  with self.db() as c:
   c.execute('BEGIN IMMEDIATE')
   if c.execute('SELECT 1 FROM events WHERE id=?',(eid,)).fetchone():return {'duplicate':True}
   if kind=='lead': lid,new=self.lead(c,p)
   else:
    lid=int(p['lead_id']);new=False
   l=c.execute('SELECT * FROM leads WHERE id=?',(lid,)).fetchone()
   if not l:raise ValueError('Unknown lead')
   active=c.execute('SELECT value FROM settings WHERE key="mode"').fetchone()[0]=='live'
   terminal=l['stage'] in ('Closed won','Closed lost')
   if kind=='lead' and new and active and l['consent'] and not l['legacy']:
    self.queue(c,lid,'Industry nurture: '+l['industry'],f'{lid}:nurture:1');c.execute('UPDATE leads SET stage="Nurturing" WHERE id=?',(lid,))
   if kind=='unsubscribe':c.execute('UPDATE leads SET consent=0 WHERE id=?',(lid,))
   if kind=='booked' and not terminal:
    c.execute('UPDATE leads SET booked=1,stage="Discovery booked" WHERE id=?',(lid,))
    if active and l['consent'] and p.get('appointment_id'):self.queue(c,lid,'Zoom booking reminder',f'{lid}:reminder:{p["appointment_id"]}')
   if kind=='attended' and not terminal and l['booked']:
    c.execute('UPDATE leads SET attended=1,stage="Discovery attended" WHERE id=?',(lid,))
    self.queue(c,lid,'Setter to closer handoff',f'{lid}:handoff')
   if kind=='no_show' and not terminal and l['stage']=='Discovery booked':
    c.execute('UPDATE leads SET stage="Follow-up" WHERE id=?',(lid,))
    if active and l['consent'] and p.get('appointment_id'):self.queue(c,lid,'No-show rebooking',f'{lid}:rebook:{p["appointment_id"]}')
   if kind=='stage':
    stage=p['stage'];
    if stage not in STAGES:raise ValueError('Invalid stage')
    c.execute('UPDATE leads SET stage=? WHERE id=?',(stage,lid))
    if stage=='Agreement sent' and active:self.queue(c,lid,'DocuSign agreement review',f'{lid}:agreement')
   if kind=='signed' and l['stage']=='Agreement sent':
    c.execute('UPDATE leads SET stage="Closed won" WHERE id=?',(lid,));self.queue(c,lid,'ClickUp onboarding task',f'{lid}:onboarding')
   c.execute('INSERT INTO events VALUES(?,?,?,?,?)',(eid,lid,kind,json.dumps(p),now()))
   return {'lead_id':lid,'duplicate':False}
 def import_csv(self,raw,commit=False):
  rows=list(csv.DictReader(io.StringIO(raw))); seen=set(); result={'rows':len(rows),'new':0,'duplicate':0,'invalid':0}
  with self.db() as c:
   c.execute('BEGIN IMMEDIATE')
   for p in rows:
    email=p.get('email','').strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):result['invalid']+=1;continue
    if email in seen or c.execute('SELECT 1 FROM leads WHERE email=?',(email,)).fetchone():result['duplicate']+=1;continue
    seen.add(email);result['new']+=1
    if commit:self.lead(c,{**p,'consent':False},True)
  return result
 def snapshot(self):
  with self.db() as c:
   leads=[dict(x) for x in c.execute('SELECT * FROM leads ORDER BY id DESC')];events=[dict(x) for x in c.execute('SELECT * FROM events ORDER BY rowid DESC LIMIT 30')];outbox=[dict(x) for x in c.execute('SELECT * FROM outbox ORDER BY rowid DESC LIMIT 30')];mode=c.execute('SELECT value FROM settings WHERE key="mode"').fetchone()[0]
  pods={}
  for l in leads:
   k=l['setter']+' / '+l['closer'];d=pods.setdefault(k,{'leads':0,'booked':0,'attended':0,'won':0});d['leads']+=1;d['booked']+=l['booked'];d['attended']+=l['attended'];d['won']+=l['stage']=='Closed won'
  return dict(leads=leads,events=events,outbox=outbox,mode=mode,pods=pods,stages=STAGES)
