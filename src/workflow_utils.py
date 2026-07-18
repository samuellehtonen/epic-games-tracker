from pathlib import Path
from time import time

from src.data_utils import (
    ACHIEVEMENT_SUPPORT_CHECKED_FNAME,
    PAGE_MAPPINGS_FNAME,
    SANDBOX_IDS_FNAME,
    load_all_page_mappings,
    load_checked_achievement_support,
    load_tracked_page_mappings,
)
from src.download_utils import (
    download_achievement_support_to_filter_page_mappings,
    download_page_mappings,
)
from src.json_utils import save_json
from src.page_mapping_utils import filter_page_mappings_based_on_slugs
from src.utils import extract_list_difference, sort_dict_by_key


def update_all_page_mappings(page_slugs, known_page_mappings=None):
    if known_page_mappings is None:
        known_page_mappings = load_all_page_mappings()

    page_mappings = download_page_mappings(
        page_slugs,
        known_page_mappings=known_page_mappings,
        checkpoint_fname=PAGE_MAPPINGS_FNAME,
    )
    save_json(sort_dict_by_key(page_mappings), PAGE_MAPPINGS_FNAME, prettify=True)

    new_game_slugs = extract_list_difference(page_mappings, known_page_mappings)

    return new_game_slugs


def _is_fresh(fname, max_age_days):
    if max_age_days is None:
        return True
    path = Path(fname)
    if not path.exists():
        return False
    max_age_seconds = max_age_days * 24 * 60 * 60
    return (time() - path.stat().st_mtime) <= max_age_seconds


def update_tracked_page_mappings(page_slugs, known_page_mappings=None, *, checked_max_age_days=None):
    if known_page_mappings is None:
        known_page_mappings = load_all_page_mappings()

    page_mappings_of_interest = filter_page_mappings_based_on_slugs(
        known_page_mappings,
        page_slugs,
    )

    known_support = load_tracked_page_mappings()
    known_checked = load_checked_achievement_support()
    if not _is_fresh(ACHIEVEMENT_SUPPORT_CHECKED_FNAME, checked_max_age_days):
        print('Achievement support check cache is stale; rechecking unsupported games.')
        known_checked = {}

    sandbox_ids_dict, checked_support = download_achievement_support_to_filter_page_mappings(
        page_mappings_of_interest,
        known_support=known_support,
        known_checked=known_checked,
        support_checkpoint_fname=SANDBOX_IDS_FNAME,
        checked_checkpoint_fname=ACHIEVEMENT_SUPPORT_CHECKED_FNAME,
    )
    save_json(sort_dict_by_key(sandbox_ids_dict), SANDBOX_IDS_FNAME, prettify=True)
    save_json(sort_dict_by_key(checked_support), ACHIEVEMENT_SUPPORT_CHECKED_FNAME, prettify=True)

    new_tracked_game_slugs = extract_list_difference(sandbox_ids_dict, known_support)

    return new_tracked_game_slugs
