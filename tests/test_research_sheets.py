import contextlib,copy,io,json,pathlib,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'harness')]
import context,research_sheet as R


class ResearchSheets(unittest.TestCase):
    def setUp(self):self.sheet=R.saved()['hand']

    def test_every_saved_sheet_is_complete(self):
        self.assertGreaterEqual(len(R.saved()),6)
        for name,sheet in R.saved().items():
            self.assertEqual(R.problems(sheet),[],name)
            self.assertEqual(sheet['results'],{},name+': results belong to one asset, not to the saved sheet')

    def test_a_gap_stops_the_build(self):
        def broken(change):
            s=copy.deepcopy(self.sheet);change(s);return ' '.join(R.problems(s))
        self.assertIn('no "trouble" source',broken(lambda s:s['sources'].pop()))
        self.assertIn('no "motion" source',broken(lambda s:s['sources'].pop(1)))
        self.assertNotIn('motion',broken(lambda s:(s['sources'].pop(1),s.update(moves=False))))
        self.assertIn('needs a check',broken(lambda s:s['facts'][0].update(check='looks good')))
        self.assertIn('source is not in the list',broken(lambda s:s['faults'][0].update(source='memory')))
        self.assertIn('what you took',broken(lambda s:s['sources'][0].update(took='')))
        self.assertIn('unknown:',broken(lambda s:s.update(unknown=[])))
        self.assertIn('at least 3',broken(lambda s:s.update(faults=[])))

    def test_nothing_is_shown_before_every_check_has_a_result(self):
        names=R.checks(self.sheet);self.assertEqual(len(R.problems(self.sheet,True)),len(names))
        good={n:dict(verdict='pass',evidence='measured .64 on frame 0') for n in names}
        self.assertEqual(R.problems(dict(self.sheet,results=good),True),[])
        self.assertIn('FAILED',' '.join(R.problems(dict(self.sheet,results=good|{'facts/3':dict(verdict='fail',evidence='wrist .78 of the palm')}),True)))
        self.assertIn('needs evidence',' '.join(R.problems(dict(self.sheet,results=good|{'facts/3':dict(verdict='pass',evidence='ok')}),True)))

    def test_plain_words_find_the_sheet(self):
        for ask,name in {'a girl in a long skirt swings a sword':'long-skirt','her palm is too long':'hand','bronze bell hit sound':'impact-sound',
                         'the thumb bends wrong':'hand','a sweatshirt for the man':'t-shirt','knight holding a shield':'sword-and-shield','he throws a punch':'body-action'}.items():
            self.assertEqual(R.find(ask)[0],name,ask)
        self.assertEqual(R.find('a menu for the inventory'),[])
        self.assertIn('research/sheets/{long-skirt}.json',context.pack('a long skirt',n=1,refs=0))

    def test_faults_the_user_had_to_find_are_covered(self):
        said={'hand':('bump','too long','thumb'),'t-shirt':('air bubble','clearance'),'body-action':('weightless','blend'),'impact-sound':('pitch',)}
        for name,faults in said.items():
            text=json.dumps(R.saved()[name]['faults'])
            for fault in faults:self.assertIn(fault,text,name)

    def test_new_sheet_starts_failing_and_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
            f=pathlib.Path(d)/'car.json';self.assertEqual(R.main(['new','car',str(f),'--request','a car']),0)
            self.assertEqual(R.main(['check',str(f)]),1);self.assertEqual(R.main(['new','car',str(f)]),1)

    def test_rule_is_where_agents_look(self):
        for p in ('AGENTS.md','agents/ROUTING.md','docs/INDEX.md'):self.assertIn('skills/research-first/SKILL.md',(ROOT/p).read_text(encoding='utf-8'),p)
        self.assertLessEqual(len((ROOT/'skills/research-first/SKILL.md').read_text(encoding='utf-8').split()),330)


if __name__=='__main__':unittest.main()
