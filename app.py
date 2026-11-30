from flask import Flask, render_template, request, jsonify
import requests
import time

app = Flask(__name__)

# Nominatim exige User-Agent identificando a aplicação
NOMINATIM_HEADERS = {
    "User-Agent": "AppEntregas/1.0 (contato@exemplo.com)",
    "Accept-Language": "pt-BR",
}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/rotas")
def rotas_anteriores():
    return render_template("rotas_anteriores.html")

@app.route("/rota")
def rota():
    return render_template("rota.html")

@app.route("/api/cep/<cep>")
def buscar_cep(cep):
    cep = "".join(filter(str.isdigit, cep))
    if len(cep) != 8:
        return jsonify({"erro": "CEP inválido"}), 400
    try:
        r = requests.get(f"https://viacep.com.br/ws/{cep}/json/", timeout=8)
        data = r.json()
        if data.get("erro"):
            return jsonify({"erro": "CEP não encontrado"}), 404
        return jsonify(data)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route("/api/geocode")
def geocode():
    """Geocodifica um endereço usando Nominatim (OpenStreetMap)."""
    endereco = request.args.get("q", "").strip()
    if not endereco:
        return jsonify({"erro": "Endereço vazio"}), 400

    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": endereco,
                "format": "json",
                "limit": 1,
                "countrycodes": "br",
            },
            headers=NOMINATIM_HEADERS,
            timeout=10,
        )
        data = r.json()
        if not data:
            return jsonify({"erro": "Endereço não encontrado"}), 404
        return jsonify({
            "lat": float(data[0]["lat"]),
            "lon": float(data[0]["lon"]),
            "display_name": data[0].get("display_name", ""),
        })
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)