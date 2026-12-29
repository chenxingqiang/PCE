import unittest
import numpy as np
from pce.golden import reduce_reference
from pce.mesh import PowerButterfly,PerOutputCalibration,dual_rail_reduce,quantize_unit
from pce.metrics import error_metrics,throughput_uplift
from pce.contract import Request,ApproximationContract,choose_path
from pce.bench import cases,run

class ReferenceTests(unittest.TestCase):
    def test_ideal_matrix_and_conservation(self):
        for n in (2,4,8):
            a=PowerButterfly.ideal(n).transfer_matrix()
            np.testing.assert_allclose(a,np.full((n,n),1/n))
            np.testing.assert_allclose(a.sum(axis=0),np.ones(n))

    def test_signed_sum_avg_every_output(self):
        x=np.array([[1,-2,4],[-3,2,-4],[4,-1,0],[-2,1,0.]])
        m=PowerButterfly.ideal(4);c=PerOutputCalibration.from_mesh(m)
        for op in ("sum","avg"):
            np.testing.assert_allclose(dual_rail_reduce(x,m,c,op),
                 np.broadcast_to(reduce_reference(x,op),x.shape),atol=1e-13)

    def test_zero_and_scale(self):
        m=PowerButterfly.ideal(2);c=PerOutputCalibration.from_mesh(m)
        np.testing.assert_array_equal(dual_rail_reduce(np.zeros((2,8)),m,c,"sum"),0)
        with self.assertRaises(ValueError): dual_rail_reduce(np.ones((2,1)),m,c,"sum",common_scale=.2)

    def test_uniform_loss_calibration(self):
        m=cases(4)[1][1];c=PerOutputCalibration.from_mesh(m)
        np.testing.assert_allclose(c.gains,10**(-5/10))
        x=np.random.default_rng(1).normal(size=(4,4096))
        np.testing.assert_allclose(dual_rail_reduce(x,m,c,"sum"),np.broadcast_to(x.sum(0),x.shape),atol=1e-12)

    def test_nonuniform_gain_does_not_fix_rank_imbalance(self):
        m=cases(4)[2][1];c=PerOutputCalibration.from_mesh(m)
        self.assertGreater(c.residual_to_ideal_average(m),.01)
        self.assertGreater(error_metrics(dual_rail_reduce(np.eye(4),m,c,"sum"),np.ones(4))["max_abs_error"],.01)

    def test_passivity(self):
        for _,m,_,_ in cases(4):
            a=m.transfer_matrix();self.assertTrue((a>=0).all());self.assertTrue((a.sum(0)<=1+1e-12).all())

    def test_policy(self):
        m=PowerButterfly.ideal(4);c=PerOutputCalibration.from_mesh(m);a=ApproximationContract()
        flags=dict(health_ok=True,scale_agreed=True,calibration_valid=True,numeric_contract_valid=True)
        self.assertEqual(choose_path(Request(4,"sum","fp16"),m,c,a,**flags)[0],"digital")
        self.assertEqual(choose_path(Request(4,"sum","fp16",True),m,c,a)[0],"digital")
        self.assertEqual(choose_path(Request(4,"sum","fp16",True),m,c,a,**flags)[0],"optical_candidate")
        self.assertEqual(choose_path(Request(4,"max","fp16",True),m,c,a,**flags)[0],"digital")
        self.assertEqual(choose_path(Request(4,"sum","fp32",True),m,c,a,**flags)[0],"digital")
        m=cases(4)[2][1];c=PerOutputCalibration.from_mesh(m)
        self.assertEqual(choose_path(Request(4,"sum","fp16",True),m,c,a,**flags)[0],"digital")

    def test_invalid_inputs(self):
        m=PowerButterfly.ideal(4);c=PerOutputCalibration.from_mesh(m)
        for x in (np.zeros((3,1)),np.full((4,1),np.inf),np.zeros((4,0))):
            with self.assertRaises(ValueError): dual_rail_reduce(x,m,c,"sum")
        with self.assertRaises(ValueError): PowerButterfly.ideal(3)
        with self.assertRaises(ValueError): quantize_unit(np.ones(1),0)

    def test_amdahl(self):
        self.assertAlmostEqual(throughput_uplift(.23,2,.02),1/.905-1)
        self.assertAlmostEqual(throughput_uplift(.4,2,.02),1/.82-1)

    def test_synthetic_bench(self):
        a=run(4,128,42);self.assertEqual(a,run(4,128,42))
        self.assertEqual(a["evidence_class"],"synthetic_model_not_measurement")
        self.assertEqual(a["logical_payload_bytes_per_rank_fp16"],256)
        self.assertEqual(a["cases"][2]["policy_path"],"digital")
        self.assertLess(a["cases"][0]["errors"]["nrmse_rms"],1e-12)

if __name__=="__main__":unittest.main()
