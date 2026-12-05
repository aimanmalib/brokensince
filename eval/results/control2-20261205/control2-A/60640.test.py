import gc, weakref
import pandas as pd

class T:
    pass

def test_leak():
    objs = [T() for _ in range(1000)]
    refs = weakref.ref(objs[0])
    a = pd.Series(objs)
    del objs
    a = a[-1:]
    gc.collect()
    assert refs() is None
