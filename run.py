"""Lance l'interface web :  python run.py   puis ouvrir http://localhost:5000"""
from src.web import create_app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=True)
