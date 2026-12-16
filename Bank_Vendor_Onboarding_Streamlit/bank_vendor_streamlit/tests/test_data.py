import unittest
import sqlite3
import math
from data import DB, reference_data, scenario, summarize, query

class ModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=reference_data(); cls.defaults=cls.r['weights'].set_index('dimension').default_weight.to_dict()
    def test_integrity_and_grid(self):
        with sqlite3.connect(DB) as con:
            self.assertEqual(con.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(con.execute('SELECT COUNT(*) FROM simulation').fetchone()[0],119448)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM (SELECT complexity,volume,staffing,demand_profile FROM simulation GROUP BY 1,2,3,4)').fetchone()[0],3318)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM (SELECT complexity,volume,staffing,demand_profile,vendor,COUNT(*) n FROM simulation GROUP BY 1,2,3,4,5 HAVING n<>12)').fetchone()[0],0)
            self.assertEqual(con.execute('''SELECT COUNT(*) FROM (SELECT *, SUM(received-resolved) OVER (PARTITION BY complexity,volume,staffing,demand_profile,vendor ORDER BY monthno) AS expected FROM simulation) WHERE expected<>open OR resolved>capacity OR activated>approved OR approved>resolved OR exception_resolved>manual_resolved OR manual_resolved>resolved OR ontime2>ontime3 OR ontime3>ontime5 OR ontime5>ontime7 OR ontime7>resolved OR overdue2<overdue3 OR overdue3<overdue5 OR overdue5<overdue7 OR overdue2>open''').fetchone()[0],0)
    def test_default_matches_powerbi(self):
        m=scenario('Complex',18000,100,'Seasonal',12,3); s,w,lead=summarize(m,self.r['vendors'],self.defaults,self.defaults)
        self.assertEqual(lead,'Meridian')
        for row in query('SELECT * FROM default_scenario_check').itertuples():
            for old,new in [('received','received'),('resolved','resolved'),('backlog','backlog'),('overdue','overdue'),('sla','sla_rate'),('cost_per_resolved','unit_cost'),('activated','activated'),('quality','quality'),('completion','completion_rate'),('weighted_score','score')]:
                self.assertTrue(math.isclose(getattr(row,old),s.loc[row.vendor,new],rel_tol=1e-10),f'{row.vendor} {old}')
    def test_horizon_and_sla(self):
        a=scenario('Balanced',12000,80,'Flat',3,2);b=scenario('Balanced',12000,80,'Flat',12,7)
        self.assertEqual(len(a),9);self.assertEqual(len(b),36)
        bb=b[b.monthno<=3].reset_index(drop=True)
        self.assertTrue(a.resolved.equals(bb.resolved));self.assertTrue((a.on_time<=bb.on_time).all());self.assertTrue((a.overdue>=bb.overdue).all())
    def test_mandatory_gates(self):
        m=scenario('Simple',1000,130,'Flat',6,5);w={k:100 if k=='technology' else 0 for k in self.defaults};s,n,lead=summarize(m,self.r['vendors'],w,self.defaults)
        self.assertEqual(s.index[0],'Northstar');self.assertEqual(lead,'Apex')
        s,n,lead=summarize(m,self.r['vendors'],{k:0 for k in w},self.defaults);self.assertAlmostEqual(n.sum(),1);self.assertAlmostEqual(n['compliance'],.25)
    def test_stress_and_conservation(self):
        for mix,volume,staff,profile,horizon,sla in [('Complex',40000,70,'Seasonal',12,2),('Simple',1000,130,'Flat',3,7),('Balanced',22500,110,'Seasonal',6,5)]:
            m=scenario(mix,volume,staff,profile,horizon,sla);s,_,_=summarize(m,self.r['vendors'],self.defaults,self.defaults)
            self.assertTrue((s.received-s.resolved==s.backlog).all());self.assertTrue((s.fixed_spend+s.variable_spend==s.spend).all());self.assertTrue(s.score.between(0,100).all())

if __name__=='__main__':unittest.main()
