"""The terms list reaches every task through the briefing, and only the part that fits."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'harness'))
import context,game_terms
# Request, the rows it must bring (none: nothing may be shown), and rows that must stay away.
ASKED=(('Make it look better.',(),()),('Fix the streaming.',(),()),
 ('Textures go blurry for a second after teleporting.',('Texture Streaming',),('World Partition','Memory Streaming')),
 ('I fall through unloaded ground when I ride fast.',('World Partition',),('Texture Streaming',)),
 ('Memory streaming grows on each retry.',('Memory Streaming',),('Texture Streaming',)),
 ('Muffle voices behind walls using occlusion.',('Occlusion / Obstruction',),('Ambient Occlusion','Occlusion Culling')),
 ('Add ambient occlusion under the collar.',('Ambient Occlusion',),('Obstruction','Cloth Simulation')),
 ('Use occlusion culling for hidden rooms.',('Occlusion Culling',),('Ambient Occlusion','Reverb')),
 ('The first fireball freezes the game, then never again.',('PSO Precaching',),('Fire Simulation','Hit Stop')),
 ('Fix clipping skirt on the archer.',None,('Fluid Simulation','Audio')),
 ('Feet hover over stairs. Fix foot IK.',('Foot IK',),('Contact Shadows','Root Motion')),
 ("The torch glows but lights nothing. Don't add bloom.",('Emissive Lighting',),('Bloom',)),
 ('Put a clear coat on the car paint.',('Clear Coat',),('Cloth','Skeletal Animation')),
 ('Footsteps sound the same twice in a row.',('Footstep',),('Foot IK','Foot Placement')),
 ('Keep sparks moving during hit stop and remove motion blur.',('Hit Stop','Motion Blur'),('Screen Shake','Root Motion')),
 ('a campfire at night',('Emissive Lighting',),()),('make the sword hit feel heavy',('Hit Stop',),()),('her shirt clips and droops',('Cloth',),('Fluid Simulation',)),
 ('sunset light in the forest',('Time-of-Day',),()),('realistic hair on the archer',('Hair / Groom',),()),('snow on the roof',('Snow Accumulation',),()),
 ('update the readme',(),()),('write the multiplayer netcode',(),()),('design a health bar',(),()),('rename the folder',(),()),('',(),()))

class TermsFinder(unittest.TestCase):
 def test_brings_the_right_rows_and_no_others(self):
  for said,want,never in ASKED:
   found=game_terms.find(said);text=' ; '.join(r['terms'] for r in found)
   with self.subTest(said):
    if want==():self.assertEqual(text,'')
    for term in want or ():self.assertIn(term,text)
    for term in never:self.assertNotIn(term,text)
    self.assertLessEqual(len(found),3)
 def test_a_verified_concept_replaces_its_term(self):
  self.assertTrue(game_terms.lines('Feet hover over stairs. Fix foot IK.'));self.assertEqual(game_terms.lines('Feet hover over stairs. Fix foot IK.',covered=['Foot IK']),[])
 def test_every_row_is_read_and_has_a_check(self):
  rows=game_terms.rows();self.assertGreater(len(rows),90);self.assertEqual([r['terms'] for r in rows if not r['fault'] or not r['check']],[])
 def test_briefing_shows_a_few_short_lines(self):
  text=context.pack('sunset light in the forest',8);self.assertIn('## Game dev terms',text);self.assertIn('Time-of-Day',text);self.assertLess(len('\n'.join(game_terms.lines('sunset light in the forest'))),650)
 def test_rule_is_in_the_shared_instructions(self):
  self.assertIn('harness/game_terms.py',(ROOT/'AGENTS.md').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main()
