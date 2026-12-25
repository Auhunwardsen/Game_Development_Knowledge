extends SceneTree
# Runtime exam: load the finished files in a real engine and see whether they work in play. Every check also runs a broken twin that must fail.
# Usage: godot --headless --path lab/godot --fixed-fps 60 -s ABS_PATH/exams/runtime.gd -- SET_DIR OUT.json
var dir:String;var out:={}
func _init():run.call_deferred()
func put(n:String,limit:String,good:Array,bad:Array):out[n]={"value":good[0],"limit":limit,"passed":good[1],"broken_value":bad[0],"broken_caught":not bad[1]}
func frames(n:int):
	for i in n:await physics_frame
func glb(f:String)->Node3D:
	var d:=GLTFDocument.new();var s:=GLTFState.new()
	if d.append_from_file(dir+"/"+f,s)!=OK:return null
	var n:Node3D=d.generate_scene(s);root.add_child(n);return n
func find(n:Node,t:String)->Node3D:
	for c in n.find_children("*","Node3D",true,false):
		if String(c.name)==t:return c
	return null
func ray(a:Vector3,b:Vector3)->Dictionary:return root.world_3d.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a,b))
func cleanup(free_it:bool)->Array:
	var h:=Node3D.new();root.add_child(h)
	for i in 40:
		var p:=CPUParticles3D.new();p.one_shot=true;p.lifetime=.3;p.amount=8;p.mesh=BoxMesh.new();h.add_child(p);p.emitting=true
		if free_it:p.finished.connect(p.queue_free)
		await process_frame
	await create_timer(2.).timeout;var n:=h.get_child_count();h.free();return [n,n==0]
var fired:=0.;var mark:Node3D
func fire():fired=mark.position.x
func sync(by_event:bool)->Array:
	var worst:=0.
	for sp in [.5,1.,2.]:
		mark=Node3D.new();mark.name="Mark";var h:=Node3D.new();root.add_child(h);h.add_child(mark);var ap:=AnimationPlayer.new();h.add_child(ap);var a:=Animation.new();a.length=1.;var t:=a.add_track(Animation.TYPE_VALUE);a.track_set_path(t,"Mark:position:x");a.track_insert_key(t,0.,0.);a.track_insert_key(t,1.,1.)
		if by_event:
			var e:=Hook.new();e.name="Hook";e.exam=self;h.add_child(e);var m:=a.add_track(Animation.TYPE_METHOD);a.track_set_path(m,"Hook");a.track_insert_key(m,.4,{"method":"go","args":[]})
		var l:=AnimationLibrary.new();l.add_animation("hit",a);ap.add_animation_library("",l);fired=-1.;ap.play("hit",-1,sp)
		if not by_event:create_timer(.4).timeout.connect(fire)
		await create_timer(2.3).timeout;worst=maxf(worst,absf(fired-.4));h.free()
	return [worst,worst<.05]
class Hook extends Node:
	var exam
	func go():exam.fire()
func door(f:String,b:Dictionary)->Array:
	# a 0.3 m wide player probe must be stopped by the closed door and pass when it is open
	var s:=glb(f);var d:=find(s,"Door");var body:=AnimatableBody3D.new();body.sync_to_physics=false;var cs:=CollisionShape3D.new();var src:MeshInstance3D
	for c in d.find_children("*colonly*","",true,false):
		if c is MeshInstance3D:src=c
	cs.shape=src.mesh.create_convex_shape();body.add_child(cs);d.add_child(body);await frames(3)
	var hits:=[0,0]
	for k in 2:
		if k==1:d.rotate_y(-PI/2);await frames(3)
		for x in [.15,.3,.5,.7,.85]:
			if not ray(Vector3(x*b.width,1.,2.),Vector3(x*b.width,1.,-2.)).is_empty():hits[k]+=1
	s.free();await frames(1);return ["closed stops %d of 5, open stops %d"%hits,hits[0]==5 and hits[1]==0]
func seams(f:String,b:Dictionary)->Array:
	# a row of random kit pieces: rays through every joint must all hit
	var s:=glb(f);var row:=Node3D.new();root.add_child(row);var g:float=b.grid;var r:=RandomNumberGenerator.new();r.seed=7;var leak:=0;var N:=12
	for i in N:
		var p:MeshInstance3D=find(s,b.pieces[r.randi_range(0,2)] if i>1 else "WallDoor");var q:=StaticBody3D.new();var c:=CollisionShape3D.new();c.shape=p.mesh.create_trimesh_shape();c.shape.backface_collision=true;q.add_child(c);q.position=Vector3(g*i,0,0);row.add_child(q)
	await frames(3)
	for i in range(1,N):
		for o in [-.012,-.006,.006,.012]:
			if ray(Vector3(g*i+o,.08,2.),Vector3(g*i+o,.08,-2.)).is_empty():leak+=1
	s.free();row.free();await frames(1);return [leak,leak==0]
func feet(f:String,b:Dictionary)->Array:
	# move the character at game speed and measure how far a planted foot drifts in the world
	var s:=glb(f);var ap:AnimationPlayer=s.find_children("*","AnimationPlayer",true,false)[0];var sk:Skeleton3D=s.find_children("*","Skeleton3D",true,false)[0];var foot:=-1
	for i in sk.get_bone_count():
		if String(sk.get_bone_name(i)).replace(".","_")=="foot_L":foot=i
	var P:=[]
	ap.play("walk");ap.pause()
	for i in 60:ap.seek(i/60.,true);P.append((sk.global_transform*sk.get_bone_global_pose(foot)).origin+Vector3(0,0,b.walk_speed*i/60.))
	var lo:=9.
	for p in P:lo=minf(lo,p.y)
	var a:=9.;var z:=-9.
	for i in range(2,33):
		if P[i].y<lo+.008:a=minf(a,P[i].z);z=maxf(z,P[i].z)
	s.free();return [z-a,z-a<.03]
func run():
	var a:=OS.get_cmdline_user_args();dir=a[0];var m=JSON.parse_string(FileAccess.get_file_as_string(dir+"/models.json"));var n=JSON.parse_string(FileAccess.get_file_as_string(dir+"/animations.json"))
	put("effects_clean_up","0 emitters left after the fight",await cleanup(true),await cleanup(false))
	put("effect_matches_pose_at_any_speed","fires within 0.05 of the marked pose at 0.5, 1 and 2 times speed",await sync(true),await sync(false))
	put("door_works_in_engine","closed door stops 5 of 5 probes, open door 0",await door("door.glb",m.door),await door("door--pivot_in_middle.glb",m.door))
	put("kit_has_no_gaps_in_engine","0 rays leak through the joints",await seams("kit.glb",m.kit),await seams("kit--piece_too_short.glb",m.kit))
	put("feet_stay_planted_in_engine","under 3 cm of drift at game speed",await feet("biped.glb",n.biped),await feet("biped--feet_slide.glb",n.biped))
	FileAccess.open(a[1],FileAccess.WRITE).store_string(JSON.stringify(out,"\t"))
	for k in out:print("PASS " if out[k].passed and out[k].broken_caught else "PROBLEM ",k," ",out[k])
	quit()
