import unittest
import numpy as np
from pce.mesh import PowerButterfly
from pce.bench import cases
from pce.field import coupler,waveguide,mzi,butterfly_field,output_power,covariance_from_power,phase_averaged_power
from pce.field_bench import run
from pce.topology import build_netlist,verify_netlist

class FieldTests(unittest.TestCase):
    def test_coupler_unitarity(self):
        for t in (0,.2,.5,.9,1):
            u=coupler(t)
            np.testing.assert_allclose(u.conj().T@u,np.eye(2),atol=1e-14)
            np.testing.assert_allclose(np.abs(coupler(t,3))**2,10**(-.3)*np.abs(u)**2)
    def test_waveguide(self):
        g=waveguide(10000,1.55,2.4,3)
        self.assertAlmostEqual(abs(g)**2,10**(-.3))
        with self.assertRaises(ValueError): waveguide(-1,1.55,2.4,3)
    def test_mzi_phase(self):
        np.testing.assert_allclose(np.abs(mzi(.5,.5,1,1))**2,[[0,1],[1,0]],atol=1e-14)
        np.testing.assert_allclose(np.abs(mzi(.5,.5,1,-1))**2,np.eye(2),atol=1e-14)
    def test_incoherent_agrees_with_power_butterfly(self):
        for n in (2,4,8):
            for _,m,_,_ in cases(n):
                rng=np.random.default_rng(12);phase=rng.normal(size=(n.bit_length()-1,n))
                h=butterfly_field(m,phase)
                np.testing.assert_allclose(np.abs(h)**2,m.transfer_matrix(),rtol=1e-13,atol=1e-13)
                p=rng.random(n)
                np.testing.assert_allclose(output_power(h,np.diag(p)),m.propagate(p[:,None])[:,0],atol=1e-13)
                self.assertLessEqual(np.linalg.svd(h,compute_uv=False).max(),1+1e-12)
    def test_matched_coherence_counterexample(self):
        h=butterfly_field(PowerButterfly.ideal(4));r=np.angle(h.conj().T[:,0]);p=np.ones(4)
        np.testing.assert_allclose(output_power(h,covariance_from_power(p,r,0)),p,atol=1e-14)
        np.testing.assert_allclose(output_power(h,covariance_from_power(p,r,1)),[4,0,0,0],atol=1e-14)
        np.testing.assert_allclose(output_power(h,covariance_from_power(p,r,.1)),[1.3,.9,.9,.9],atol=1e-14)
    def test_independent_phase_averaging(self):
        h=butterfly_field(PowerButterfly.ideal(4))
        np.testing.assert_allclose(phase_averaged_power(h,np.ones(4),16384,20261229),np.ones(4),atol=.03)
    def test_invalid_covariances(self):
        with self.assertRaises(ValueError): output_power(np.eye(2),[[1,2],[2,1]])
        with self.assertRaises(ValueError): output_power(np.eye(2),[[1,1j],[1j,1]])
    def test_bench_labels(self):
        a=run(4);self.assertEqual(a["evidence_class"],"synthetic_forward_field_model_not_measurement")
        self.assertAlmostEqual(a["matched_phase_cases"][-1]["max_abs_error"],3.0)

class TopologyTests(unittest.TestCase):
    def test_connected_unique_paths(self):
        for n in (2,4,8):
            d=build_netlist(n);verify_netlist(d)
            self.assertEqual(sum(x["kind"]=="mix_2x2" for x in d["devices"]),n//2*(n.bit_length()-1))
    def test_duplicate_edge_rejected(self):
        d=build_netlist(4);d["edges"].append(d["edges"][0])
        with self.assertRaises(ValueError):verify_netlist(d)
    def test_missing_edge_rejected(self):
        d=build_netlist(4);d["edges"].pop()
        with self.assertRaises(ValueError):verify_netlist(d)
