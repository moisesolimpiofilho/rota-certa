import unittest

from app import app


class OtimizacaoRotaTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_orders_pending_deliveries_from_current_location(self):
        response = self.client.post(
            "/api/rota/otimizar",
            json={
                "origem": {"lat": 0, "lon": 0},
                "entregas": [
                    {"id": "concluida", "lat": 0, "lon": 0, "concluida": True},
                    {"id": "longe", "lat": 0, "lon": 2, "concluida": False},
                    {"id": "perto", "lat": 0, "lon": 1, "concluida": False},
                    {"id": "mais-longe", "lat": 0, "lon": 3, "concluida": False},
                ],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json,
            {
                "ordem": ["perto", "longe", "mais-longe"],
                "sem_localizacao": [],
                "distancia_km": 333.58,
            },
        )

    def test_ignores_completed_deliveries_and_reports_pending_without_location(self):
        response = self.client.post(
            "/api/rota/otimizar",
            json={
                "origem": {"lat": 0, "lon": 0},
                "entregas": [
                    {"id": "a", "lat": 0, "lon": 1, "concluida": False},
                    {"id": "b", "lat": 0, "lon": 2, "concluida": False},
                    {"id": "sem-localizacao", "concluida": False},
                    {"id": "concluida", "concluida": True},
                ],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["ordem"], ["a", "b"])
        self.assertEqual(response.json["sem_localizacao"], ["sem-localizacao"])
        self.assertEqual(response.json["distancia_km"], 222.39)

    def test_rejects_invalid_current_location(self):
        response = self.client.post(
            "/api/rota/otimizar",
            json={
                "origem": {"lat": 91, "lon": 0},
                "entregas": [],
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("localização atual", response.json["erro"])


if __name__ == "__main__":
    unittest.main()
