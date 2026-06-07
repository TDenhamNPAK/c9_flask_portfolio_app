import argparse
import json
import os
import sys
import time

import requests


APIFY_GOOGLE_JOBS_ACTOR_URL = (
    "https://api.apify.com/v2/acts/"
    "apify~google-jobs-scraper/run-sync-get-dataset-items"
)
APOLLO_PEOPLE_SEARCH_URL = "https://api.apollo.io/v1/mixed_people/search"

DEFAULT_SEARCH_QUERIES = [
    "Controller multi-entity Texas",
    "Accounting Manager internal controls",
    "Full Charge Bookkeeper multi-state payroll",
]

EXECUTIVE_TITLES = [
    "CEO",
    "Founder",
    "Chief Executive Officer",
    "COO",
    "Managing Partner",
]


def fetch_job_leads(query, apify_token, max_pages_per_query=1, http_client=requests):
    """Fetch job postings from Apify's Google Jobs scraper."""
    print("Scanning job markets for intent signal: '{}'...".format(query))
    try:
        response = http_client.post(
            APIFY_GOOGLE_JOBS_ACTOR_URL,
            params={"token": apify_token},
            json={
                "queries": query,
                "maxPagesPerQuery": max_pages_per_query,
                "csvFriendlyOutput": False,
            },
            timeout=60,
        )
    except requests.RequestException as error:
        print("Job scraping failed for '{}': {}".format(query, error))
        return []

    if response.status_code not in (200, 201):
        print(
            "Job scraping failed for '{}': HTTP {}".format(
                query, response.status_code
            )
        )
        return []

    try:
        data = response.json()
    except ValueError:
        print("Job scraping failed for '{}': invalid JSON response".format(query))
        return []

    return data if isinstance(data, list) else []


def enrich_company_contact(company_name, apollo_api_key, http_client=requests):
    """Find one executive contact for a company using Apollo."""
    print("Finding decision maker at {} via Apollo...".format(company_name))
    try:
        response = http_client.post(
            APOLLO_PEOPLE_SEARCH_URL,
            json={
                "q_organization_keyword": company_name,
                "organization_num_employees": {"min": 20, "max": 150},
                "person_titles": EXECUTIVE_TITLES,
                "page": 1,
                "per_page": 1,
            },
            headers={
                "Cache-Control": "no-cache",
                "Content-Type": "application/json",
                "X-Api-Key": apollo_api_key,
            },
            timeout=60,
        )
    except requests.RequestException as error:
        print("Apollo lookup failed for '{}': {}".format(company_name, error))
        return None

    if response.status_code != 200:
        print(
            "Apollo lookup failed for '{}': HTTP {}".format(
                company_name, response.status_code
            )
        )
        return None

    try:
        data = response.json()
    except ValueError:
        print(
            "Apollo lookup failed for '{}': invalid JSON response".format(company_name)
        )
        return None

    people = data.get("people") or []
    if not people:
        return None

    person = people[0]
    organization = person.get("organization") or {}
    return {
        "name": person.get("name"),
        "title": person.get("title"),
        "linkedin": person.get("linkedin_url"),
        "email": person.get("email"),
        "company_domain": organization.get("primary_domain"),
    }


def get_job_field(job, *field_names):
    for field_name in field_names:
        value = job.get(field_name)
        if value:
            return value
    return None


def build_pipeline(
    search_queries,
    apify_token,
    apollo_api_key,
    max_pages_per_query=1,
    sleep_seconds=1,
    fetch_jobs=fetch_job_leads,
    enrich_contact=enrich_company_contact,
):
    compiled_leads = []
    seen_companies = set()

    for query in search_queries:
        jobs = fetch_jobs(query, apify_token, max_pages_per_query)

        for job in jobs:
            company_name = get_job_field(job, "companyName", "company", "company_name")
            if not company_name:
                continue

            company_name = company_name.strip()
            if not company_name:
                continue

            normalized_company = company_name.strip().lower()
            if normalized_company in seen_companies:
                continue

            seen_companies.add(normalized_company)

            job_title = get_job_field(job, "title", "jobTitle", "positionName")
            job_url = get_job_field(job, "jobUrl", "url", "applyUrl")
            print(
                "\nFound high-intent match: {} is hiring a {}!".format(
                    company_name, job_title or "matching role"
                )
            )

            contact_info = enrich_contact(company_name, apollo_api_key)
            lead_entry = {
                "company": company_name,
                "intent_job_title": job_title,
                "job_listing_url": job_url,
                "decision_maker_name": "N/A",
                "decision_maker_title": "N/A",
                "linkedin_url": "N/A",
                "email": "N/A",
            }

            if contact_info:
                lead_entry.update(
                    {
                        "decision_maker_name": contact_info.get("name") or "N/A",
                        "decision_maker_title": contact_info.get("title") or "N/A",
                        "linkedin_url": contact_info.get("linkedin") or "N/A",
                        "email": contact_info.get("email") or "N/A",
                    }
                )
                print(
                    "Target located: {} ({})".format(
                        lead_entry["decision_maker_name"],
                        lead_entry["decision_maker_title"],
                    )
                )
            else:
                print(
                    "Could not locate executive contact info for {}".format(
                        company_name
                    )
                )

            compiled_leads.append(lead_entry)
            if sleep_seconds:
                time.sleep(sleep_seconds)

    return compiled_leads


def write_pipeline(leads, output_path):
    with open(output_path, "w") as output_file:
        json.dump(leads, output_file, indent=4)
        output_file.write("\n")


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Generate a Scale+ target pipeline from job-market intent signals."
    )
    parser.add_argument(
        "--query",
        action="append",
        dest="queries",
        help="Job board query to scan. Repeat to provide multiple queries.",
    )
    parser.add_argument(
        "--max-pages-per-query",
        type=int,
        default=1,
        help="Number of Google Jobs result pages to request per query.",
    )
    parser.add_argument(
        "--output",
        default="scale_plus_target_pipeline.json",
        help="Path to write the generated JSON pipeline.",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=1,
        help="Delay between Apollo enrichment calls.",
    )
    return parser.parse_args(argv)


def get_required_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError("Missing required environment variable: {}".format(name))
    return value


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)

    try:
        apify_token = get_required_env("APIFY_TOKEN")
        apollo_api_key = get_required_env("APOLLO_API_KEY")
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1

    leads = build_pipeline(
        search_queries=args.queries or DEFAULT_SEARCH_QUERIES,
        apify_token=apify_token,
        apollo_api_key=apollo_api_key,
        max_pages_per_query=args.max_pages_per_query,
        sleep_seconds=args.sleep_seconds,
    )
    write_pipeline(leads, args.output)

    print(
        "\nPipeline generation complete. Saved {} high-intent targets to {}".format(
            len(leads), args.output
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
