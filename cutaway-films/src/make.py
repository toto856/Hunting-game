"""Usage:
  python3 make.py <film> stills 0,5,10        # full-res stills -> renders/stills
  python3 make.py <film> preview              # 360px preview, every 2nd frame
  python3 make.py <film> final                # 1080x1920 30 fps master with sound + burnt subtitles
"""
import importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'films'))
import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    name, mode = sys.argv[1], sys.argv[2]
    film = importlib.import_module(name)
    if mode == 'stills':
        ts = [float(x) for x in sys.argv[3].split(',')]
        w = int(sys.argv[4]) if len(sys.argv) > 4 else 540
        engine.run_film(film, f"{ROOT}/renders/stills", width=w, stills=ts)
    elif mode == 'preview':
        engine.run_film(film, f"{ROOT}/renders/preview", width=360, preview=True, stride=1)
    elif mode == 'finish':
        engine.finish(film, f"{ROOT}/films")
    elif mode == 'final':
        engine.run_film(film, f"{ROOT}/films", width=1080)

if __name__ == '__main__':
    main()
