"""PyInstaller entry point: `claimcheck` opens the numbered menu in a terminal."""
import multiprocessing
import sys

from claimcheck.cli import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
