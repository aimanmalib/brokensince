import numpy as np
import pandas as pd
from pandas.api.extensions import ExtensionArray, ExtensionDtype


class Q:
    def __init__(self, v):
        self.v = v

    def __float__(self):
        raise TypeError("cannot convert")

    def __len__(self):
        return 1

    def __getitem__(self, i):
        return self.v

    def __repr__(self):
        return f"{self.v} meter"


class UDtype(ExtensionDtype):
    name = "u"
    type = Q
    _is_numeric = True

    @classmethod
    def construct_array_type(cls):
        return UArray


class UArray(ExtensionArray):
    def __init__(self, data):
        self._d = np.asarray(data, dtype=float)

    @classmethod
    def _from_sequence(cls, scalars, *, dtype=None, copy=False):
        return cls([float(getattr(x, "v", x)) for x in scalars])

    @property
    def dtype(self):
        return UDtype()

    def __len__(self):
        return len(self._d)

    def __getitem__(self, i):
        if isinstance(i, (int, np.integer)):
            return Q(self._d[i])
        return UArray(self._d[i])

    def isna(self):
        return np.isnan(self._d)

    def take(self, indices, allow_fill=False, fill_value=None):
        return UArray(self._d.take(indices))

    def copy(self):
        return UArray(self._d.copy())

    @classmethod
    def _concat_same_type(cls, to_concat):
        return cls(np.concatenate([x._d for x in to_concat]))

    def _reduce(self, name, *, skipna=True, keepdims=False, **kw):
        if name == "count":
            return len(self._d)
        r = Q(getattr(np, name)(self._d))
        return type(self)([r.v]) if keepdims else r

    def _quantile(self, qs, interpolation):
        return UArray(np.quantile(self._d, qs, method=interpolation))

    def to_numpy(self, dtype=None, copy=False, na_value=None):
        return np.array([Q(x) for x in self._d], dtype=object)


def test_describe_non_float_ea():
    s = pd.Series(UArray([1.0, 2.0, 3.0]))
    res = s.describe()
    assert len(res) == 8
