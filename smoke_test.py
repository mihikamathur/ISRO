#!/usr/bin/env python
import sys

def check_imports():
    print("Python version:", sys.version)
    print("----------------------------------------")
    
    libraries = [
        ("ee", "earthengine-api"),
        ("geemap", "geemap"),
        ("pandas", "pandas"),
        ("numpy", "numpy"),
        ("xarray", "xarray"),
        ("netCDF4", "netCDF4"),
        ("rasterio", "rasterio"),
        ("geopandas", "geopandas"),
        ("sklearn", "scikit-learn"),
        ("tensorflow", "tensorflow"),
        ("matplotlib", "matplotlib"),
        ("folium", "folium"),
        ("dotenv", "python-dotenv")
    ]
    
    failed = False
    for module_name, package_name in libraries:
        try:
            module = __import__(module_name)
            # Try to get the version if available
            version = getattr(module, "__version__", "unknown")
            print(f"[SUCCESS] Imported {package_name} ({module_name}) version: {version}")
        except ImportError as e:
            print(f"[FAILED] Failed to import {package_name} ({module_name}): {e}")
            failed = True
            
    print("----------------------------------------")
    if failed:
        print("Smoke-test failed. Some libraries could not be imported.")
        sys.exit(1)
    else:
        print("Smoke-test passed successfully! All libraries imported.")
        sys.exit(0)

if __name__ == "__main__":
    check_imports()
