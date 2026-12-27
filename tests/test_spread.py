from kalam.domain.models import ChannelSpread, Spread, per_thousand_words, spread_of


def test_spread_counts_videos_channels_sources_and_ranks_top_channels():
    rows = [
        ("Podcast", "a", "auto", 30),
        ("Podcast", "b", "manual", 6),
        ("Explainer", "c", "manual", 4),
        ("Other", "d", "auto", 1),
    ]

    spread = spread_of(rows)

    assert (spread.videos, spread.channels) == (4, 3)
    assert spread.top_channels == (
        ChannelSpread("Podcast", 36, 2),
        ChannelSpread("Explainer", 4, 1),
        ChannelSpread("Other", 1, 1),
    )
    assert spread.by_source == {"auto": 31, "manual": 10}


def test_spread_of_no_hits_is_empty():
    assert spread_of([]) == Spread()


def test_rate_per_thousand_words_normalizes_by_corpus_size():
    assert per_thousand_words(41, 100_000) == 0.41
    assert per_thousand_words(5, 0) == 0.0
