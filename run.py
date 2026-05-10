"""PyInstaller entry point. Wraps src.main:main so that relative imports
inside the `src` package resolve correctly when bundled into a single .exe."""
from src.main import main


if __name__ == "__main__":
    raise SystemExit(main())
