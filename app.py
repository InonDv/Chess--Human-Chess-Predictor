"""Local web UI for Maia-3. Run: python app.py  (or double-click run.bat)"""
import os
import sys
import threading
import webbrowser
from pathlib import Path

import chess
import chess.engine
from flask import Flask, jsonify, request, send_from_directory

HERE = Path(__file__).resolve().parent
MODELS = ["maia3-5m", "maia3-23m", "maia3-79m"]
UCI_EXE = Path(sys.executable).parent / ("maia3-uci.exe" if os.name == "nt" else "maia3-uci")

app = Flask(__name__)
_engines = {}
_lock = threading.Lock()


def get_engine(model):
    eng = _engines.get(model)
    if eng is None:
        eng = chess.engine.SimpleEngine.popen_uci(
            [str(UCI_EXE), "--model", model, "--multipv", "5"], timeout=300)
        _engines[model] = eng
    return eng


SF_EXE = next(HERE.glob("stockfish/**/stockfish*.exe"), None)
_sf = None
_sf_lock = threading.Lock()


@app.post("/api/stockfish")
def stockfish_move():
    global _sf
    if SF_EXE is None:
        return jsonify(error="Stockfish not found in ./stockfish"), 500
    data = request.get_json(force=True)
    try:
        board = chess.Board(data["fen"])
    except (ValueError, KeyError) as e:
        return jsonify(error=f"bad input: {e}"), 400
    if not board.is_valid():
        return jsonify(error=f"illegal position: {board.status()!r}"), 400
    if board.is_game_over():
        return jsonify(error="Game over: " + board.result(claim_draw=False), moves=[])
    with _sf_lock:
        if _sf is None:
            _sf = chess.engine.SimpleEngine.popen_uci(str(SF_EXE), timeout=60)
        infos = _sf.analyse(board, chess.engine.Limit(time=1.0), multipv=5)
    moves = []
    for info in infos:
        pv = info.get("pv")
        if not pv:
            continue
        sc = info["score"].pov(board.turn)
        moves.append({"uci": pv[0].uci(), "san": board.san(pv[0]), "depth": info.get("depth"),
                      "cp": sc.score(), "mate": sc.mate()})
    return jsonify(moves=moves)


@app.get("/")
def index():
    return send_from_directory(HERE, "index.html")


@app.post("/api/next")
def next_move():
    data = request.get_json(force=True)
    model = data.get("model", "maia3-23m")
    if model not in MODELS:
        return jsonify(error=f"unknown model {model}"), 400
    try:
        elo = int(data.get("elo", 2250))
        board = chess.Board(data["fen"])
    except (ValueError, KeyError) as e:
        return jsonify(error=f"bad input: {e}"), 400
    if not board.is_valid():
        status = board.status()
        return jsonify(error=f"illegal position: {status!r}"), 400
    if board.is_game_over():
        return jsonify(error="Game over: " + board.result(claim_draw=False), moves=[])

    with _lock:
        eng = get_engine(model)
        eng.configure({"Elo": elo})
        infos = eng.analyse(board, chess.engine.Limit(nodes=1), multipv=5)

    moves = []
    for info in infos:
        pv = info.get("pv")
        if not pv:
            continue
        mv = pv[0]
        wdl = info.get("wdl")
        w = None
        if wdl is not None:
            wdl = wdl.pov(board.turn)
            w = {"win": wdl.wins / 1000, "draw": wdl.draws / 1000, "loss": wdl.losses / 1000}
        moves.append({"uci": mv.uci(), "san": board.san(mv), "wdl": w})
    return jsonify(moves=moves)


def main():
    port = int(os.environ.get("PORT", 5057))
    url = f"http://127.0.0.1:{port}/"
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    print("Maia-3 board running at", url)
    app.run(host="127.0.0.1", port=port, threaded=True)


if __name__ == "__main__":
    main()

