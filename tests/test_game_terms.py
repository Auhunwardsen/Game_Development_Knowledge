"""Game terms: every row is complete, every Studio answer is a known word, and the numbers in the gap list match the sheets."""
import collections,pathlib,re,unittest
D=pathlib.Path(__file__).resolve().parents[1]/'docs/terms'
SHEETS=('light','surfaces','world','picture','motion','speed')

def read(text):
 """{term: Studio word} for one sheet. Raises on an incomplete row or an unknown word."""
 out={}
 for l in text.splitlines():
  c=[x.strip() for x in l.strip().strip('|').split(' | ')]
  if not l.startswith('| ') or c[0]=='Terms':continue
  word=re.match(r'(yes|part|no|engine)\b',c[-1])
  if len(c)!=4 or not all(c) or not word:raise ValueError('bad row: '+l[:80])
  if 'Check:' not in c[2]:raise ValueError('no check: '+l[:80])
  for t in c[0].split('; '):out[t]=word[1]
 return out

class Terms(unittest.TestCase):
 def test_rows_and_counts(self):
  all_={};[all_.update(read((D/f'{s}.md').read_text(encoding='utf-8'))) for s in SHEETS]
  n=collections.Counter(all_.values());gaps=(D/'studio-gaps.md').read_text(encoding='utf-8')
  self.assertEqual(len(all_),344) # the user's list has 345 lines; Cloud Shadows is there twice
  for word in ('no','part','engine'):self.assertIn(f'{n[word]} {"terms " if word!="part" else ""}marked `{word}`',gaps)
 def test_broken_rows_are_caught(self):
  for bad in ('| Fog | use | Check: x |','| Fog | use | Check: x | maybe |','| Fog | use | looks bad | no |','| Fog | use | bad above 3 m | no |'):
   with self.assertRaises(ValueError):read(bad)
 def test_sheets_stay_small_and_linked(self):
  readme=(D/'README.md').read_text(encoding='utf-8')
  for s in (*SHEETS,'studio-gaps'):
   self.assertIn(f'({s}.md)',readme);self.assertLess((D/f'{s}.md').stat().st_size,10000)
  for p in D.glob('*.md'):
   for link in re.findall(r'\]\((?!http)([^)#]+)',p.read_text(encoding='utf-8')):self.assertTrue((p.parent/link).exists(),f'{p.name}: {link}')
if __name__=='__main__':unittest.main()
