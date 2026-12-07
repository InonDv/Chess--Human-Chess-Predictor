# Chess

Chess app (Flask + python-chess) to play against Stockfish and Maia3 models.

## Setup (Windows)

1. Install Python 3.11+ (add to PATH).
2. Create a venv and install dependencies:
   ```
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install flask python-chess numpy torch
   ```
3. Clone Maia3 into `maia3/` and install it:
   ```
   git clone https://github.com/CSSLab/maia3 maia3
   .venv\Scripts\python.exe -m pip install -e maia3
   ```
4. Download Stockfish from https://stockfishchess.org/download/ and extract it into `stockfish/` (the app looks for `stockfish/**/stockfish*.exe`).
5. Run `run.bat`.
