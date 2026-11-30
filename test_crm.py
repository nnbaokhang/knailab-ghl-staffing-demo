import unittest,tempfile
from pathlib import Path
from crm import CRM
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.c=CRM(str(Path(self.tmp.name)/'test.db'))
 def lead(self,id='1',email='a@example.com'):
  return self.c.event({'id':id,'kind':'lead','data':{'email':email,'consent':True,'industry':'Healthcare'}})
 def event(self,id,kind,lead,**kw):return self.c.event({'id':id,'kind':kind,'data':{'lead_id':lead,**kw}})
 def test_dedup(self):
  self.c.mode('live');self.lead();self.assertTrue(self.lead()['duplicate']);self.lead('2','A@example.com');s=self.c.snapshot();self.assertEqual(len(s['leads']),1);self.assertEqual(len(s['outbox']),1)
 def test_migration(self):
  raw='email,name\na@example.com,A\nA@example.com,B\ninvalid,C\n';self.assertEqual(self.c.import_csv(raw),{'rows':3,'new':1,'duplicate':1,'invalid':1});self.assertEqual(len(self.c.snapshot()['leads']),0);self.c.mode('live');self.c.import_csv(raw,True);self.lead();self.assertEqual(len(self.c.snapshot()['outbox']),0);self.assertEqual(self.c.import_csv(raw,True)['new'],0)
 def test_lifecycle(self):
  self.c.mode('live');l=self.lead()['lead_id'];self.event('2','booked',l,appointment_id='a');self.event('3','attended',l);self.event('4','stage',l,stage='Agreement sent');self.event('5','signed',l);self.event('6','signed',l);s=self.c.snapshot();self.assertEqual(s['leads'][0]['stage'],'Closed won');self.assertEqual(len([x for x in s['outbox'] if x['action']=='ClickUp onboarding task']),1);self.assertEqual(s['leads'][0]['attended'],1)
 def test_consent(self):
  l=self.lead()['lead_id'];self.c.mode('live');self.event('2','unsubscribe',l);self.event('3','booked',l,appointment_id='a');self.event('4','no_show',l,appointment_id='a');self.assertEqual(len(self.c.snapshot()['outbox']),0)
 def test_pods(self):
  self.lead();self.lead('2','b@example.com');self.assertEqual(len(self.c.snapshot()['pods']),2)
if __name__=='__main__':unittest.main()
