from app import create_app
from datetime import datetime, timedelta

app = create_app()

@app.context_processor
def inject_globals():
    return {
        "now": datetime.utcnow(),
        "timedelta": timedelta,
        "escola_nome": "Raiz Colégio Curso",
    }

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
