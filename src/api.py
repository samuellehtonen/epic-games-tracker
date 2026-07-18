import backoff
import cloudscraper
import requests

TIMEOUT_IN_SECONDS = 10
GRAPHQL_API_URL = "https://store.epicgames.com/graphql"
MAX_EXCEPTION_TRIES = 5
MAX_BAD_RESPONSE_TRIES = 3


def send_post_request_to_api(json_data, scraper: cloudscraper.CloudScraper | None = None, *, verbose=True):
    if scraper is None:
        scraper = cloudscraper.create_scraper()
    r = to_response(json_data, scraper=scraper)
    return to_data(r, verbose=verbose)


@backoff.on_exception(
    backoff.expo,
    requests.exceptions.RequestException,
    max_tries=MAX_EXCEPTION_TRIES,
    jitter=backoff.full_jitter,
)
@backoff.on_predicate(
    backoff.expo,
    lambda r: not r.ok,
    max_tries=MAX_BAD_RESPONSE_TRIES,
    jitter=backoff.full_jitter,
)
def to_response(json_data, scraper: cloudscraper.CloudScraper | None = None):
    if scraper is None:
        scraper = cloudscraper.create_scraper()
    return scraper.post(GRAPHQL_API_URL, json=json_data, timeout=TIMEOUT_IN_SECONDS)


def to_data(response, verbose=True):
    if response.ok:
        data = response.json()
    else:
        data = None
        if verbose:
            print(f"Status code = {response.status_code}")
    return data
