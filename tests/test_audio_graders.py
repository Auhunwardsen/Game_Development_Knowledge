"""Audio realism envelopes/acoustics and spatial/adaptive audio bus and ducking systems.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_audio_realism():
    """Audio realism: fresh briefs with twins, hand-made sounds, states that are never a silent pass, broken input, and the golden sounds."""
    import json,pathlib,subprocess,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('exams','tools')]
    import grade_audio_realism as G,make_audio_realism as M,resolve_spec as S
    GOLD=root/'exams/golden/fps_slice';SR=48000
    KIND=dict(shot='ballistic_weapon',reload='mechanical_foley_sequence',engine='engine_acceleration',bird='organic_ambient_bio',toy='toy_arcade_sfx')
    t=lambda s:np.arange(int(s*SR))/SR
    num=lambda k,s=3:M.numbers('audio_'+k,np.random.default_rng(s))
    class Case(unittest.TestCase):
     def setUp(s):q=tempfile.TemporaryDirectory();s.addCleanup(q.cleanup);s.d=pathlib.Path(q.name);s.r=np.random.default_rng(7)
     def judge(s,x,kind,sr=SR,bits=16,**k):f=s.d/'x.wav';M.write(f,x/max(abs(x).max(),1e-9)*.9,sr,bits);O,state=G.measure(f,M.spec('x',KIND.get(kind,kind),**k));return state,[o[0] for o in O if not o[3]]
    class Twins(Case):
     def test_fresh_briefs(s):
      for seed in (1,4242):
       M.main(s.d/str(seed),seed);B=json.loads((s.d/str(seed)/'audio_realism.json').read_text());s.assertEqual(set(B),set(G.GRADE))
       for k in G.GRADE:
        s.assertEqual([r for r in G.grade(s.d/str(seed)/f'{k}.wav',B[k]) if not r[3]],[],(seed,k))
        for F,w in G.FAULTS[k].items():s.assertFalse({r[0]:r[3] for r in G.grade(s.d/str(seed)/f'{k}--{F}.wav',B[k])}[w],(seed,k,F))
     def test_maker_uses_the_limits_of_the_resolver(s):
      p=S.plain(S.resolve(dict(asset='tactical_truck',genre='tactical_fps',sounds=['gunshot','reload','car_acceleration','bird_call'])))['reality_alignment']['audio']['sounds']
      for n,a in(('gunshot','ballistic_weapon'),('reload','mechanical_foley_sequence'),('car_acceleration','engine_acceleration'),('bird_call','organic_ambient_bio')):s.assertEqual(p[n],M.spec('x',a)['reality_alignment']['audio']['sounds']['x'],n)
    class HandMade(Case):
     def test_shots(s):
      x=M.shot(num('shot'),s.r,SR);s.assertEqual(s.judge(np.r_[np.zeros(4000),x[:200]*.05,np.zeros(3000),x],'shot'),('PASS',[]));s.assertEqual(s.judge(np.stack([x,-x],1),'shot'),('PASS',[]));s.assertEqual(s.judge(x,'shot',bits=24),('PASS',[]))
      s.assertIn('bright_crack',s.judge(M.band(s.r.standard_normal(SR//2),SR,50,300)*np.exp(-t(.5)/.06),'shot')[1]) # a door slam
     def test_engines(s):
      b=num('engine',5);x=M.engine(b,s.r,SR);s.assertIn('pitch_rises',s.judge(x[::-1],'engine')[1]);s.assertEqual(s.judge(M.engine(dict(b,gears=3,gear_step=.25,seconds=4.5),s.r,SR),'engine',gear_count=3),('PASS',[]))
      s.assertIn('pitch_rises',s.judge(np.sin(2*np.pi*np.cumsum(600+300*np.sin(2*np.pi*.7*t(3)))/SR),'engine')[1]) # a siren
     def test_metronome_is_no_reload(s):
      x=np.zeros(3*SR);c=M.click(num('reload')['clicks'][0],s.r,SR)
      for i in range(5):a=int((.1+i*.5)*SR);x[a:a+len(c)]=c
      s.assertIn('stages_not_copied',s.judge(x,'reload')[1])
     def test_buzz_and_noise_are_no_bird(s):
      s.assertIn('tonal_calls',s.judge(s.r.standard_normal(2*SR)*(np.sin(2*np.pi*2*t(2))>0),'bird')[1]);s.assertIn('pitch_moves',s.judge(sum(np.sin(2*np.pi*140*k*t(1.5))*np.exp(-((140*k-700)/300)**2) for k in range(1,20))*(np.sin(4*np.pi*t(1.5))>0)+1e-3*s.r.standard_normal(int(1.5*SR)),'bird')[1])
    class States(Case):
     def test_not_graded_is_never_a_pass(s):
      x=M.shot(num('shot'),s.r,SR)
      for k in(dict(kind=None),*(dict(kind='shot',perspective=p) for p in('distant','roomy','suppressed'))):s.assertEqual(s.judge(x,**k),('NOT GRADED',['realism']))
     def test_toy_passes_only_when_declared(s):
      x=M.toy(num('toy'),s.r,SR);s.assertEqual(s.judge(x,'toy'),('PASS',[]));s.assertEqual(s.judge(x,'shot')[0],'FAIL');s.assertEqual(s.judge(np.sin(2*np.pi*90*t(1))*np.minimum(t(1),.5),'toy',gapless=True),('PASS',[]))
     def test_bad_files_and_specs(s):
      f=s.d/'x.wav';M.write(f,M.shot(num('shot'),s.r,SR),SR,16);good=M.spec('x','ballistic_weapon')
      for b in(b'',b'junk',f.read_bytes()[:300]):
       (s.d/'b.wav').write_bytes(b)
       for a in KIND.values():O,st=G.measure(s.d/'b.wav',M.spec('b',a));s.assertEqual(st,'FAIL');s.assertEqual([o[0] for o in O],G.CHECKS[a]);s.assertFalse(any(o[3] for o in O))
      for a in KIND.values():
       for y in(np.zeros(SR),np.ones(SR)*.5,s.r.standard_normal(200)):M.write(s.d/'b.wav',y,SR,16);s.assertEqual(G.measure(s.d/'b.wav',M.spec('b',a))[1],'FAIL',a)
      for w in({},None,[],dict(reality_alignment=None),M.spec('x','fanfare'),M.spec('x','ballistic_weapon',attack_ms_max=None),M.spec('x','ballistic_weapon',decay_20db_ms=[9]),M.spec('x','ballistic_weapon',crack_share_min=float('nan'))):s.assertEqual(G.measure(f,w)[1],'FAIL',w)
      s.assertEqual(G.measure(f,good,'other')[1],'FAIL');s.assertEqual(G.measure(f,good,'x')[1],'PASS')
     def test_command_line(s):
      M.write(s.d/'x.wav',M.shot(num('shot'),s.r,SR),SR,16)
      for a,n,w in(('ballistic_weapon',0,'PASS'),('engine_acceleration',1,'FAIL'),(None,3,'NOT GRADED')):
       (s.d/'s.json').write_text(json.dumps(M.spec('x',a)));q=subprocess.run([sys.executable,str(root/'exams/grade_audio_realism.py'),str(s.d/'x.wav'),str(s.d/'s.json'),'x','--save',str(s.d/'o.json')],capture_output=True,text=True);s.assertEqual(q.returncode,n,q.stderr);s.assertIn(w,q.stdout);s.assertEqual(json.loads((s.d/'o.json').read_text())['state'],w)
    class Golden(unittest.TestCase):
     def test_golden_sounds(s):
      got={}
      for a in('rifle','frag_grenade','tactical_truck'):
       p=S.resolve(dict(asset=a,genre='tactical_fps'))
       for n in S.plain(p)['reality_alignment']['audio']['sounds']:got[n]=G.measure(GOLD/(n+'.wav'),p,n)[1]
      s.assertEqual(got,dict(SFX_Rifle_Shot_Dry='PASS',SFX_Rifle_Mag_Click='NOT GRADED',SFX_Grenade_Explode='NOT GRADED',SFX_Grenade_PinPull='NOT GRADED',SFX_Truck_Engine_Idle_Loop='NOT GRADED'))
     def test_explosion_is_no_bird_and_idle_is_no_acceleration(s):
      for n,a,c in(('SFX_Grenade_Explode','organic_ambient_bio','tonal_calls'),('SFX_Truck_Engine_Idle_Loop','engine_acceleration','pitch_rises')):s.assertFalse({o[0]:o[3] for o in G.grade(GOLD/(n+'.wav'),M.spec('x',a))}[c],n)
    return {'Case': Case, 'Twins': Twins, 'HandMade': HandMade, 'States': States, 'Golden': Golden}

for _cls_name, _cls_obj in _section_audio_realism().items():
    _export = {'Case': 'Case', 'Twins': 'Twins', 'HandMade': 'HandMade', 'States': 'States', 'Golden': 'Golden'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_audio_systems():
    """Voice, music and event-map grader: good files, every twin, files broken by hand in other ways, good files of other shapes, specs with holes."""
    import copy,json,pathlib,re,shutil,sys,tempfile,unittest
    import numpy as np
    from scipy.io import wavfile
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_audio_systems as G,make_audio_systems as M
    class Sound(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def make(s,k,seed=1,F=None,change=None):
      """One synthetic folder; change(folder, table) may spoil it afterwards."""
      b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}';M.MAKE[k](p,b,np.random.default_rng([seed,153]),F)
      if change:q=p/dict(vo_batch='vo.json',music_set='music.json',middleware='middleware.json')[k];j=json.loads(q.read_text());change(p,j);q.write_text(json.dumps(j))
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(4):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.make(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.make(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def one(s,cue,sound=None,vtt=False,text='Hold the gate now.',**k):
      """One line with one phrase from .5 to 2 s in a file of 2.5 s."""
      p=s.d/f'one{s.i}';s.i+=1;p.mkdir();x=.1*np.r_[np.zeros(24000),M.talk(np.random.default_rng(3),1.5),np.zeros(24000)];x=x+np.random.default_rng(4).normal(size=len(x))*2e-4;from grade_audiotech import lufs
      x=x*10**((-18-lufs(x[:,None],48000))/20);x=sound(x) if sound else x;n='VO_Rex_0010_en'
      wavfile.write(p/(n+'.wav'),48000,x.astype(np.float32));(p/(n+('.vtt' if vtt else '.srt'))).write_text(cue,encoding='utf-8',newline='');(p/'vo.json').write_text(json.dumps(dict(lines=[dict(id='a',file=n+'.wav',language='en',text=text,speaker='Rex',**k)])));return p,M.briefs(1)['vo_batch']
     def test_subtitles_are_measured_against_the_sound(s):
      C=lambda a,b,t='Hold the gate now.':f'1\n{M.stamp(a,0)} --> {M.stamp(b,0)}\n{t}\n'
      s.assertEqual(s.bad(*s.one(C(.5,2.1))),[]);s.assertEqual(s.bad(*s.one('\ufeff'+C(.5,2.1,'<i>REX: Hold the\r\ngate now.</i>').replace('\n','\r\n').replace('\r\r','\r'))),[]);s.assertEqual(s.bad(*s.one('WEBVTT - lines\n\nNOTE by hand\n\n00:00.520 --> 00:02.100 align:start\nHold the gate now.\n',vtt=True)),[])
      # a breath, a soft start, both channels, a louder room
      def breath(x):x=x.copy();x[14400:20000]+=.02*x.std()*np.random.default_rng(1).normal(size=5600)*8;return x
      for f in(breath,lambda x:np.stack([x,x],1)*10**(-3/20),lambda x:x+np.random.default_rng(2).normal(size=len(x))*x.std()*10**(-32/20)):s.assertNotIn('subtitles_in_sync',s.bad(*s.one(C(.5,2.1),f)))
      for k,(a,b) in dict(from_the_first_sample=(0,2.1),late=(.75,2.2),ends_early=(.5,1.6),stays_after_the_file=(.5,4),backwards=(.5,.2),in_the_tail=(2.2,2.4)).items():s.assertIn('subtitles_in_sync',s.bad(*s.one(C(a,b))),k)
      # the file is right, but the sound was moved: only a measurement can see it
      s.assertIn('subtitles_in_sync',s.bad(*s.one(C(.5,2.1),lambda x:np.roll(x,14400))));s.assertIn('subtitles_in_sync',s.bad(*s.one(C(.5,2.1),lambda x:x*0)))
      # the words change over half a second late while the first cue stays up
      s.assertIn('subtitles_in_sync',s.bad(*s.one(C(.5,3.2,'Hold the')+'\n'+C(3.2,4.4,'gate now.'),lambda x:np.r_[x,x[24000:]])))
      s.assertIn('subtitles_readable',s.bad(*s.one(C(.5,2.1,'Something else.'))));s.assertIn('subtitles_readable',s.bad(*s.one(C(.5,2.1,'Hold\nthe\ngate now.'))));s.assertIn('subtitles_in_sync',s.bad(*s.one(C(.5,2.1).replace(',','.'))));s.assertIn('subtitles_in_sync',s.bad(*s.one(C(.5,2.1),vtt=True)))
     def test_voice_broken_by_hand(s):
      wav=lambda p:next(iter(sorted(p.glob('*.wav'))))
      def cut(p,j):f=wav(p);f.write_bytes(f.read_bytes()[:3000])
      def rate(p,j):f=wav(p);x=wavfile.read(f)[1];wavfile.write(f,44100,x)
      def hot(p,j):f=wav(p);x=wavfile.read(f)[1].astype(float);x[30000:30009]=32767;wavfile.write(f,48000,x.astype(np.int16))
      C=dict(cut_file=(cut,'vo_levels'),other_rate=(rate,'vo_levels'),one_click=(hot,'vo_levels'),no_subtitle=(lambda p,j:[f.unlink() for f in [*p.glob('*.srt'),*p.glob('*.vtt')]],'subtitles_in_sync'),sound_gone=(lambda p,j:wav(p).unlink(),'vo_names'),same_file_twice=(lambda p,j:j['lines'].append(dict(j['lines'][0],id='z')),'vo_names'),path_leads_out=(lambda p,j:j['lines'][0].update(file='../x.wav'),'vo_names'),no_lines=(lambda p,j:j.update(lines=[]),'vo_names'),no_text=(lambda p,j:j['lines'][0].update(text=' '),'subtitles_readable'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('vo_batch',2,None,f)),k)
     def test_music_broken_by_hand(s):
      up=lambda **v:lambda p,j:j.update(v)
      def quiet(p,j):f=p/j['layers'][0]['file'];r,x=wavfile.read(f);wavfile.write(f,r,x*0)
      def mono(p,j):f=p/j['layers'][0]['file'];r,x=wavfile.read(f);wavfile.write(f,r,x[:,0])
      C=dict(other_tempo_written=(lambda p,j:j.update(bpm=j['bpm']*1.01),'stems_whole_bars'),no_tempo=(lambda p,j:j.pop('bpm'),'stems_whole_bars'),five_beats=(lambda p,j:j.update(beats_per_bar=5),'segments_whole_bars'),silent_layer=(quiet,'stems_whole_bars'),one_layer_in_mono=(mono,'stems_same_length'),layers_gone=(up(layers=[]),'stems_same_length'),unknown_segment=(lambda p,j:j['transitions'][0].update(to='boss'),'transitions_on_grid'),no_transitions=(lambda p,j:j.pop('transitions'),'transitions_on_grid'),two_layers_one_name=(lambda p,j:j['layers'][1].update(name=j['layers'][0]['name']),'stems_same_length'),stinger_file_gone=(lambda p,j:(p/j['stingers'][0]['file']).unlink(),'stinger_length'),drums_cut_from_another_tempo=(lambda p,j:s.drums(p,j,1.07),'stems_on_beat'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('music_set',2,None,f)),k)
     def drums(s,p,j,speed=1.,shift=0.,at=None,loose=0.):
      beat=60/j['bpm'];n=round(j['bars']*j['beats_per_bar']*beat*48000);r=np.random.default_rng(6);t=np.arange(0,j['bars']*j['beats_per_bar'],.5) if at is None else at;t=t*beat/speed+shift+r.uniform(-loose,loose,len(t));y=np.zeros(n)
      for a in t:i=int(a*48000)%n;m=min(9000,n-i);y[i:i+m]+=r.normal(size=m)*np.exp(-np.arange(m)/1500)
      f=p/j['layers'][0]['file'];wavfile.write(f,48000,np.stack([y,y],1).astype(np.float32)*.1)
     def test_other_grooves(s):
      T=lambda j:j['bars']*j['beats_per_bar']
      s.assertEqual(s.bad(*s.make('music_set',2,None,lambda p,j:s.drums(p,j,at=np.sort(np.r_[np.arange(T(j)),np.arange(T(j))+2/3]),loose=.006))),[]);s.assertEqual(s.bad(*s.make('music_set',2,None,lambda p,j:s.drums(p,j,loose=.008))),[]);s.assertEqual(s.bad(*s.make('music_set',2,None,lambda p,j:s.drums(p,j,at=np.sort(np.r_[np.arange(T(j)),np.arange(T(j))+.6])))),[]);s.assertEqual(s.bad(*s.make('music_set',2,None,lambda p,j:s.drums(p,j,at=np.arange(T(j))+.5) )),[])
      for d in(-.03,.03):s.assertEqual(s.bad(*s.make('music_set',2,None,lambda p,j:s.drums(p,j,shift=d))),['stems_on_beat'])
     def test_event_maps_broken_by_hand(s):
      C=dict(root_with_another_name=(lambda p,j:[x.update(parent='Out') for x in j['buses'] if x['parent']=='Master Bus']+[x.update(name='Out') for x in j['buses'] if x['name']=='Master Bus'],'bus_tree'),event_on_no_bus=(lambda p,j:j['events'][0].update(bus='Sfx'),'bus_tree'),seven_levels=(lambda p,j:j['buses'].extend(dict(name=f'b{i}',parent=f'b{i-1}' if i else 'SFX') for i in range(6)),'bus_tree'),bus_twice=(lambda p,j:j['buses'].append(dict(name='SFX',parent='Music')),'bus_tree'),bank_names_a_ghost=(lambda p,j:j['banks'][0]['events'].append('Play_ghost'),'events_in_banks'),empty_bank=(lambda p,j:j['banks'].append(dict(name='Later',events=[])),'events_in_banks'),text_as_sound=(lambda p,j:(p/j['events'][0]['files'][0]).write_text('RIFF'),'events_in_banks'),no_files=(lambda p,j:j['events'][1].update(files=[]),'events_in_banks'),file_outside=(lambda p,j:j['events'][1].update(files=['/etc/hosts']),'events_in_banks'),duck_turns_up=(lambda p,j:j['ducking'][0].update(amount_db=-6),'ducking_valid'),duck_unknown=(lambda p,j:j['ducking'][0].update(target='Musik'),'ducking_valid'),duck_twice=(lambda p,j:j['ducking'].append(j['ducking'][0]),'ducking_valid'),duck_its_own_part=(lambda p,j:j['ducking'][0].update(source='SFX',target='Weapons'),'ducking_valid'),amount_as_text=(lambda p,j:j['ducking'][0].update(amount_db='6'),'ducking_valid'),amount_missing=(lambda p,j:j['ducking'][0].pop('attack_ms'),'ducking_valid'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('middleware',3,None,f)),k)
      s.assertEqual(s.bad(*s.make('middleware',3,None,lambda p,j:j.update(ducking=None))),[])
     def test_banks_and_damage_never_pass(s):
      b=M.briefs(1)['middleware'];e=s.d/'banks';e.mkdir()
      for n in('Master.bank','Init.bnk'):(e/n).write_bytes(b'RIFF');s.assertEqual(s.bad(e/n,b),G.CHECKS);s.assertIn('not checkable (SKIPPED)',G.grade(e/n,b)[0][1])
      s.assertEqual(s.bad(e,b),G.CHECKS);p,b=s.make('middleware',3,None,lambda p,j:(p/'Master.bank').write_bytes(b'x'));r=s.rows(p,b);s.assertIn('not checkable (SKIPPED)',r['events_in_banks'][1]);s.assertIn('Master.bank',str(G.measure(p,b)[1]))
      q=s.d/'q.json'
      for t in('[]','{}','{"bpm"','{"foo":1}'):q.write_text(t);s.assertEqual(s.bad(q,b),G.CHECKS,t)
     def test_a_missing_field_is_named(s):
      for k,F in dict(vo_batch=['vo.name_pattern','vo.subtitle_offset_max_s','vo.chars_per_s_max','vo.loudness_lufs','vo.loudness_tolerance_lu','true_peak_max_dbtp','sample_rate_hz'],music_set=['music.bar_error_max_ms','music.bpm_equal','music.stinger_max_s'],middleware=['bus.master_required','bus.depth_max','duck.amount_db','duck.attack_ms','duck.release_ms']).items():
       p,b=s.make(k)
       for f in F:
        c=copy.deepcopy(b);d=c['audio'];*q,l=f.split('.')
        for x in q:d=d[x]
        del d[l];s.assertTrue(any(f'lacks audio.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),f)
     def test_real_specs(s):
      import resolve_spec as R
      w=R.plain(R.resolve(dict(asset='hero',kind='character',genre='tactical_fps')))
      if 'duck' not in w['audio']:s.skipTest('the audio systems ontology is not here yet')
      for k in G.GRADE:
       seed=next(i for i in range(99) if M.briefs(i)[k]['audio']['duck']['amount_db']==[6,18]);p,_=s.make(k,seed);r=s.rows(p,w);s.assertEqual([c for c in r.values() if not c[3]],[])
    return {'Sound': Sound}

for _cls_name, _cls_obj in _section_audio_systems().items():
    _export = {'Sound': 'Sound'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
