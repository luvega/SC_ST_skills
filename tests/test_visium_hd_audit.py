"""Two assigned bins and one unassigned bin on a shared raw count axis."""

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("pyarrow")
pytest.importorskip("h5py")
sparse = pytest.importorskip("scipy.sparse")


def test_per_gene_conservation_with_merged_columns_and_outside_tissue(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "examples/spatial"))
    from visium_hd_audit import count_matrix
    from visium_hd_bin_to_cell import Counts

    raw = Counts(sparse.csc_matrix([[1, 0, 11, 2], [0, 3, 13, 4]], dtype=np.int64),
                 np.array(["left", "right", "outside", "unassigned"]),
                 [("g1", "g1", "Gene Expression"), ("g2", "g2", "Gene Expression")])
    tissue = np.array([True, True, False, True])
    labels = {"left": 9, "right": 9}
    cells, expression, (inputs, assigned, unassigned) = count_matrix(raw, labels, tissue)
    assert cells == [9]
    assert expression.toarray().tolist() == [[1], [3]]
    assert inputs.tolist() == [3, 7]
    assert assigned.tolist() == [1, 3] and unassigned.tolist() == [2, 4]
    with pytest.raises(ValueError):
        count_matrix(raw, labels | {"outside": 9}, tissue)
