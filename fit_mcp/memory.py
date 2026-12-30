"""Loads small ONNX models with little spare memory."""
import contextlib
_m={}
@contextlib.contextmanager
def model(name,make):
    if name not in _m: _m.clear(); _m[name]=make()
    yield _m[name]
def onnx(file):
    import onnxruntime as o
    from .core import MODELS,FitError
    if not (MODELS/file).exists(): raise FitError(f'The model file {file} is missing. See the README.')
    s=o.SessionOptions(); s.intra_op_num_threads=4; s.enable_cpu_mem_arena=False; s.enable_mem_pattern=False; s.log_severity_level=3; return o.InferenceSession(str(MODELS/file),s,providers=['CPUExecutionProvider'])
