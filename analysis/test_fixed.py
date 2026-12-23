"""Fixed-work inclusion and baseline-subtracted energy on synthetic records."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fixed import NS, fixed


class FixedWork(unittest.TestCase):
    def test_energy_requires_exact_work_and_all_rails(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            schema = Path(__file__).resolve().parents[1] / "schema"
            def writer(file, records):
                with (schema / file).open(newline="") as template:
                    fields = next(csv.reader(template))
                with (root / file).open("w", newline="") as stream:
                    out = csv.DictWriter(stream, fieldnames=fields)
                    out.writeheader()
                    out.writerows(records)
            requests, power = [], []
            for i, arm in enumerate("ABBA", 1):
                rid = str(i)
                requests.append(dict(request_id=rid, phase="energy", block=1, position=i, arm=arm,
                                     scored=1, completed=1, qualified=1, quality_pass=0, input_ids=16000,
                                     output_ids=128, submit_ns=10*NS, complete_ns=12*NS, pre_start_ns=0,
                                     pre_end_ns=10*NS, post_start_ns=12*NS, post_end_ns=22*NS,
                                     cadence_ns=NS))
                for start, end, watts in [(0,10,1),(10,12,5 if arm=="A" else 3),(12,22,1)]:
                    power.append(dict(request_id=rid, interval_start_ns=start*NS, interval_end_ns=end*NS,
                                      cpu_w=watts, gpu_w=0, ane_w=0))
            writer("requests.csv",requests)
            writer("power.csv",power)
            result=fixed(root)
            self.assertEqual(result["observations"],4)
            self.assertEqual(result["requests"]["1"]["net_j"],8)
            self.assertAlmostEqual(result["net_energy_per_fixed_request"]["blocks"][0],2)
            self.assertFalse(result["completed_summary_efficiency_claims"])
            requests[1]["output_ids"]=127
            power[-2].pop("ane_w")
            writer("requests.csv", requests)
            writer("power.csv", power)
            result=fixed(root)
            self.assertIn("2",result["exclusions"])
            self.assertIn("energy_unavailable",result["requests"]["4"])
            self.assertEqual(result["net_energy_per_fixed_request"]["blocks"],[])
