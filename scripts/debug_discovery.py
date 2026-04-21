from pathlib import Path
import os

from repoflow.discovery import iter_python_files, _skip_dir

root = Path("example_proj").resolve()
print(f"ROOT: {root}")

print("os.walk output: ", list(os.walk(root, topdown=True, followlinks=False)))

for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
    print("\n--- os.walk step ---")
    print("dirpath:", dirpath)
    print("dirnames before:", dirnames)
    print("filenames:", filenames)

    pruned = [d for d in sorted(dirnames) if not _skip_dir(d)]
    print("dirnames after prune:", pruned)
    dirnames[:] = pruned

print("\n=== iter_python_files output ===")
for p in iter_python_files(root):
    print("yielded:", p)