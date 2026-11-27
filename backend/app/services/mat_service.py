import io

def inspect_mat_file(file_bytes: bytes) -> list[dict]:
    """
    Inspects a MATLAB .mat file to identify top-level variables and their shapes.
    Supports both standard (< v7.3) and HDF5-based (v7.3) MAT files.
    """
    variables = []
    
    # Try reading as HDF5 (MAT v7.3) first if h5py is installed
    try:
        import h5py
        with h5py.File(io.BytesIO(file_bytes), 'r') as f:
            for key in f.keys():
                if key.startswith('#'):
                    continue  # skip internal references
                obj = f[key]
                v_type = "Group" if isinstance(obj, h5py.Group) else "Dataset"
                shape = str(obj.shape) if hasattr(obj, 'shape') else "unknown"
                variables.append({"name": key, "type": f"{v_type} (v7.3)", "shape": shape})
        return variables
    except ImportError:
        pass
    except Exception:
        pass # Not HDF5, try standard scipy.io loadmat

    # Try standard scipy.io loadmat if scipy is installed
    try:
        import scipy.io as sio
        mat_data = sio.loadmat(io.BytesIO(file_bytes))
        for key, value in mat_data.items():
            if not key.startswith('__'):
                shape = str(value.shape) if hasattr(value, 'shape') else "unknown"
                variables.append({"name": key, "type": type(value).__name__, "shape": shape})
        return variables
    except ImportError:
        raise ValueError("MAT file parsing requires scipy and h5py dependencies.")
    except Exception as e:
        raise ValueError(f"Could not parse MAT file: {str(e)}")
