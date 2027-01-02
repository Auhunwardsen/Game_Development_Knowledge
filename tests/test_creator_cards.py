"""Creator Studio cards: short, listed, found by the context tool, and changed only with a recorded discovery."""
import json,pathlib,shutil,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'skills/creator-studio/scripts'),str(ROOT/'harness'),str(ROOT/'tools')]
import cards,context


class CreatorCards(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)/'creator-studio';shutil.copytree(cards.SKILL,self.root)
        self.card=self.root/'references/model.md'

    def test_cards_pass(self):
        self.assertEqual(cards.check(),[])

    def test_unrecorded_edit_fails(self):
        self.card.write_text(cards.text(self.card)+'One more tip.\n',encoding='utf-8')
        self.assertEqual(cards.check(self.root),['model: changed without a recorded discovery'])

    def test_windows_line_endings_are_not_a_change(self):
        self.card.write_bytes(cards.text(self.card).replace('\n','\r\n').encode('utf-8'))
        self.assertEqual(cards.check(self.root),[])

    def test_small_discovery_and_bloat_are_refused(self):
        self.card.write_text(cards.text(self.card)+'One more tip.\n',encoding='utf-8')
        for seen in ([],['archer'],['archer','Archer ']):
            with self.assertRaises(ValueError):cards.record(['model'],'rule','fault',seen,root=self.root)
        cards.record(['model'],'rule','fault',['archer','wolf'],root=self.root)
        self.assertEqual(cards.check(self.root),[])
        self.card.write_text(cards.text(self.card)+'word '*cards.LIMIT,encoding='utf-8')
        with self.assertRaises(ValueError):cards.record(['model'],'rule','fault',['archer','wolf'],root=self.root)

    def test_every_workspace_has_a_card(self):
        import build_creator_studio as studio
        index=cards.text(cards.SKILL/'SKILL.md').replace('Effects, Lighting,','Effects Composer, Lighting & Effects,')
        for _,spaces in studio.CATEGORIES:
            for label,_,_ in spaces:self.assertIn(label,index)

    def test_context_tool_hands_out_the_right_card(self):
        record=json.loads((ROOT/'training/suite/concepts.json').read_text(encoding='utf-8'))
        for skill in record:
            for card in context.basics(skill):self.assertTrue((cards.SKILL/'references'/f'{card}.md').is_file(),card)
        rigging='game-dev/rigging-and-animation/'
        self.assertEqual(context.basics(rigging+'skeletal-rigging/skin-weights'),['rig'])
        self.assertEqual(context.basics(rigging+'everyday-human-motion/reach'),['human-motion','animate'])
        self.assertEqual(context.basics(rigging+'nonhuman-movement/quadruped-gait'),['creatures','animate'])
        self.assertIn('weapons',context.basics(rigging+'fictional-game-combat-animation/windup-and-recovery'))
        self.assertEqual(context.basics('game-dev/npc-ai-and-behavior'),[])

    def test_named_things_bring_their_own_card_first(self):
        for card,asks in {'weapons':('two handed hammer slam','throws a spear','archer shoots an arrow','gun recoil','whips attack'),
                          'creatures':('wolf runs and pounces','stone golem stomps','dragon flaps its wings','giant robot walks','spider crawls'),
                          'abilities':('wizard casting a spell','hero transforms into a bear','shapeshifter attack','girl turns into a wolf'),
                          'loose-parts':('chain wrapped around an arm','long cape when running','braids swing'),
                          'camera':('camera for the boss fight','screen shake on hit'),
                          'body':('hand model','fingers join the palm badly','elbow bends wrong'),
                          'real-world':('glass bottle model','bronze bell sound','steel door texture'),
                          'human-motion':('old man sits down','woman waves')}.items():
            for q in asks:self.assertEqual(context.first_cards(q,[])[0],card,q)
        for q in ('sword swing sound','axe texture','man model'):self.assertEqual(context.first_cards(q,[]),[],q)

    def test_every_entry_point_names_the_cards(self):
        for p in ('AGENTS.md','README.md','agents/ROUTING.md','docs/INDEX.md','agents/specialists/technical-artist.md',*(f'agents/roles/{r}.md' for r in ('human-animation','game-specialist','asset-toolchain','qa-grader'))):
            self.assertIn('skills/creator-studio/SKILL.md',(ROOT/p).read_text(encoding='utf-8'),p)
        for p in sorted((ROOT/'skills').glob('*/SKILL.md')):
            if p.parent.name!='creator-studio':self.assertIn('creator-studio/SKILL.md',p.read_text(encoding='utf-8'),p)
        self.assertIn(f"{len(cards.cards(cards.SKILL))-1} one-page cards",(ROOT/'skills-combined/SKILL.md').read_text(encoding='utf-8'))


if __name__=='__main__':unittest.main()
