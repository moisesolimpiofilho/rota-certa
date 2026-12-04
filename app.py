from flask import Flask, render_template, request, jsonify
import math
import requests
import time

app = Flask(__name__)

# Nominatim exige User-Agent identificando a aplicação
NOMINATIM_HEADERS = {
    "User-Agent": "AppEntregas/1.0 (contato@exemplo.com)",
    "Accept-Language": "pt-BR",
}


def coordenada_valida(valor, minimo, maximo):
    return (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and math.isfinite(valor)
        and minimo <= valor <= maximo
    )


def distancia_em_km(a, b):
    raio_terra = 6371
    lat1, lon1 = math.radians(a["lat"]), math.radians(a["lon"])
    lat2, lon2 = math.radians(b["lat"]), math.radians(b["lon"])
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    haversine = min(1, max(0, haversine))
    return 2 * raio_terra * math.asin(math.sqrt(haversine))


def ordenar_entregas(origem, entregas):
    nao_visitadas = list(entregas)
    atual = origem
    ordem = []

    while nao_visitadas:
        proxima = min(nao_visitadas, key=lambda entrega: distancia_em_km(atual, entrega))
        ordem.append(proxima["id"])
        nao_visitadas.remove(proxima)
        atual = proxima

    return ordem


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/rotas")
def rotas_anteriores():
    return render_template("rotas_anteriores.html")

@app.route("/rota")
def rota():
    return render_template("rota.html")


@app.post("/api/rota/otimizar")
def otimizar_rota():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"erro": "Envie os dados da rota em formato JSON."}), 400

    origem = payload.get("origem")
    if (
        not isinstance(origem, dict)
        or not coordenada_valida(origem.get("lat"), -90, 90)
        or not coordenada_valida(origem.get("lon"), -180, 180)
    ):
        return jsonify({"erro": "A localização atual é inválida."}), 400

    entregas = payload.get("entregas")
    if not isinstance(entregas, list):
        return jsonify({"erro": "A lista de entregas é inválida."}), 400

    localizadas = []
    sem_localizacao = []
    ids_vistos = set()

    for entrega in entregas:
        if not isinstance(entrega, dict):
            return jsonify({"erro": "Há uma entrega inválida na solicitação."}), 400

        concluida = entrega.get("concluida", False)
        if not isinstance(concluida, bool):
            return jsonify({"erro": "O status de uma entrega é inválido."}), 400
        if concluida:
            continue

        identificador = entrega.get("id")
        if not isinstance(identificador, str) or not identificador.strip():
            return jsonify({"erro": "Uma entrega pendente não possui identificador válido."}), 400
        if identificador in ids_vistos:
            return jsonify({"erro": "Há identificadores de entrega duplicados."}), 400
        ids_vistos.add(identificador)

        lat = entrega.get("lat")
        lon = entrega.get("lon")
        if lat is None and lon is None:
            sem_localizacao.append(identificador)
            continue
        if not coordenada_valida(lat, -90, 90) or not coordenada_valida(lon, -180, 180):
            return jsonify({"erro": f"As coordenadas da entrega {identificador} são inválidas."}), 400

        localizadas.append({"id": identificador, "lat": lat, "lon": lon})

    if len(localizadas) < 2:
        return jsonify({
            "erro": "São necessárias pelo menos 2 entregas pendentes com localização.",
        }), 400

    ordem = ordenar_entregas(origem, localizadas)
    entregas_por_id = {entrega["id"]: entrega for entrega in localizadas}
    ponto_atual = origem
    distancia_total = 0

    for identificador in ordem:
        proxima_entrega = entregas_por_id[identificador]
        distancia_total += distancia_em_km(ponto_atual, proxima_entrega)
        ponto_atual = proxima_entrega

    return jsonify({
        "ordem": ordem,
        "sem_localizacao": sem_localizacao,
        "distancia_km": round(distancia_total, 2),
    })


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
                "addressdetails": 1,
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