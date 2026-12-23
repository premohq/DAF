"""Real-ESRGAN x4 (RRDBNet) without torch: read the .pth with a tiny unpickler, build an ONNX graph."""
import zipfile, pickle, numpy as np, onnx, os, sys
from onnx import helper as H, numpy_helper as NH, TensorProto as T
D=os.path.join(os.environ.get('WORK',os.path.join(os.path.dirname(os.path.abspath(__file__)),'work')),'models','')
def load(p):
    z=zipfile.ZipFile(p); root=[n for n in z.namelist() if n.endswith('data.pkl')][0][:-8]
    dt={'FloatStorage':np.float32,'HalfStorage':np.float16}
    class U(pickle.Unpickler):
        def find_class(s,m,n):
            if n in dt: return n
            if n=='_rebuild_tensor_v2':
                return lambda st,off,size,stride,*a: np.lib.stride_tricks.as_strided(st[off:],size,[x*st.itemsize for x in stride]).copy()
            if n=='OrderedDict': return type('OD',(dict,),{})
            if n=='_rebuild_parameter': return lambda d,*a:d
            raise pickle.UnpicklingError(m+'.'+n)
        def persistent_load(s,pid): return np.frombuffer(z.read(f'{root}data/{pid[2]}'),dt[pid[1]])
    return U(z.open(root+'data.pkl')).load()
def build():
    w=load(D+'RealESRGAN_x4plus.pth'); w=w.get('params_ema',w.get('params',w))
    N=[];I=[]
    def conv(x,k):
        for s in('weight','bias'): I.append(NH.from_array(w[f'{k}.{s}'].astype(np.float32),f'{k}.{s}'))
        N.append(H.make_node('Conv',[x,k+'.weight',k+'.bias'],[k+'_o'],pads=[1]*4)); return k+'_o'
    c=[0]
    def op(t,*a,**k): c[0]+=1; o=f't{c[0]}'; N.append(H.make_node(t,list(a),[o],**k)); return o
    I.append(NH.from_array(np.float32(.2),'p2')); I.append(NH.from_array(np.float32([1,1,2,2]),'sc'))
    lr=lambda x: op('LeakyRelu',x,alpha=.2)
    f=conv('x','conv_first'); x=f
    for b in range(23):
        r0=x
        for r in (1,2,3):
            L=[x]
            for i in range(1,5): L.append(lr(conv(op('Concat',*L,axis=1) if len(L)>1 else L[0],f'body.{b}.rdb{r}.conv{i}')))
            x=op('Add',op('Mul',conv(op('Concat',*L,axis=1),f'body.{b}.rdb{r}.conv5'),'p2'),x)
        x=op('Add',op('Mul',x,'p2'),r0)
    x=op('Add',f,conv(x,'conv_body'))
    for u in('conv_up1','conv_up2'): x=lr(conv(op('Resize',x,'','sc',mode='nearest',coordinate_transformation_mode='asymmetric',nearest_mode='floor'),u))
    x=conv(lr(conv(x,'conv_hr')),'conv_last')
    g=H.make_graph(N,'g',[H.make_tensor_value_info('x',T.FLOAT,[1,3,'h','w'])],[H.make_tensor_value_info(x,T.FLOAT,[1,3,None,None])],I)
    onnx.save(H.make_model(g,opset_imports=[H.make_opsetid('',17)],ir_version=9),D+'x4.onnx')
_s=None
def up(im):
    """PIL -> PIL x4"""
    global _s
    import onnxruntime as ort; from PIL import Image
    if _s is None: _s=ort.InferenceSession(D+'x4.onnx',providers=['CPUExecutionProvider'])
    a=np.asarray(im.convert('RGB'),np.float32).transpose(2,0,1)[None]/255
    return Image.fromarray((_s.run(None,{'x':a})[0][0].clip(0,1).transpose(1,2,0)*255).round().astype(np.uint8))
if __name__=='__main__':
    build()
