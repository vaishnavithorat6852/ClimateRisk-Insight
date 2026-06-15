import os

import unittest

from bs4 import BeautifulSoup

from app import app, get_sqlite_conn, USE_MONGO, mongo_db


class ClimateRiskSecurityTestCase(unittest.TestCase):
    def setUp(self):
        os.environ["FLASK_ENV"] = "testing"
        os.environ["SECRET_KEY"] = "testing_secret_key_12345"
        self.app = app
        self.app.config["TESTING"] = True
        self.app.config["WTF_CSRF_ENABLED"] = True
        self.client = self.app.test_client()
        self._db_cleanup()

    def tearDown(self):
        self._db_cleanup()

    def _db_cleanup(self):
        test_username = "test_sec_user"
        if USE_MONGO and mongo_db is not None:
            try:
                mongo_db.users.delete_many({"username": test_username})
                mongo_db.assessments.delete_many({"username": test_username})
            except Exception as e:
                print(f"Mongo cleanup error: {e}")
        else:
            try:
                conn = get_sqlite_conn()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM users WHERE username = ?", (test_username,))
                cursor.execute(
                    "DELETE FROM assessments WHERE username = ?", (test_username,)
                )
                conn.commit()
                conn.close()
            except Exception as e:
                print(f"SQLite cleanup error: {e}")

    def _get_csrf_token(self, url):
        response = self.client.get(url)
        soup = BeautifulSoup(response.data, "html.parser")
        csrf_input = soup.find("input", {"name": "csrf_token"})
        if csrf_input:
            return csrf_input["value"]
        csrf_meta = soup.find("meta", {"name": "csrf-token"})
        if csrf_meta:
            return csrf_meta["content"]
        return None

    def test_csrf_protection_enforced(self):
        response = self.client.post(
            "/register",
            data={
                "username": "test_sec_user",
                "email": "test_sec_user@example.com",
                "password": "validpassword123",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"CSRF token", response.data or b"")
        response = self.client.post(
            "/login",
            data={"username_or_email": "test_sec_user", "password": "validpassword123"},
        )
        self.assertEqual(response.status_code, 400)

    def test_security_headers_present(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        headers = response.headers
        self.assertIn("Content-Security-Policy", headers)
        self.assertIn("X-Frame-Options", headers)
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertIn("X-Content-Type-Options", headers)
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("Referrer-Policy", headers)
        self.assertEqual(headers["Referrer-Policy"], "strict-origin-when-cross-origin")

    def test_session_cookie_security(self):
        csrf_token = self._get_csrf_token("/login")
        self.assertIsNotNone(csrf_token)
        response = self.client.post(
            "/register",
            data={
                "csrf_token": csrf_token,
                "username": "test_sec_user",
                "email": "test_sec_user@example.com",
                "password": "validpassword123",
            },
        )
        self.assertEqual(response.status_code, 200)
        set_cookie = response.headers.get("Set-Cookie", "")
        self.assertIsNotNone(set_cookie, "Set-Cookie header not found.")
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=Lax", set_cookie)

    def test_user_registration_input_validation(self):
        csrf_token = self._get_csrf_token("/login")
        self.assertIsNotNone(csrf_token)
        response = self.client.post(
            "/register",
            data={
                "csrf_token": csrf_token,
                "username": "test!user",
                "email": "test@example.com",
                "password": "validpassword123",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Username must be 3-30 characters long", response.data)
        response = self.client.post(
            "/register",
            data={
                "csrf_token": csrf_token,
                "username": "test_sec_user",
                "email": "invalidemail.com",
                "password": "validpassword123",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Please enter a valid email address", response.data)
        response = self.client.post(
            "/register",
            data={
                "csrf_token": csrf_token,
                "username": "test_sec_user",
                "email": "test_sec_user@example.com",
                "password": "123",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Password must be between 6 and 128 characters", response.data)

    def test_appraisal_input_validation(self):
        csrf_token = self._get_csrf_token("/login")
        self.client.post(
            "/register",
            data={
                "csrf_token": csrf_token,
                "username": "test_sec_user",
                "email": "test_sec_user@example.com",
                "password": "validpassword123",
            },
        )
        csrf_token_assess = self._get_csrf_token("/assess")
        self.assertIsNotNone(csrf_token_assess)
        response = self.client.post(
            "/assess",
            data={
                "csrf_token": csrf_token_assess,
                "company_name": "Test Company",
                "location": "Coastal",
                "industry": "Manufacturing",
                "revenue": "-1000",
                "renewable_energy": "30",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Revenue cannot be negative", response.data)
        response = self.client.post(
            "/assess",
            data={
                "csrf_token": csrf_token_assess,
                "company_name": "Test Company",
                "location": "Coastal",
                "industry": "Manufacturing",
                "revenue": "50000",
                "renewable_energy": "150",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"Renewable Energy percentage must be between 0 and 100", response.data
        )
        response = self.client.post(
            "/assess",
            data={
                "csrf_token": csrf_token_assess,
                "company_name": "Test Company",
                "location": "Mars",
                "industry": "Manufacturing",
                "revenue": "50000",
                "renewable_energy": "30",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid location exposure selection", response.data)
        response = self.client.post(
            "/assess",
            data={
                "csrf_token": csrf_token_assess,
                "company_name": "Test Company",
                "location": "Coastal",
                "industry": "Time Travel",
                "revenue": "50000",
                "renewable_energy": "30",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid industry sector classification", response.data)
        response = self.client.post(
            "/assess",
            data={
                "csrf_token": csrf_token_assess,
                "company_name": "Secure Corp",
                "location": "Coastal",
                "industry": "Manufacturing",
                "revenue": "12000000",
                "renewable_energy": "60",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Climate Risk Assessment completed successfully", response.data)


if __name__ == "__main__":
    unittest.main()
