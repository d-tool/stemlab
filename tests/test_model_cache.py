import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
from fastapi import HTTPException


class ModelCacheTest(unittest.TestCase):
 def test_separation_uses_project_cache_for_demucs(self):
  with tempfile.TemporaryDirectory() as directory:
   project = Path(directory)

   def run(command, **kwargs):
    if '-m' in command:
     self.assertEqual(kwargs['env']['TORCH_HOME'], str(app.MODEL_CACHE))
     self.assertEqual(kwargs['env']['PATH'], os.environ['PATH'])
     output = project/'output'/'htdemucs_6s'/'original'
     output.mkdir(parents=True)
     (output/'vocals.wav').write_bytes(b'audio')

   with patch.object(app.subprocess, 'run', side_effect=run) as subprocess_run:
    app.separate(project)

   self.assertEqual(subprocess_run.call_count, 2)
   self.assertTrue((project/'vocals.wav').exists())
   self.assertEqual(app.json.loads((project/'status.json').read_text())['state'], 'complete')

 def test_status_and_clear_only_model_cache(self):
  with tempfile.TemporaryDirectory() as directory:
   root = Path(directory)
   cache = root/'cache'
   checkpoint = cache/'hub'/'checkpoints'/'model.th'
   checkpoint.parent.mkdir(parents=True)
   checkpoint.write_bytes(b'model')
   project = root/'project.wav'
   project.write_bytes(b'audio')
   with patch.object(app, 'MODEL_CACHE', cache):
    status = app.model_cache_status()
    self.assertEqual(status, {'files':[{'name':'hub/checkpoints/model.th', 'size':5}], 'size':5, 'busy':False})
    app.clear_model_cache()
    self.assertEqual(app.model_cache_status(), {'files':[], 'size':0, 'busy':False})
    self.assertTrue(project.exists())
    app.clear_model_cache()

 def test_clear_is_rejected_during_separation(self):
  with tempfile.TemporaryDirectory() as directory:
   project = Path(directory)
   def run(command, **kwargs):
    self.assertTrue(app.model_cache_status()['busy'])
    with self.assertRaises(HTTPException) as error:
     app.clear_model_cache()
    self.assertEqual(error.exception.status_code, 409)
    raise RuntimeError('Test separation failure')
   with patch.object(app, 'MODEL_CACHE', project/'cache'), patch.object(app.subprocess, 'run', side_effect=run):
    app.separate(project)
    self.assertFalse(app.model_cache_status()['busy'])
    self.assertEqual(app.json.loads((project/'status.json').read_text())['state'], 'error')


if __name__ == '__main__':
 unittest.main()
