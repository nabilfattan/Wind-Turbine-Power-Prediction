"""Ekspor ulang dari joblib tepercaya. Hanya untuk lingkungan pelatihan."""
import argparse
import gzip
from pathlib import Path
from struct import Struct, pack

import joblib

NODE = Struct("<bId")


def ekspor(model, target):
    trees = model.estimators_
    if (len(trees), model.n_features_in_, model.n_outputs_) != (200, 5, 1):
        raise ValueError("Periksa model Random Forest 5F.")
    buf = bytearray(b"WTRF5F01" + pack("<I", len(trees)))
    for estimator in trees:
        tree = estimator.tree_
        buf.extend(pack("<I", tree.node_count))
        for i, (left, right) in enumerate(zip(tree.children_left, tree.children_right)):
            if left == -1:
                buf.extend(NODE.pack(-1, 0, tree.value[i, 0, 0]))
            else:
                if left != i + 1 or not left < right < tree.node_count:
                    raise ValueError("Susunan pohon tidak didukung.")
                buf.extend(NODE.pack(tree.feature[i], right, tree.threshold[i]))
    target.write_bytes(gzip.compress(buf, compresslevel=6, mtime=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("joblib", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.target.exists():
        parser.error("Pilih nama keluaran baru agar model lama tetap tersimpan.")
    ekspor(joblib.load(args.joblib)["model"], args.target)
