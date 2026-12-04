import numpy as np
import pandas as pd
from pandas.api.extensions import ExtensionArray, ExtensionDtype, register_extension_dtype


class Q(float):
    def __float__(self):
        raise ValueError("setting an array element with a sequence.")


@register_extension_dtype
class UDtype(ExtensionDtype):
    name = "udt"
    type = Q
    kind = "f"
    na_value = np.nan
    _is_numeric = True

    @classmethod
    def construct_array_type(cls):
        return UArray


class UArray(ExtensionArray):
    def __init__(self, data):
        self._d = np.asarray(data, dtype=float)

    @classmethod
    def _from_sequence(cls, scalars, *, dtype=None, copy=False):
        return cls(np.array([float.__float__(x) for x in scalars]))

    @classmethod
    def _from_factorized(cls, values, original):
        return cls(values)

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

    def take(self, indexer, allow_fill=False, fill_value=None):
        return UArray(self._d.take(indexer))

    def copy(self):
        return UArray(self._d.copy())

    @classmethod
    def _concat_same_type(cls, to_concat):
        return cls(np.concatenate([x._d for x in to_concat]))

    def __array__(self, dtype=None, copy=None):
        return np.array([Q(x) for x in self._d], dtype=object)

    def _reduce(self, name, *, skipna=True, keepdims=False, **kwargs):
        r = getattr(pd.Series(self._d), name)(skipna=skipna, **kwargs)
        return Q(r) if name != "count" else r

    def _quantile(self, qs, interpolation):
        return UArray(np.quantile(self._d, qs, method=interpolation))


def test_describe_unit_like_ea():
    s = pd.Series(UArray([1.0, 2.0, 3.0]))
    result = s.describe()
    assert len(result) == 8
