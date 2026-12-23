"""Integration tests. All source events and both raters are synthetic."""
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from . import score_blind_audit_table7 as tool
else:
    import score_blind_audit_table7 as tool


def mkrow(n):
    r=dict.fromkeys(tool.HEADER,"")
    r.update(sample_id=f"C4-{n:03}",source_repo="example/demo",source_repo_id="1",
             event_id=str(n),event_time="2001-01-01 00:00:00",event_type="Test",
             source_context='Synthetic | quote " and \r\n测试 </script> 🧪 #1',literal_candidate_count="1",
             tar_entity_match_text="#1",tar_entity_type="Issue",tar_entity_id="I_1#1",
             target_repo_name="example/demo",target_repo_id="1")
    return r


def build(dir):
    (dir/"scripts").mkdir()
    for name in ("score_blind_audit_table7","table7_reports","table7_metrics","table7_arbitration_ui"):
        shutil.copyfile(Path(__file__).parent/(name+".py"),dir/"scripts"/(name+".py"))
    blank=[mkrow(n) for n in range(1,301)]
    for n in (2,4,5):
        blank[n-1].update(tar_entity_type="Object",tar_entity_id="",target_repo_id="",target_repo_name="")
    original=tool.csv_bytes(blank)
    aa=[dict(r,**dict.fromkeys(tool.JUDGES,"Y"),notes="Synthetic test") for r in blank]
    aa[1].update(judge_type="P",judge_entity="P",judge_target_repo="P",
                 corrected_type="Issue",corrected_target="I_9#1")
    aa[2].update(judge_entity="U",uncertainty_reason="Unresolved in fixture")
    aa[3].update(judge_type="NA",judge_entity="NA",judge_target_repo="NA")
    aa[4].update(judge_type="P",judge_entity="P",judge_target_repo="P",
                 corrected_type="Issue",corrected_target="I_2#1")
    for x in aa[5:20]:
        x.update(judge_reference="N",**dict.fromkeys(tool.JUDGES[1:],"NA"))
    bb=[dict(r,notes="Fixture two")for r in aa]
    bb[0].update(judge_span="N")
    bb[1].update(corrected_target="I_9#2")
    bb[3].update(judge_type="P",corrected_type="Actor",judge_entity="U",uncertainty_reason="No key")
    bb[5].update(**dict.fromkeys(tool.JUDGES,"Y"))
    bb[200].update(judge_entity="N",corrected_target="I_1#2")
    tri={sid:{"status":"AUTO","needs_review":False}for sid in tool.IDS}
    for idx,rid in ((1,"9"),(4,"2")):
        tri[aa[idx]["sample_id"]]["corrected_repo"]={"target_repo_id":rid,"target_repo_name":"demo/test"}
    files={tool.MASTER.name:original,tool.A.name:tool.csv_bytes(aa),tool.B.name:tool.csv_bytes(bb),
           tool.MANUAL.name:b"Test rules",tool.ATR.name:tool.encode(tri)}
    for key,b in files.items():
        (dir/key).write_bytes(b)
    hashes={name:tool.digest(b)for name,b in files.items()}
    hashes["annotator_A_lou_blind_300.csv"]=tool.digest(original)
    lock=dir/tool.LOCK.relative_to(tool.ROOT)
    lock.parent.mkdir(parents=True)
    lock.write_bytes(tool.encode({"sha256":hashes}))
    tiers=[{"sample_id":sid,"sample_tier":"SRS_200" if i<200 else "RARE_STRATA_100"}
           for i,sid in enumerate(tool.IDS)]
    (dir/"tiers.csv").write_bytes(tool.csv_bytes(tiers[::-1],["sample_id","sample_tier"]))
    return aa,bb,tri


def decisions(run,aa,tri):
    queue=tool.parse((run/"queue.json").read_bytes())
    d={}
    for x in queue["items"]:
        k=x["sample_id"]
        chosen=aa[tool.IDS.index(k)]
        q=tri[k].get("corrected_repo",{})
        d[k]={f:chosen[f] for f in tool.EDIT}
        d[k].update(arbiter="synthetic",evidence="synthetic check",rationale="unit test",
                    corrected_repo_id=q.get("target_repo_id",""),corrected_repo_name=q.get("target_repo_name",""),
                    confirmed=True)
    return {"run_id":queue["run_id"],"decisions":d}


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.aa,self.bb,self.tri=build(self.root)
        self.runpath=self.root/"coordinator_table7/pair"
        self.doc=self.runpath/"arbitration_decisions.json"

    def cli(self,*args,fail=False):
        p=subprocess.run([sys.executable,"-B","-X","utf8","scripts/score_blind_audit_table7.py",*args],
                         cwd=self.root,encoding="utf8",capture_output=True)
        self.assertEqual(p.returncode,2 if fail else 0,p.stdout+p.stderr)
        return p.stdout+p.stderr

    def get(self,name):
        return tool.parse((self.runpath/name).read_bytes())

    def test_full_run(self):
        self.cli("check")
        self.cli("prepare")
        q=self.get("queue.json")
        self.assertEqual(len(q["items"]),7)
        self.assertEqual(self.get("agreement.json")["exact"],296)
        page=(self.runpath/"arbitration.html").read_text(encoding="utf8")
        self.assertNotIn("测试 </script>",page)
        self.assertNotIn("SRS_200",page)
        self.assertFalse((self.runpath/"table7").exists())
        self.cli("publish","--tier-map","tiers.csv",fail=True)
        self.cli("prepare",fail=True)
        doc=decisions(self.runpath,self.aa,self.tri)
        self.doc.write_bytes(tool.encode(doc))
        self.cli("finalize")
        self.cli("publish","--tier-map","tiers.csv")
        results=self.get("table7/statistics.json")["groups"]
        self.assertEqual(results["SRS_200"]["agreement"]["exact"],197)
        self.assertEqual(results["RARE_STRATA_100"]["agreement"]["exact"],99)
        self.assertEqual(results["ALL_300"]["agreement"],self.get("agreement.json"))
        self.assertEqual(results["SRS_200"]["consensus"],tool.consensus(self.aa[:200]))
        self.assertEqual(results["SRS_200"]["u_rows"],1)
        self.assertIsNone(results["ALL_300"]["consensus"]["dimensions"]["judge_entity"]["precision_ci"])
        self.assertIn("simple random sample",(self.runpath/"table7/table7.tex").read_text("utf-8"))
        self.assertEqual(self.get("resolved/adjudication_log.json")["C4-003"]["left_as_u"],["judge_entity"])
        self.cli("publish","--tier-map","tiers.csv",fail=True)

    def test_invalid_qa_and_missing_inputs(self):
        self.cli("prepare","--ann-b","missing.csv",fail=True)
        wrong=[dict(r)for r in self.bb]
        wrong[6]["source_context"]+="modified"
        (self.root/tool.B.name).write_bytes(tool.csv_bytes(wrong))
        self.assertIn("只读",self.cli("prepare",fail=True))
        (self.root/tool.B.name).write_bytes(tool.csv_bytes(self.bb[::-1]))
        self.cli("prepare",fail=True)
        self.assertFalse(self.runpath.exists())
        r=dict(self.aa[0],**dict.fromkeys(tool.REPO,""))
        for k,v in [("judge_reference","P"),("judge_reference","N"),("judge_span","NA"),
                    ("judge_type","P"),("judge_entity","P"),("judge_entity","U"),("judge_target_repo","P")]:
            with self.assertRaises(ValueError):
                tool.check_row(dict(r,**{k:v}))

    def test_incomplete_reject_and_tampering(self):
        self.cli("prepare")
        self.cli("finalize",fail=True)
        for field in ("arbiter","evidence","rationale","confirmed","judge_span","corrected_repo_id"):
            doc=decisions(self.runpath,self.aa,self.tri)
            doc["decisions"]["C4-002"][field]=False if field=="confirmed" else ""
            self.doc.write_bytes(tool.encode(doc))
            self.cli("finalize",fail=True)
        doc=decisions(self.runpath,self.aa,self.tri)
        self.doc.write_bytes(tool.encode({**doc,"run_id":"wrong"}))
        self.cli("finalize",fail=True)
        doc["decisions"].pop("C4-002")
        self.doc.write_bytes(tool.encode(doc))
        self.cli("finalize",fail=True)
        self.assertFalse((self.runpath/"resolved").exists())
        self.doc.write_bytes(tool.encode(decisions(self.runpath,self.aa,self.tri)))
        self.cli("finalize")
        (self.runpath/"resolved/consensus.csv").write_bytes(b"changed")
        self.cli("publish","--tier-map","tiers.csv",fail=True)
        self.assertFalse((self.runpath/"table7").exists())

    def test_third_opinion_and_original_kappa(self):
        self.cli("prepare")
        original=self.get("agreement.json")
        doc=decisions(self.runpath,self.aa,self.tri)
        doc["decisions"]["C4-001"].update(judge_span="U",uncertainty_reason="Test third decision")
        self.doc.write_bytes(tool.encode(doc))
        self.cli("finalize")
        self.assertEqual(original,self.get("agreement.json"))
        self.assertEqual(self.get("resolved/descriptive_300.json")["dimensions"]["judge_span"]["counts"]["U"],1)
        self.cli("publish","--tier-map","tiers.csv")
        self.assertEqual(original,self.get("table7/statistics.json")["groups"]["ALL_300"]["agreement"])

    def test_independent_guardrails(self):
        (self.root/tool.B.name).unlink()
        self.cli("--dry-check")
        self.cli("prepare",fail=True)
        self.assertFalse(self.runpath.exists())
        self.cli("check","--tier-map","tiers.csv",fail=True)
        self.cli("publish",fail=True)
        self.cli("--consensus","anything.csv",fail=True)
        self.assertFalse(self.runpath.exists())

    def test_tiers(self):
        raw=(self.root/"tiers.csv").read_bytes()
        self.assertEqual(len(tool.tiers(raw)),300)
        for b in (raw.replace(b"SRS_200",b"RARE_STRATA_100",1),
                  raw.replace(b"C4-001",b"C4-002"),raw.replace(b"sample_tier",b"key"),raw[:-60]):
            with self.assertRaises(ValueError):
                tool.tiers(b)

    def test_independent_correction_and_no_disputed_rows(self):
        a=self.aa[0]
        b=dict(a,corrected_type="Issue",corrected_target="I_1#1")
        self.assertEqual(tool.differences(a,b,{},{}),([],[],[]))
        q=self.aa[1]
        self.assertTrue(tool.differences(q,q,{},{} )[2])
        # Same labels and two differing repository corrections must never pass silently.
        left=dict(q,corrected_repo_id="7",corrected_repo_name="example/repo")
        right=dict(left,corrected_repo_id="8")
        self.assertIn("corrected_repo_id",tool.differences(left,right,{},{} )[1])
        for rows in (self.aa,self.bb):
            rows[2].update(judge_entity="Y",uncertainty_reason="")
        self.bb=[dict(r,notes="second")for r in self.aa]
        (self.root/tool.A.name).write_bytes(tool.csv_bytes(self.aa))
        (self.root/tool.B.name).write_bytes(tool.csv_bytes(self.bb))
        lock=self.root/tool.LOCK.relative_to(tool.ROOT)
        v=tool.parse(lock.read_bytes())
        v["sha256"][tool.A.name]=tool.digest(tool.csv_bytes(self.aa))
        lock.write_bytes(tool.encode(v))
        (self.root/"tri.json").write_bytes(tool.encode(self.tri))
        self.cli("prepare","--b-triage","tri.json")
        self.assertEqual(self.get("queue.json")["items"],[])
        self.cli("finalize")
        self.cli("publish","--tier-map","tiers.csv")


if __name__=="__main__":
    unittest.main()
