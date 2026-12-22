# slide-reading and network libraries are not needed when only stored features are used
import sys,importlib.util,types
import scipy.stats, sklearn.linear_model, sklearn.mixture, sklearn.model_selection
class _M(types.ModuleType):
    def __getattr__(self,n):
        if n.startswith('__'): raise AttributeError(n)
        return type(n,(),{})
for m in ("tifffile","imagecodecs","remotezip","pydicom","cv2"):
    if importlib.util.find_spec(m) is None: sys.modules[m]=_M(m)
