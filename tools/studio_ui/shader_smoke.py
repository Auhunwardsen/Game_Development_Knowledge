"""Compile/link the actual Studio GLSL variants on native surfaceless GLES2 (not a browser test)."""
import ctypes as C
import ctypes.util
import re
from pathlib import Path

def check():
    egl_name,gl_name=ctypes.util.find_library('EGL'),ctypes.util.find_library('GLESv2')
    if not egl_name or not gl_name:return {'status':'SKIPPED','reason':'EGL/GLESv2 missing'}
    egl,gl=C.CDLL(egl_name),C.CDLL(gl_name)
    if not hasattr(egl,'eglGetPlatformDisplay'):return {'status':'SKIPPED','reason':'EGL platform display API unavailable'}
    I,U,P,F=C.c_int,C.c_uint,C.c_void_p,C.c_float
    def sig(lib,name,ret,args):
        fn=getattr(lib,name);fn.restype=ret;fn.argtypes=args;return fn
    get=sig(egl,'eglGetPlatformDisplay',P,[U,P,P]);display=get(0x31DD,None,None)
    init=sig(egl,'eglInitialize',U,[P,C.POINTER(I),C.POINTER(I)])
    major,minor=I(),I()
    if not display or not init(display,C.byref(major),C.byref(minor)):return {'status':'SKIPPED','reason':'Surfaceless EGL unavailable'}
    end=sig(egl,'eglTerminate',U,[P]);ctx=surf=None
    try:
        sig(egl,'eglBindAPI',U,[U])(0x30A0)
        config=P();count=I();attrs=(I*9)(0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3038)
        choose=sig(egl,'eglChooseConfig',U,[P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I)])
        if not choose(display,attrs,C.byref(config),1,C.byref(count)) or not count.value:return {'status':'SKIPPED','reason':'GLES2 pbuffer config unavailable'}
        surf=sig(egl,'eglCreatePbufferSurface',P,[P,P,C.POINTER(I)])(display,config,(I*5)(0x3057,32,0x3056,32,0x3038))
        ctx=sig(egl,'eglCreateContext',P,[P,P,P,C.POINTER(I)])(display,config,None,(I*3)(0x3098,2,0x3038))
        make=sig(egl,'eglMakeCurrent',U,[P,P,P,P])
        if not surf or not ctx or not make(display,surf,surf,ctx):return {'status':'SKIPPED','reason':'Cannot create GLES2 context'}
        src=Path(__file__).with_name('production_ui.js').read_text()
        vs=re.search(r'const vs=compile\(gl.VERTEX_SHADER,`(.*?)`\);',src,re.S).group(1)
        fs_line=src.split('const fs=compile(gl.FRAGMENT_SHADER,',1)[1].split('program=gl.createProgram()',1)[0]
        fs_parts=re.findall(r'`(.*?)`',fs_line,re.S);assert len(fs_parts)==3
        create=sig(gl,'glCreateShader',U,[U]);source=sig(gl,'glShaderSource',None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]);compile_=sig(gl,'glCompileShader',None,[U]);getiv=sig(gl,'glGetShaderiv',None,[U,U,C.POINTER(I)])
        info=sig(gl,'glGetShaderInfoLog',None,[U,I,C.POINTER(I),C.c_char_p])
        def shader(kind,s):
            x=create(kind);b=C.c_char_p(s.encode());source(x,1,C.byref(b),None);compile_(x);status=I();getiv(x,0x8B81,C.byref(status))
            if not status.value:
                buf=C.create_string_buffer(8192);info(x,len(buf),None,buf);raise AssertionError(buf.value.decode())
            return x
        getstr=sig(gl,'glGetString',C.c_char_p,[U]);variants=[False]
        if b'GL_OES_standard_derivatives' in (getstr(0x1F03) or b''):variants.append(True)
        draw_results=[]
        for derivatives in variants:
            v=shader(0x8B31,vs);f=shader(0x8B30,('#extension GL_OES_standard_derivatives : enable\n' if derivatives else '')+fs_parts[0]+(fs_parts[1] if derivatives else '')+fs_parts[2])
            p=sig(gl,'glCreateProgram',U,[])();attach=sig(gl,'glAttachShader',None,[U,U]);attach(p,v);attach(p,f)
            sig(gl,'glLinkProgram',None,[U])(p);ok=I();sig(gl,'glGetProgramiv',None,[U,U,C.POINTER(I)])(p,0x8B82,C.byref(ok))
            if not ok.value:
                buf=C.create_string_buffer(8192);sig(gl,'glGetProgramInfoLog',None,[U,I,C.POINTER(I),C.c_char_p])(p,len(buf),None,buf);raise AssertionError(buf.value.decode())
            # Native raster smoke: actual shader, simple colored triangle, neutral texture binding.
            sig(gl,'glUseProgram',None,[U])(p)
            u=sig(gl,'glGetUniformLocation',I,[U,C.c_char_p]); a=sig(gl,'glGetAttribLocation',I,[U,C.c_char_p])
            u1=sig(gl,'glUniform1f',None,[I,F]);u2=sig(gl,'glUniform2f',None,[I,F,F]);u3=sig(gl,'glUniform3f',None,[I,F,F,F]);u4=sig(gl,'glUniform4f',None,[I,F,F,F,F]);ui=sig(gl,'glUniform1i',None,[I,I])
            for k,x in [('rough',.65),('metal',0),('depth',.4),('angle',0),('pitch',0),('aoStrength',1),('normalScale',1),('cutoff',.5)]:u1(u(p,k.encode()),x)
            u2(u(p,b'fit'),1,1);u2(u(p,b'pan'),0,0);u3(u(p,b'center'),0,0,0);u4(u(p,b'baseFactor'),.7,.3,.1,1);ui(u(p,b'source'),1)
            arrays=[]
            for name,values,n in [(b'pos',[-.8,-.8,0,.8,-.8,0,0,.8,0],3),(b'nor',[0,0,1]*3,3),(b'col',[1,1,1]*3,3),(b'uv',[0,0,1,0,.5,1],2)]:
                loc=a(p,name)
                if loc<0:continue
                arr=(F*len(values))(*values);arrays.append(arr)
                sig(gl,'glEnableVertexAttribArray',None,[U])(loc)
                sig(gl,'glVertexAttribPointer',None,[U,I,U,C.c_ubyte,I,P])(loc,n,0x1406,0,0,C.cast(arr,P))
            tex=U();sig(gl,'glGenTextures',None,[I,C.POINTER(U)])(1,C.byref(tex));sig(gl,'glBindTexture',None,[U,U])(0x0DE1,tex.value)
            pixel=(C.c_ubyte*4)(255,255,255,255);sig(gl,'glTexImage2D',None,[U,I,I,I,I,I,U,U,P])(0x0DE1,0,0x1908,1,1,0,0x1908,0x1401,C.cast(pixel,P));sig(gl,'glTexParameteri',None,[U,U,I])(0x0DE1,0x2801,0x2601)
            sig(gl,'glViewport',None,[I,I,I,I])(0,0,32,32)
            sig(gl,'glClearColor',None,[F,F,F,F])(0,0,0,1);sig(gl,'glClear',None,[U])(0x4000)
            sig(gl,'glDrawArrays',None,[U,I,I])(4,0,3)
            sample=(C.c_ubyte*4)();sig(gl,'glReadPixels',None,[I,I,I,I,U,U,P])(16,16,1,1,0x1908,0x1401,C.cast(sample,P))
            assert sig(gl,'glGetError',U,[])()==0 and sample[0]>sample[1]>sample[2] and sample[3]==255, list(sample)
            draw_results.append({'derivatives':derivatives,'center_rgba':list(sample)})
        return {'status':'PASS','renderer':(getstr(0x1F01) or b'unknown').decode(),'variants':draw_results}
    finally:
        if ctx:sig(egl,'eglMakeCurrent',U,[P,P,P,P])(display,None,None,None);sig(egl,'eglDestroyContext',U,[P,P])(display,ctx)
        if surf:sig(egl,'eglDestroySurface',U,[P,P])(display,surf)
        end(display)

if __name__=='__main__':
    import json
    print(json.dumps(check()))
