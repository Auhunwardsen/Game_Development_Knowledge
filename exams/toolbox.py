"""Finds optional programs for Tier B checks. A missing one is SKIPPED, never passed.
Looks at an environment variable (GODOT_BIN, BLENDER_PYTHON, PD_BIN ...), then PATH, then APPS_DIR (the folder given to lab/run_lab.sh)."""
import os,pathlib,shutil,subprocess
import app_guard
A=pathlib.Path(os.environ.get('APPS_DIR','/tmp/labapps'))
WHERE={ # name: (environment variable, names on PATH, places inside APPS_DIR)
 'godot':('GODOT_BIN',('godot','godot4'),('godot',)),
 'blender':('BLENDER_PYTHON',('blender',),('bpy/bin/python',)), # a Python that can import bpy also counts
 'UnrealEditor-Cmd':('UNREAL_CMD',('UnrealEditor-Cmd','UnrealEditor-Cmd.exe'),()),
 'pd':('PD_BIN',('pd','puredata'),()),'fluidsynth':('FLUIDSYNTH_BIN',('fluidsynth',),()),
 'ffmpeg':('FFMPEG_BIN',('ffmpeg',),()),'ffprobe':('FFPROBE_BIN',('ffprobe',),()),'sox':('SOX_BIN',('sox',),()),
 'gltf-validator':('GLTF_VALIDATOR',('gltf_validator','gltf-validator'),('node/node_modules/gltf-validator/index.js',)),
 'gltf-transform':('GLTF_TRANSFORM',('gltf-transform',),('node/node_modules/.bin/gltf-transform',)),
 'gltfpack':('GLTFPACK_BIN',('gltfpack',),('gltfpack','node/node_modules/.bin/gltfpack')),'toktx':('TOKTX_BIN',('toktx',),('ktx/bin/toktx',)),'ktx':('KTX_BIN',('ktx',),('ktx/bin/ktx',)),
 'usdchecker':('USDCHECKER',('usdchecker',),('usd/bin/python',)), # a Python with usd-core also counts
 'glslangValidator':('GLSLANG_BIN',('glslangValidator','glslang'),()),'spirv-val':('SPIRV_VAL',('spirv-val',),()),
 'dxc':('DXC_BIN',('dxc',),()),'naga':('NAGA_BIN',('naga',),('naga/bin/naga',)),'assimp':('ASSIMP_BIN',('assimp',),()),'node':('NODE_BIN',('node',),())}
def find(name):
 env,names,inside=WHERE[name]
 if os.environ.get(env) and pathlib.Path(os.environ[env]).exists():return os.environ[env]
 if name=='UnrealEditor-Cmd':
  for p in ('Engine/Binaries/Linux/UnrealEditor-Cmd','Engine/Binaries/Win64/UnrealEditor-Cmd.exe','Engine/Binaries/Mac/UnrealEditor-Cmd'):
   if os.environ.get('UE_ROOT') and (pathlib.Path(os.environ['UE_ROOT'])/p).exists():return str(pathlib.Path(os.environ['UE_ROOT'])/p)
 for n in names:
  if shutil.which(n):return shutil.which(n)
  if pathlib.Path('/usr/games',n).exists():return '/usr/games/'+n
 return next((str(A/p) for p in inside if (A/p).exists()),None)
def missing(name):return f"SKIPPED ({'UE_ROOT' if name=='UnrealEditor-Cmd' else name} not available)"
def sh(*cmd,timeout=300,**k):
 """Run quietly; returns (exit code, last lines). A run over the 300 s limit is a failure. Blender, Godot, Unity and Unreal go through app_guard, which may refuse."""
 app=app_guard.app_of(cmd[0])
 if app:return app_guard.run(cmd,app,timeout=timeout,**k)
 try:r=subprocess.run([str(c) for c in cmd],capture_output=True,text=True,errors='replace',timeout=timeout,**k);return r.returncode,(r.stdout+r.stderr)
 except subprocess.TimeoutExpired:return 124,f'stopped after {timeout} s'
