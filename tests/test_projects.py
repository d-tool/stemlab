import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import BackgroundTasks, HTTPException

import app


class ProjectDeletionTest(unittest.TestCase):
 def test_delete_removes_only_selected_project(self):
  with tempfile.TemporaryDirectory() as directory:
   root = Path(directory)
   project = root/('a'*32)
   other = root/('b'*32)
   project.mkdir()
   other.mkdir()
   (project/'source.mp3').write_bytes(b'audio')
   (other/'source.mp3').write_bytes(b'other')
   with patch.object(app, 'DATA', root):
    app.delete_project(project.name)
    self.assertFalse(project.exists())
    self.assertTrue((other/'source.mp3').exists())
    for invalid in (project.name, '../other'):
     with self.assertRaises(HTTPException) as error:
      app.delete_project(invalid)
     self.assertEqual(error.exception.status_code, 404)

 def test_queued_and_processing_projects_cannot_be_deleted(self):
  class Upload:
   filename = 'song.mp3'
   def __init__(self): self.chunks = iter([b'audio', b''])
   async def read(self, size): return next(self.chunks)

  with tempfile.TemporaryDirectory() as directory, patch.object(app, 'DATA', Path(directory)):
   background = BackgroundTasks()
   project_id = asyncio.run(app.upload(background, Upload()))['id']
   project = Path(directory)/project_id
   try:
    with self.assertRaises(HTTPException) as error:
     app.delete_project(project_id)
    self.assertEqual(error.exception.status_code, 409)

    def run(command, **kwargs):
     with self.assertRaises(HTTPException) as error:
      app.delete_project(project_id)
     self.assertEqual(error.exception.status_code, 409)
     raise RuntimeError('Test separation failure')

    with patch.object(app.subprocess, 'run', side_effect=run):
     app.separate(project)
    app.delete_project(project_id)
    self.assertFalse(project.exists())
   finally:
    with app.state_lock: app.active_projects.discard(project_id)


if __name__ == '__main__':
 unittest.main()
