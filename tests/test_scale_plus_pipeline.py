import unittest

import scale_plus_pipeline


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.payload = payload

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


class FakeHttpClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append({"url": url, "kwargs": kwargs})
        return self.response


class ScalePlusPipelineTest(unittest.TestCase):
    def test_fetch_job_leads_returns_items_for_successful_response(self):
        http_client = FakeHttpClient(
            FakeResponse(201, [{"companyName": "Acme Co", "title": "Controller"}])
        )

        jobs = scale_plus_pipeline.fetch_job_leads(
            "Controller Texas",
            "apify-token",
            max_pages_per_query=2,
            http_client=http_client,
        )

        self.assertEqual([{"companyName": "Acme Co", "title": "Controller"}], jobs)
        request_payload = http_client.calls[0]["kwargs"]["json"]
        self.assertEqual("Controller Texas", request_payload["queries"])
        self.assertEqual(2, request_payload["maxPagesPerQuery"])

    def test_enrich_company_contact_uses_first_person_result(self):
        http_client = FakeHttpClient(
            FakeResponse(
                200,
                {
                    "people": [
                        {
                            "name": "Jane Founder",
                            "title": "CEO",
                            "linkedin_url": "https://linkedin.example/jane",
                            "email": "jane@example.com",
                            "organization": {"primary_domain": "example.com"},
                        }
                    ]
                },
            )
        )

        contact = scale_plus_pipeline.enrich_company_contact(
            "Example Co", "apollo-key", http_client=http_client
        )

        self.assertEqual("Jane Founder", contact["name"])
        self.assertEqual("CEO", contact["title"])
        self.assertEqual("example.com", contact["company_domain"])
        request_headers = http_client.calls[0]["kwargs"]["headers"]
        self.assertEqual("apollo-key", request_headers["X-Api-Key"])

    def test_build_pipeline_deduplicates_companies_case_insensitively(self):
        fetch_calls = []
        enrich_calls = []

        def fetch_jobs(query, apify_token, max_pages_per_query):
            fetch_calls.append((query, apify_token, max_pages_per_query))
            return [
                {
                    "companyName": "Acme Co",
                    "title": "Controller",
                    "jobUrl": "https://jobs.example/acme",
                },
                {
                    "companyName": " acme co ",
                    "title": "Accounting Manager",
                    "jobUrl": "https://jobs.example/acme-duplicate",
                },
            ]

        def enrich_contact(company_name, apollo_api_key):
            enrich_calls.append((company_name, apollo_api_key))
            return {
                "name": "Pat Owner",
                "title": "Founder",
                "linkedin": None,
                "email": "pat@example.com",
            }

        leads = scale_plus_pipeline.build_pipeline(
            ["Controller Texas"],
            "apify-token",
            "apollo-key",
            max_pages_per_query=1,
            sleep_seconds=0,
            fetch_jobs=fetch_jobs,
            enrich_contact=enrich_contact,
        )

        self.assertEqual(1, len(leads))
        self.assertEqual("Acme Co", leads[0]["company"])
        self.assertEqual("Pat Owner", leads[0]["decision_maker_name"])
        self.assertEqual("N/A", leads[0]["linkedin_url"])
        self.assertEqual([("Acme Co", "apollo-key")], enrich_calls)
        self.assertEqual([("Controller Texas", "apify-token", 1)], fetch_calls)


if __name__ == "__main__":
    unittest.main()
