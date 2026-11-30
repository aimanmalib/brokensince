import numpy as np
import pandas as pd
from pandas.api.extensions import ExtensionDtype, register_extension_dtype
from pandas.core.arrays import ExtensionArray


class Q:
    def __init__(self, v):
        self.v = float(v)

    def __float__(self):
        raise ValueError("cannot convert Quantity with units to float")

    def __lt__(self, o):
        return self.v < o.v

    def __eq__(self, o):
        return isinstance(o, Q) and self.v == o.v

    def __hash__(self):
        return hash(self.v)


@register_extension_dtype
class QDtype(ExtensionDtype):
    name = "qty"
    type = Q
    na_value = np.nan

    @classmethod
    def construct_array_type(cls):
        return QArray

    @property
    def _is_numeric(self):
        return True


class QArray(ExtensionArray):
    def __init__(self, vals):
        d = np.empty(len(vals), dtype=object)
        for i, v in enumerate(vals):
            d[i] = v if isinstance(v, Q) else Q(v)
        self._d = d

    @classmethod
    def _from_sequence(cls, scalars, *, dtype=None, copy=False):
        return cls(list(scalars))

    @property
    def dtype(self):
        return QDtype()

    def __len__(self):
        return len(self._d)

    def __getitem__(self, i):
        if isinstance(i, (int, np.integer)):
            return self._d[i]
        return QArray(list(self._d[i]))

    def isna(self):
        return np.zeros(len(self), dtype=bool)

    def take(self, idx, allow_fill=False, fill_value=None):
        return QArray(list(self._d[np.asarray(idx)]))

    def copy(self):
        return QArray(list(self._d))

    @classmethod
    def _concat_same_type(cls, to_concat):
        return cls([v for x in to_concat for v in x._d])

    def _reduce(self, name, *, skipna=True, keepdims=False, **kw):
        vals = [q.v for q in self._d]
        fn = {"mean": np.mean, "std": lambda x: np.std(x, ddof=1),
              "min": np.min, "max": np.max, "median": np.median}[name]
        return Q(fn(vals))

    def _quantile(self, qs, interpolation):
        vals = [q.v for q in self._d]
        return QArray([Q(np.quantile(vals, q)) for q in qs])


def test_describe_ea():
    s = pd.Series(QArray([1.0, 2.0, 3.0]))
    s.describe()
