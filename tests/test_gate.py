import unittest
import gate


class GateTests(unittest.TestCase):
    def results(self,cost,delta):
        return {(str(task),str(i)):{'hybrid':(95+delta,cost,1),'opus':(95,1,1)}
                for task in range(30) for i in range(3)}

    def test_thresholds(self):
        for cost,delta,critical,expected in [(.49,-3,False,True),(.50,0,False,False),
                                             (.4,-4,False,False),(.3,1,True,False)]:
            report = gate.screen(self.results(cost,delta),critical)
            self.assertEqual(report['passes_numeric_gates'],expected)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            gate.screen({},False)

    def test_exact_half_is_not_a_pass(self):
        import compare
        paired = {1:{'opus':(100,.07,1),'hybrid':(100,.01,1)},
                  2:{'opus':(100,.07,1),'hybrid':(100,.06,1)}}
        self.assertFalse(compare.report(paired)['below_half'])
