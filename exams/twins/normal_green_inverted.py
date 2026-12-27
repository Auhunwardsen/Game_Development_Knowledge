"""The rifle's normal map with its green channel turned over, as when a DirectX map is exported for an OpenGL engine. No grader check sees it."""
import pathlib
from make_fps_twins import Edit
from _dirty import flip_green,green_down
CHECK='fps_slice/SK_Rifle_Carbine.glb/orm_with_occlusion'
EXPECT='missed'
WHY='Dents look like bumps under a moving light. The pack grader opens the ORM picture and never looks at the normal map.'
load=lambda p:Edit(str(pathlib.Path(p).with_suffix('')))
def make(good,out,brief):e=load(good);flip_green(e);e.save(out)
def fault(path,brief):return green_down(load(path))
repair=make # turning green over twice gives the first map back
