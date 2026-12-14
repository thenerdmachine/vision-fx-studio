import unittest
from .timeline_model import Timeline
from .render_engine import candidates, video_args, export_command

class TimelineTests(unittest.TestCase):
    def test_split_delete_undo_redo(self):
        t=Timeline()
        uid=t.add("original.mp4",0,100)
        right=t.split(uid,30)
        t.delete(uid)
        self.assertEqual((t.clips[0].uid,t.clips[0].position,t.clips[0].start),(right,0,30))
        t.undo()
        self.assertEqual(len(t.clips),2)
        t.redo()
        self.assertEqual(len(t.clips),1)
    def test_keep_and_ripple(self):
        t=Timeline()
        uid=t.add("a.mp4",0,100)
        t.add("b.mp4",0,20,100)
        t.keep_range(uid,20,75)
        self.assertEqual([(c.start,c.end,c.position) for c in t.clips],[(20,75,0),(0,20,55)])
    def test_other_track_unchanged(self):
        t=Timeline()
        uid=t.add("a",0,100)
        t.add("b",0,100,0,1)
        t.delete(uid)
        self.assertEqual(t.clips[0].position,0)
    def test_invalid_range(self):
        t=Timeline()
        with self.assertRaises(ValueError):
            t.add("a",10,5)

class RenderTests(unittest.TestCase):
    def test_auto(self):
        self.assertEqual(candidates("hevc"),["hevc_amf","hevc_nvenc","libx265"])
    def test_cpu(self):
        self.assertEqual(candidates("hevc","cpu"),["libx265"])
    def test_no_fallback(self):
        self.assertEqual(candidates("hevc","amf",False),["hevc_amf"])
    def test_default_args(self):
        args=video_args("hevc_amf",3840,2160,120,80,10)
        self.assertIn("p010le",args)
        self.assertIn("80M",args)
    def test_invalid_container(self):
        with self.assertRaises(ValueError):
            export_command("ffmpeg","a.mp4","b.webm",codec="hevc")

if __name__=="__main__":
    unittest.main()
