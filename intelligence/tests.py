import json

from unittest.mock import patch

from urllib.error import HTTPError

from django.test import (
    SimpleTestCase,
    TestCase,
    override_settings
)

from django.core.cache import cache

from django.urls import reverse

from django.contrib.auth import (
    get_user_model
)

from .services import (
    indicators,
    generate
)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": (
                "django.core.cache.backends."
                "locmem.LocMemCache"
            ),

            "LOCATION": "asas-test",
        }
    }
)
class AssistantTests(SimpleTestCase):

    def setUp(self):

        cache.clear()

        env = patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "fake"}
        )

        env.start()

        self.addCleanup(env.stop)


    def test_route(self):

        self.assertTrue(
            reverse("intelligence:assistant")
        )


    def test_privacy(self):

        stats = indicators({

            "sales_count": 0,

            "inventory": {
                "total_available": 38
            },

            "customer_name": "SENSITIVE",

            "revenue": 100

        })

        self.assertEqual(
            stats["vendas_mes"],
            0
        )

        self.assertEqual(
            stats["unidades_disponiveis"],
            38
        )

        self.assertNotIn(
            "SENSITIVE",
            str(stats)
        )

        self.assertNotIn(
            "100",
            str(stats)
        )


    @patch.dict(
        "os.environ",
        {"GEMINI_API_KEY": ""}
    )
    @patch("intelligence.services.urlopen")
    def test_without_key(self, api):

        answer, error = generate(
            1,
            "Olá",
            {}
        )

        self.assertEqual(answer, "")

        self.assertTrue(error)

        api.assert_not_called()


    @patch("intelligence.services.urlopen")
    def test_response(self, api):

        api.return_value.__enter__.return_value.read.return_value = json.dumps({

            "candidates": [

                {
                    "finishReason": "STOP",

                    "content": {

                        "parts": [
                            {"text": "Resposta teste"}
                        ]

                    }

                }

            ]

        })

        result = generate(
            1,
            "Olá",
            {}
        )

        self.assertEqual(
            result,
            ("Resposta teste", "")
        )

        self.assertNotIn(
            b"fake",
            api.call_args.args[0].data
        )

        self.assertTrue(
            generate(1, "Outra pergunta", {})[1]
        )

        api.assert_called_once()


    @patch("intelligence.services.urlopen")
    def test_quota(self, api):

        api.side_effect = HTTPError(
            "test",
            429,
            "Quota",
            {},
            None
        )

        answer, error = generate(
            1,
            "Olá",
            {}
        )

        self.assertIn(
            "Cota",
            error
        )


    @patch("intelligence.services.urlopen")
    def test_timeout(self, api):

        api.side_effect = TimeoutError()

        answer, error = generate(
            1,
            "Olá",
            {}
        )

        self.assertTrue(error)



class AssistantAccessTests(TestCase):

    def setUp(self):

        self.url = reverse(
            "intelligence:assistant"
        )

        self.user = (
            get_user_model()
            .objects.create_user(
                username="owner-test",
                role="owner"
            )
        )


    def test_auth_required(self):

        response = self.client.get(
            self.url
        )

        self.assertEqual(
            response.status_code,
            302
        )


    def test_operator_denied(self):

        user = (
            get_user_model()
            .objects.create_user(
                username="operator-test",
                role="operator"
            )
        )

        self.client.force_login(user)

        response = self.client.get(
            self.url
        )

        self.assertEqual(
            response.status_code,
            403
        )


    @patch.dict(
        "os.environ",
        {"ASAS_SHARE_COUNTS": "0"}
    )
    @patch(
        "intelligence.views.generate",
        return_value=("Sugestão teste", "")
    )
    def test_post_and_privacy(self, generator):

        self.client.force_login(
            self.user
        )

        response = self.client.post(

            self.url,

            {
                "task": "dia",
                "share": "on"
            },

            follow=True

        )

        self.assertContains(
            response,
            "Sugestão teste"
        )

        self.assertEqual(
            generator.call_args.args[2],
            {}
        )


    def test_guide_and_bom(self):

        self.client.force_login(
            self.user
        )

        self.assertEqual(

            self.client.get(
                reverse("core:guide")
            ).status_code,

            200

        )

        self.assertEqual(

            self.client.get(
                reverse("production:bom_create")
            ).status_code,

            200

        )