"""No build, GPU or movie needed. Exercise the gate on fixed luma crops."""
import sys
from pathlib import Path
import unittest
import cv2 as cv
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dive'))
from surface_check import check_alignment, check_panel, KEYS, LAYERS, MINIMUM, scores, reference, require_pass


class SurfaceChecks(unittest.TestCase):
    def test_originals_pass_and_mild_exposure_change_is_allowed(self):
        for engine in LAYERS:
            for i in KEYS:
                a=reference(engine,i)
                for actual in (a,a*.96+2):
                    with self.subTest(engine=engine,i=i):
                        for k,v in scores(a,actual,i).items():
                            self.assertGreaterEqual(v,MINIMUM[k],k)

    def test_background_only_blur_is_rejected(self):
        for engine in LAYERS:
            a=reference(engine,0)
            b=a.copy()
            b[50:140]=cv.GaussianBlur(a,(0,0),3)[50:140]
            s=scores(a,b,0)
            self.assertLess(s['distance detail'],MINIMUM['distance detail'])
            self.assertAlmostEqual(s['foreground detail'],1.)

    def test_flattened_troughs_are_rejected(self):
        for engine in LAYERS:
            a=reference(engine,24)
            s=scores(a,a*.48+53,24)
            self.assertLess(s['foreground contrast'],MINIMUM['foreground contrast'])
            self.assertLess(s['foam relief'],MINIMUM['foam relief'])

    def test_different_geometry_fails_even_with_sharp_detail(self):
        for engine in LAYERS:
            a=reference(engine,0)
            s=scores(a,np.fliplr(a),0)
            self.assertLess(s['crest layout'],MINIMUM['crest layout'])

    def test_spray_removal_is_rejected(self):
        for engine in LAYERS:
            a=reference(engine,70)
            b=a.copy()
            b[63:109,170:470]=cv.GaussianBlur(a,(0,0),3)[63:109,170:470]
            self.assertLess(scores(a,b,70)['spray'],MINIMUM['spray'])

    def test_wrong_panel_between_reference_frames(self):
        frame=np.zeros((1920,1080,3),np.uint8)
        for j,n in enumerate(LAYERS):
            frame[640*j+210:640*j+552]=reference(n,0)[:,:,None]
        frame[1280:]=frame[:640]
        self.assertFalse(check_alignment(frame,1))
        frame[1280:]=0
        self.assertTrue(any("Three.js" in e for e in check_alignment(frame,1)))
        frame[1280:]=frame[:640]
        frame[640:1280]=0
        self.assertTrue(check_alignment(frame,1))

    def test_web_uses_frozen_unreal_crops(self):
        panel=np.zeros((640,1080,3),np.uint8)
        panel[210:552]=reference('ue',0)[:,:,None]
        self.assertFalse(check_panel(panel,'web',0))
        self.assertTrue(check_panel(cv.GaussianBlur(panel,(0,0),3),'web',0))

    def test_gate_raises(self):
        with self.assertRaises(RuntimeError):
            require_pass(['regression'])


if __name__=='__main__':
    unittest.main()
