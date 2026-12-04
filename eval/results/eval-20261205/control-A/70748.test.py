import numpy as np
import pandas as pd
from pandas.api.extensions import ExtensionArray, ExtensionDtype


class Q:
    def __init__(self, v):
        self.v = float(v)

    def __float__(self):
        raise TypeError("cannot convert Quantity with units to float")

    def __len__(self):
        return 1

    def __getitem__(self, i):
        if i != 0:
            raise IndexError(i)
        return self.v

    def __repr__(self):
        return f"{self.v} meter"


class MDtype(ExtensionDtype):
    name = "meterx"
    type = Q
    na_value = np.nan
    _is_numeric = True

    @classmethod
    def construct_array_type(cls):
        return MArr


class MArr(ExtensionArray):
    def __init__(self, data):
        self._d = np.asarray(data, dtype=float)

    @classmethod
    def _from_sequence(cls, scalars, *, dtype=None, copy=False):
        return cls([s.v if isinstance(s, Q) else s for s in scalars])

    @property
    def dtype(self):
        return MDtype()

    def __len__(self):
        return len(self._d)

    def __getitem__(self, i):
        if isinstance(i, (int, np.integer)):
            return Q(self._d[i])
        return MArr(self._d[i])

    def isna(self):
        return np.isnan(self._d)

    def take(self, indices, allow_fill=False, fill_value=None):
        from pandas.api.extensions import take
        return MArr(take(self._d, indices, allow_fill=allow_fill,
                         fill_value=np.nan if allow_fill else None))

    def copy(self):
        return MArr(self._d.copy())

    @classmethod
    def _concat_same_type(cls, to_concat):
        return cls(np.concatenate([x._d for x in to_concat]))

    @property
    def nbytes(self):
        return self._d.nbytes

    def _reduce(self, name, *, skipna=True, keepdims=False, **kw):
        if name == "count":
            return int((~np.isnan(self._d)).sum())
        if name == "std":
            return Q(np.nanstd(self._d, ddof=kw.get("ddof", 1)))
        return Q(getattr(np, "nan" + name)(self._d))

    def _quantile(self, qs, interpolation):
        return MArr(np.quantile(self._d, qs, method=interpolation))


def test_describe_non_float_scalars():
    s = pd.Series(MArr([1.0, 2.0, 3.0]))
    s.describe()
