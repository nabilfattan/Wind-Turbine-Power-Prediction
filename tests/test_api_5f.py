"""Jalankan dari root dengan python -m unittest discover -s tests -p test_api_5f.py"""
import io
import json
import math
import unittest
from unittest.mock import patch

from api import predict

BASE = dict(kecepatan=10, arah=90, bulan=5)


def request(data=BASE, method="POST", content_type="application/json"):
    body = data if isinstance(data, bytes) else json.dumps(data).encode()
    env = {"wsgi.input": io.BytesIO(body), "REQUEST_METHOD": method,
           "CONTENT_TYPE": content_type, "CONTENT_LENGTH": str(len(body)),
           "PATH_INFO": "/api/predict"}
    status = []
    payload = b"".join(predict.app(env, lambda s, headers: status.append(s)))
    return int(status[0][:3]), json.loads(payload)


class ApiTest(unittest.TestCase):
    def test_prediction(self):
        for v, a, m, power in [(10, 90, 5, 2234.55), (8.3, 254, 5, 1517.91),
                               (10, 90, 12, 2432.95), (10, 0, 5, 2464.73)]:
            code, data = request(dict(kecepatan=v, arah=a, bulan=m))
            self.assertEqual(code, 200)
            self.assertEqual(round(data["daya"], 2), power)
            self.assertEqual(len(data["kurva"]), 251)
            self.assertTrue(all(map(math.isfinite, data["kurva"])))
            self.assertEqual(data["daya"], data["kurva"][round(v * 10)])
            self.assertEqual(data["persen"], data["daya"] / 3600 * 100)

    def test_batas(self):
        for v in [0, 25]:
            code, north = request(dict(BASE, kecepatan=v, arah=0, bulan=1))
            self.assertEqual(code, 200)
            self.assertEqual(north["indeks"], v * 10)
            self.assertEqual((code, north), request(dict(BASE, kecepatan=v, arah=360, bulan=1)))

    def test_input(self):
        for key, invalid in {
            "bulan": [0, 13, 1.2, True, None],
            "kecepatan": [-0.1, 25.1, 8.33, "10", True, None, float("nan")],
            "arah": [-1, 361, 2.1, False, "90"],
        }.items():
            for value in invalid:
                with self.subTest(key=key, value=value):
                    self.assertEqual(request({**BASE, key: value})[0], 422)
        for data in [{}, [], None, {**BASE, "debug": 1}]:
            self.assertEqual(request(data)[0], 422)

    def test_http(self):
        self.assertEqual(request(method="GET")[0], 405)
        self.assertEqual(request(content_type="text/plain")[0], 415)
        self.assertEqual(request(b"{}" * 513)[0], 413)
        self.assertEqual(request(b"{bad")[0], 400)
        self.assertEqual(request(b"")[0], 400)

    def test_unavailable(self):
        with patch.object(predict, "curve", side_effect=OSError("model")), self.assertLogs(level="ERROR"):
            code, result = request()
        self.assertEqual(code, 503)
        self.assertNotIn("daya", result)


if __name__ == "__main__":
    unittest.main()
