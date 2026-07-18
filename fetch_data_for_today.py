import logging
from pathlib import Path

from src.data_filters import (
    hide_games_missing_a_stat,
    hide_games_with_buggy_achievements,
    hide_games_with_inconsistent_stats,
    hide_games_with_zero_player,
)
from src.data_utils import (
    load_tracked_page_mappings,
    populate_rating_counts,
    populate_slugs,
)
from src.export_utils import write_markdown_files
from src.fetch_utils import fetch_data_for_several_ids
from src.json_utils import load_json, load_json_failsafe, save_json
from src.time_utils import get_fname_for_today


def main() -> None:
    logging.getLogger('backoff').addHandler(logging.StreamHandler())

    output_fname = get_fname_for_today()
    Path(output_fname).parent.mkdir(parents=True, exist_ok=True)

    sandbox_ids_dict = load_tracked_page_mappings()
    sandbox_ids = list(sandbox_ids_dict.values())
    data = load_json_failsafe(output_fname)
    missing_sandbox_ids = [
        sandbox_id
        for sandbox_id in sandbox_ids
        if sandbox_id not in data
    ]

    if missing_sandbox_ids:
        print('Updating JSON.')
        data = fetch_data_for_several_ids(
            sandbox_ids=sandbox_ids,
            known_data=data,
            checkpoint_fname=output_fname,
        )
        save_json(data, output_fname, prettify=True, indent=2)
        requires_to_update_markdown = True
    else:
        print('Using cached JSON.')
        if Path(output_fname).exists():
            data = load_json(output_fname)
        requires_to_update_markdown = False

    if requires_to_update_markdown:
        print('Updating Markdown.')
        data = populate_slugs(data)
        data = populate_rating_counts(data)
        data = hide_games_missing_a_stat(data)
        data = hide_games_with_inconsistent_stats(data)
        data = hide_games_with_zero_player(data)
        data = hide_games_with_buggy_achievements(data)
        write_markdown_files(data)


if __name__ == '__main__':
    main()
