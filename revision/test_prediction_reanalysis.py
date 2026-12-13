"""Numerical cross-checks for the custom frequency-weighted estimators."""
import unittest
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss
from reanalyze_prediction import ScoreCache, METRICS, linked_clusters, holm


class ReanalysisChecks(unittest.TestCase):
    def test_integer_weights_match_explicit_cluster_copies(self):
        rng=np.random.default_rng(92)
        y=rng.binomial(1,.2,121)
        # Deliberate ties exercise weighted AUC and AP threshold calculations.
        p=np.round(rng.uniform(.001,.99,len(y)),1)
        w=rng.integers(0,4,len(y))
        keep=np.repeat(np.arange(len(y)),w)
        yy=y[keep]; pp=np.clip(p[keep],1e-15,1-1e-15)
        actual=dict(zip(METRICS,ScoreCache(y,p,.17).evaluate(w)))
        for key,expected in [('roc_auc',roc_auc_score(yy,pp)),('average_precision',average_precision_score(yy,pp)),
                             ('brier_score',brier_score_loss(yy,pp)),('log_loss',log_loss(yy,pp))]:
            self.assertAlmostEqual(actual[key],expected,places=12)
        frame=pd.DataFrame({'y':yy,'p':pp})
        frame['bin']=pd.qcut(frame.p.rank(method='first'),q=10,labels=False)
        b=frame.groupby('bin').agg(n=('y','size'),y=('y','mean'),p=('p','mean'))
        expected=(b.n*abs(b.y-b.p)).sum()/len(frame)
        self.assertAlmostEqual(actual['ece10'],expected,places=12)
        order=np.argsort(-pp,kind='stable')
        self.assertAlmostEqual(actual['recall_at_10'],yy[order[:10]].sum()/yy.sum(),places=12)

    def test_file_and_event_connections_are_transitive(self):
        d=pd.DataFrame({'repo':['a','a','a','a','b'],'file_path':['x','x','y','z','q'],
                        'advisory_ids':['CVE-A',np.nan,'CVE-A;CVE-B','CVE-B',np.nan]})
        c=linked_clusters(d)
        self.assertEqual(len(set(c[:4])),1)
        self.assertNotEqual(c[0],c[4])

    def test_constant_oracle_brier_skill_is_zero(self):
        y=np.array([0,0,0,1])
        got=dict(zip(METRICS,ScoreCache(y,np.full(4,.25),.1).evaluate()))
        self.assertAlmostEqual(got['brier_skill_oracle'],0)
        self.assertEqual(got['ece10'],0)
        self.assertTrue(np.isnan(got['recall_at_10']))

    def test_holm(self):
        np.testing.assert_allclose(holm([.01,.04,.03]),[.03,.06,.06])

    def test_retrospective_oracle_is_refitted_in_each_bootstrap(self):
        y=np.array([0,0,0,1]);weights=np.array([1,1,1,3])
        c=ScoreCache(y,np.full(4,.25),.1,oracle_prevalence=True)
        got=dict(zip(METRICS,c.evaluate(weights)))
        self.assertAlmostEqual(got['mean_score'],.5)
        self.assertAlmostEqual(got['brier_score'],.25)
        self.assertAlmostEqual(got['log_loss'],np.log(2))
        self.assertEqual(got['ece10'],0)
        self.assertEqual(got['brier_skill_oracle'],0)


if __name__=='__main__':unittest.main()
