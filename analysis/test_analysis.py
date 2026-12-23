"""Hand-computed instrumentation checks. All fixtures are synthetic, in memory only."""
import unittest
from capture import measure
from analyze import NS, ORDER, comparison, crossover, energy, integral, request

def sample(a,b,watts):
    return dict(interval_start_ns=int(a*NS),interval_end_ns=int(b*NS),cpu_w=watts,gpu_w=0,ane_w=0)

def base():
    return dict(phase="energy",scored="1",qualified="1",quality_pass="1",completed="1",submit_ns=NS*3//2,
                complete_ns=NS*7//2, pre_start_ns=0,pre_end_ns=NS,post_start_ns=4*NS,post_end_ns=5*NS,
                first_id_ns=2*NS,last_id_ns=3*NS,native_prefill_ns=NS//4,input_ids=16000,output_ids=128,cadence_ns=NS)

class Checks(unittest.TestCase):
    def test_callback_boundaries(self):
        def submit(on_id,on_chunk):
            on_id(4)
            on_id(5)
            on_chunk("example")
            return dict(input_ids=16000,output_ids=2,output_text="example",stop_reason="EOS")
        measured=measure(submit,clock=iter([20,30,40,42,50]).__next__)
        self.assertEqual([measured[k] for k in ("submit_ns","first_id_ns","last_id_ns","first_chunk_ns","complete_ns")],
                         [20,30,40,42,50])
        def buffered(on_id,on_chunk):
            on_chunk("example")
            return dict(input_ids=16000,output_ids=2,output_text="example",stop_reason="EOS")
        measured=measure(buffered,clock=iter([20,42,50]).__next__)
        self.assertIsNone(measured["first_id_ns"])
        self.assertIsNone(measured["last_id_ns"])

    def test_weighted(self):
        rows=[sample(i,i+1,w) for i,w in enumerate([2,4,8,4,4])]
        out=energy(rows,base())
        self.assertEqual((out["net_j"],out["net_w"],out["samples"]),(6,3,[1,3,1]))
        self.assertEqual((out["pre_only_j"],out["post_only_j"]),(8,4))
        self.assertEqual(out["shifted_net_j"],dict(earlier=3,later=4))
    def test_missing(self):
        rows=[sample(i,i+1,2) for i in range(5)]
        del rows[2]["ane_w"]
        result=request(base(),rows)
        self.assertIn("energy_unavailable",result)
        self.assertEqual(result["decode_tps"],127)
        self.assertEqual(result["ttft_s"],.5)
        self.assertEqual(result["prefill_tps"],64000)
        self.assertEqual(result["input_per_ttft"],32000)
        self.assertEqual(result["wall_s"],2)
    def test_combined_once(self):
        row=sample(0,1,8)
        row["combined_cpu_gpu_ane_w"]=7
        self.assertEqual(integral([row],0,NS),(7,1))
    def test_holes_and_overlaps(self):
        for first_end in (.4,.6):
            with self.assertRaises(ValueError):
                integral([sample(0,first_end,2),sample(.5,1,2)],0,NS)
    def test_nonpositive(self):
        for w,expected in ((2,0),(1,-2)):
            rows=[sample(i,i+1,x) for i,x in enumerate([2,w,w,w,2])]
            result=energy(rows,base())
            self.assertEqual(result["net_j"],expected)
            self.assertFalse(result["positive"])
            cells={("energy",1,i):(dict(arm=arm,output_ids=128),{"net_j":expected if arm=="A" else 1})
                   for i,arm in enumerate("ABBA",1)}
            self.assertIsNone(comparison(cells,"net_j","energy",fixed=True)["summary"])
    def test_blocks_and_eos(self):
        cells={}
        for block in (1,2):
            for pos,arm in enumerate(ORDER[block-1],1):
                cells["latency",block,pos]=(dict(arm=arm,output_ids=128),dict(wall_s=4 if arm=="A" else 2,
                    ttft_s=3 if arm=="A" else 1,decode_tps=4 if arm=="A" else 2))
        self.assertEqual(comparison(cells,"wall_s","latency",fixed=True)["ci95"],[2,2])
        self.assertEqual(crossover(cells)["total_output_ids"],9)
        cells["latency",1,1][0]["output_ids"]=60
        self.assertEqual(len(comparison(cells,"wall_s","latency",fixed=True)["blocks"]),1)
        self.assertEqual(len(comparison(cells,"wall_s","latency",fixed=False)["blocks"]),2)
        del cells["latency",2,1]
        r=comparison(cells,"wall_s","latency",fixed=True)
        self.assertEqual((r["blocks"],len(r["paired_partial"])),([],2))
    def test_chunk_boundary(self):
        r=base()
        del r["first_id_ns"]
        r["first_chunk_ns"]=2*NS
        r["phase"]="latency"
        out=request(r,[])
        self.assertNotIn("ttft_s",out)
        self.assertNotIn("decode_tps",out)
        self.assertEqual(out["first_chunk_s"],.5)

if __name__=="__main__":
    unittest.main(verbosity=2)
