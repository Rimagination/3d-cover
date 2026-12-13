"""Inspect NetCDF or HDF5 variable dimensions without loading a full spatial field."""
import argparse
import json
from pathlib import Path


def printable(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if hasattr(value, "tolist"):
        return printable(value.tolist())
    if isinstance(value, list):
        return [printable(item) for item in value]
    return str(value)


def describe(name, var, axes, attrs):
    item = {"name": name, "shape": list(var.shape), "axes": axes}
    for key in ("standard_name", "long_name", "units", "axis", "positive",
                "coordinates", "grid_mapping", "scale_factor", "add_offset", "_FillValue"):
        if key in attrs:
            item[key] = printable(attrs[key])
    if len(var.shape) == 1 and var.shape[0]:
        item["raw_first_last"] = [printable(var[0]), printable(var[-1])]
    return item


def inspect(path):
    with path.open("rb") as stream:
        magic = stream.read(4)
    variables = []
    if magic in (b"CDF\x01", b"CDF\x02"):
        from scipy.io import netcdf_file
        with netcdf_file(str(path), "r", mmap=True) as grid:
            for name, var in grid.variables.items():
                variables.append(describe(name, var, list(var.dimensions), var._attributes))
            if grid.variables:
                del var
        container = "NetCDF classic"
    else:
        import h5py
        with h5py.File(path, "r") as grid:
            def collect(name, var):
                if not isinstance(var, h5py.Dataset) or var.shape is None:
                    return
                axes = []
                for dim in var.dims:
                    scales = [scale.name for scale in dim.values()]
                    axes.append(dim.label or ", ".join(scales) or
                                (var.name if var.is_scale else "?"))
                variables.append(describe(name, var, axes, var.attrs))
            grid.visititems(collect)
        container = "HDF5 / NetCDF-4"
    return {"file": str(path), "container": container, "variables": variables}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    for path in args.paths:
        try:
            print(json.dumps(inspect(path), ensure_ascii=False, indent=2))
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            parser.error(f"{path}: {exc}")


if __name__ == "__main__":
    main()
