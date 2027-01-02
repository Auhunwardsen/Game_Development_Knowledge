"""The terms list reaches every task through the briefing, and only the part that fits."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'harness'))
import context,game_terms

class TermsFinder(unittest.TestCase):
 def test_finds_the_right_row(self):
  for said,term in (('sunset light','Directional Light'),('a campfire at night','Emissive Lighting'),('wet street in the rain','Wetness'),('make the sword hit feel heavy','Hit Stop'),
                    ('the game runs slow in the forest','Frame Budget'),('realistic hair on the archer','Hair / Groom'),('a stone that cracks and breaks','Destruction'),('her shirt clips and droops','Cloth')):
   with self.subTest(said):self.assertTrue(any(term.lower() in r['terms'].lower() for r in game_terms.find(said)),[r['called'] for r in game_terms.find(said)])
 def test_stays_silent_when_nothing_fits(self):
  for said in ('update the readme','write the multiplayer netcode',''):
   with self.subTest(said):self.assertEqual(game_terms.lines(said),[])
 def test_every_row_is_read_and_has_a_check(self):
  rows=game_terms.rows();self.assertGreater(len(rows),90);self.assertEqual([r['terms'] for r in rows if not r['fault'] or not r['check']],[])
 def test_briefing_shows_a_few_short_lines(self):
  text=context.pack('sunset light in the forest',8);self.assertIn('Game dev terms',text);self.assertIn('Time-of-Day',text);self.assertLess(len('\n'.join(game_terms.lines('sunset light in the forest'))),800)
 def test_rule_is_in_the_shared_instructions(self):
  self.assertIn('harness/game_terms.py',(ROOT/'AGENTS.md').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main()
