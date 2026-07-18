import cloudscraper

from src.achievement_utils import summarize_achievement
from src.fields import ACHIEVEMENT_FIELDS, RAW_RATING_FIELDS
from src.json_utils import save_json
from src.query_game_data import to_game_data
from src.retry_utils import has_no_achievement, has_no_rating
from src.utils import create_dummy_dictionary, sort_dict_by_key


def fetch_data_for_single_id(sandbox_id, scraper: cloudscraper.CloudScraper | None = None, *, verbose=True):
    data = {}

    if scraper is None:
        scraper = cloudscraper.create_scraper()

    achievement, game_rating = to_game_data(sandbox_id, scraper=scraper, verbose=verbose)

    if has_no_achievement(achievement):
        if verbose:
            print(f'[achievement] missing data for {sandbox_id}: {achievement}.')
        achievement_summary = create_dummy_dictionary(ACHIEVEMENT_FIELDS)
    else:
        achievement_summary = summarize_achievement(achievement)

    for s in ACHIEVEMENT_FIELDS:
        data[s] = achievement_summary[s]

    if has_no_rating(game_rating):
        if verbose:
            print(f'[rating] missing data for {sandbox_id}.')
        game_rating = create_dummy_dictionary(RAW_RATING_FIELDS)

    for s in RAW_RATING_FIELDS:
        data[s] = game_rating[s]

    return data


def fetch_data_for_several_ids(
    sandbox_ids,
    verbose=True,
    *,
    known_data=None,
    checkpoint_fname=None,
    checkpoint_every=25,
):
    data = dict(known_data or {})
    sandbox_ids = list(dict.fromkeys(sandbox_ids))
    pending_sandbox_ids = [
        sandbox_id
        for sandbox_id in sandbox_ids
        if sandbox_id not in data
    ]
    num_sandbox_ids = len(pending_sandbox_ids)

    if num_sandbox_ids == 0:
        if verbose:
            print('All sandbox IDs have already been fetched.')
        return data

    scraper = cloudscraper.create_scraper()

    for i, sandbox_id in enumerate(pending_sandbox_ids, start=1):
        if verbose:
            print(f"[{i:3}/{num_sandbox_ids}] {sandbox_id}")
        data[sandbox_id] = fetch_data_for_single_id(sandbox_id, scraper=scraper, verbose=verbose)

        if checkpoint_fname is not None and i % checkpoint_every == 0:
            save_json(sort_dict_by_key(data), checkpoint_fname, prettify=True, indent=2)

    return data
