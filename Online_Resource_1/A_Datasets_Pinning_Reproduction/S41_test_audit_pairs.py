import unittest,tempfile,csv,pathlib
from audit_pairs import compare,read_rows

def fixture():
 out=[]
 for c in ['a','b']:
  for p in ['P','Q']:
   for v in ['baseline','alternative']:
    # aggregate tie in both variants, individual ranks swap
    x=1 if ((p=='P')==(c=='a'))==(v=='baseline') else 2
    out.append(dict(case=c,root='target'+c,policy=p,variant=v,window='full',status='ok',rank=x,eligible=2,planned=4,actual=3))
 return out
class Tests(unittest.TestCase):
 def test_same_counts_changed_paired_ranks(self):
  q=compare(fixture(),'P','Q',['baseline','alternative'],'full');self.assertEqual(q['variants'][0]['A_minus_B_correct'],0);self.assertEqual(q['variants'][1]['A_minus_B_correct'],0);self.assertEqual(q['contrast_vs_reference'][0]['paired_case_outcomes_or_ranks_changed'],2);self.assertEqual(q['declared_decision'],'representation_sensitive')
 def test_missing_case(self):
  with self.assertRaises(AssertionError):compare(fixture()[:-1],'P','Q',['baseline','alternative'],'full')
 def test_label_mismatch(self):
  a=fixture();a[-1]['root']='wrong'
  with self.assertRaises(AssertionError):compare(a,'P','Q',['baseline','alternative'],'full')
 def test_actual_count_mismatch(self):
  a=fixture();a[-1]['actual']=2
  with self.assertRaises(AssertionError):compare(a,'P','Q',['baseline','alternative'],'full')
 def test_planned_count_mismatch(self):
  a=fixture();a[-1]['planned']=6
  with self.assertRaises(AssertionError):compare(a,'P','Q',['baseline','alternative'],'full')
 def test_absent_failure(self):
  a=fixture();a[0]['rank']=None;a[0]['status']='failed';q=compare(a,'P','Q',['baseline','alternative'],'full');self.assertEqual(q['variants'][0]['A_failed'],1);self.assertEqual(q['variants'][0]['A_absent'],1);self.assertEqual(q['variants'][0]['n'],2)
 def test_duplicate_file(self):
  a=fixture();a.append(a[0].copy())
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'r.csv'
   with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=a[0].keys());w.writeheader();w.writerows(a)
   with self.assertRaises(AssertionError):read_rows(p)
 def test_invalid_rank_file(self):
  a=fixture();a[0]['rank']=0
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'r.csv'
   with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=a[0].keys());w.writeheader();w.writerows(a)
   with self.assertRaises(ValueError):read_rows(p)
if __name__=='__main__':unittest.main()
