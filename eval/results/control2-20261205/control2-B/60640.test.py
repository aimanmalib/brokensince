import gc, weakref
import pandas as pd

class Obj:
    pass

def test_slice_frees_memory():
    objs = [Obj() for _ in range(1000)]
    ref = weakref.ref(objs[0])
    a = pd.Series(objs)
    del objs
    a = a[-1:]
    gc.collect()
    assert ref() is None
