import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mechdesign.spec import natural_plate, normalize
from mechdesign.ui import artifact
from mechdesign.workflow import generate, revisions


class InputContracts(unittest.TestCase):
    def test_base_plate_natural_language(self):
        request="베이스 플레이트 100 × 80 × 10 mm. Ø8 관통홀 4개 각 모서리에서 10 mm."
        data=natural_plate(request)
        self.assertEqual(data,{"length":100,"width":80,"thickness":10,"diameter":8,"offset":10})
        with self.assertRaises(ValueError):
            natural_plate(request.replace("4개","6개"))

    def test_invalid_sizes_and_explicit_defaults(self):
        data,provenance=normalize("plate",{"length":120})
        self.assertEqual(data["length"],120)
        self.assertEqual(provenance["specified"],{"length":120})
        self.assertEqual(provenance["assumed"]["offset"],10)
        for kind,params in (("plate",{"offset":2}),("plate",{"length":True}),
                            ("stage",{"stroke":1000}),("cutting",{"terrace":30})):
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                normalize(kind,params)

    def test_invalid_request_creates_no_project(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            with self.assertRaises(ValueError):
                generate(root,{"project":"bad","kind":"plate","parameters":{"offset":1}})
            self.assertEqual(list(root.iterdir()),[])


class PublicationContracts(unittest.TestCase):
    def test_only_passed_revision_and_known_pose_are_available(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            revision=root/"rail"/"rev_001"
            revision.mkdir(parents=True)
            manifest=revision/"validation.json"
            report={"project":"rail","poses":["home"],"status":"FAIL"}
            manifest.write_text(json.dumps(report),encoding="utf-8")
            self.assertEqual(revisions(root,"rail"),[])
            report["status"]="PASS"
            manifest.write_text(json.dumps(report),encoding="utf-8")
            self.assertEqual(artifact(root,"/files/rail/rev_001/home.step"),revision/"home.step")
            for path in ("/files/rail/rev_001/end.step","/files/rail/rev_001/../validation.json",
                         "/files/rail/rev_001/home/other.svg","/files/rail/rev_001/spec.json"):
                with self.subTest(path=path),self.assertRaises(ValueError):
                    artifact(root,path)
