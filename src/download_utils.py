import copy
import cloudscraper

from src.achievement_support_utils import supports_achievements
from src.json_utils import save_json
from src.page_mapping_utils import get_sandbox_id
from src.query_achievement_support import to_achievement_support
from src.query_page_mapping import to_page_mapping
from src.query_store_data import to_store_data
from src.store_data_utils import get_page_slugs, get_total_num_store_elements
from src.utils import sort_dict_by_key

MAX_STEP_SIZE = 40
DEFAULT_CHECKPOINT_EVERY = 50


def download_page_slugs(include_dlc=False):
    scraper = cloudscraper.create_scraper()

    dummy_store_data = to_store_data(cursor=0, step=1, scraper=scraper, include_dlc=include_dlc)
    num_elements = get_total_num_store_elements(dummy_store_data)

    page_slugs = []

    for cursor in range(0, num_elements, MAX_STEP_SIZE):
        print(f'Cursor = {cursor}')
        store_data = to_store_data(
            cursor=cursor,
            step=MAX_STEP_SIZE,
            scraper = scraper,
            include_dlc=include_dlc,
        )
        page_slugs += get_page_slugs(store_data)

    return page_slugs


def download_page_mappings(
    page_slugs,
    known_page_mappings=None,
    *,
    checkpoint_fname=None,
    checkpoint_every=DEFAULT_CHECKPOINT_EVERY,
):
    if known_page_mappings is None:
        known_page_mappings = {}

    scraper = cloudscraper.create_scraper()

    page_mappings = copy.deepcopy(known_page_mappings)
    pending_slugs = [
        slug
        for slug in sorted(page_slugs)
        if slug not in page_mappings
    ]
    num_slugs = len(pending_slugs)

    if num_slugs == 0:
        print('All page mappings are already known.')
        return page_mappings

    for i, slug in enumerate(pending_slugs, start=1):
        print(f'[{i}/{num_slugs}] {slug}')

        mapping_data = to_page_mapping(slug, scraper = scraper)
        if mapping_data is not None:
            page_mappings[slug] = get_sandbox_id(mapping_data)

        if checkpoint_fname is not None and i % checkpoint_every == 0:
            save_json(sort_dict_by_key(page_mappings), checkpoint_fname, prettify=True)

    return page_mappings


def download_achievement_support_to_filter_page_mappings(
    page_mappings,
    known_support=None,
    known_checked=None,
    *,
    support_checkpoint_fname=None,
    checked_checkpoint_fname=None,
    checkpoint_every=DEFAULT_CHECKPOINT_EVERY,
):
    if known_support is None:
        known_support = {}
    if known_checked is None:
        known_checked = {}

    scraper = cloudscraper.create_scraper()
    support = copy.deepcopy(known_support)
    checked = copy.deepcopy(known_checked)
    pending_slugs = [
        slug
        for slug in sorted(page_mappings, key=lambda x: (len(x), x))
        if support.get(slug) != page_mappings[slug]
        and checked.get(slug) != page_mappings[slug]
    ]
    num_slugs = len(pending_slugs)

    achievement_support_dict = {}

    if num_slugs == 0:
        print('Achievement support has already been checked for these page mappings.')
        return support, checked

    for i, slug in enumerate(pending_slugs, start=1):
        print(f'[{i}/{num_slugs}] {slug}')

        sandbox_id = page_mappings[slug]

        if sandbox_id not in achievement_support_dict:
            achievement_support_dict[sandbox_id] = to_achievement_support(sandbox_id, scraper=scraper)

        achievement_data = achievement_support_dict[sandbox_id]

        if supports_achievements(achievement_data):
            support[slug] = sandbox_id

        checked[slug] = sandbox_id

        if i % checkpoint_every == 0:
            if support_checkpoint_fname is not None:
                save_json(sort_dict_by_key(support), support_checkpoint_fname, prettify=True)
            if checked_checkpoint_fname is not None:
                save_json(sort_dict_by_key(checked), checked_checkpoint_fname, prettify=True)

    return support, checked
