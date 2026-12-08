"""The index updater (design task T-06).

docs/design.md, "Updating the index"; ADR-0004. SPEC.md R-017, R-018,
R-019 and R-047. Most tests give the updater a scripted embedding call, so every path
can be reached; the last ones run it through platform's real library
against platform's fakes (contract C-009).
"""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from portfolio_platform import models
from portfolio_platform_fakes.model_access import ModelAccessFakes

from ask_boris import chunker, updater
from ask_boris.chunker import Source
from ask_boris.store import InMemoryStore

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
MODEL = models.EMBEDDING_MODEL
RATE = 1075  # units per million tokens; any number will do for these tests


def _passages(count: int, commit: str = "a" * 40, synthetic: bool = False, start: int = 1):
    passages = []
    for n in range(start, start + count):
        source = Source(
            kind="repository",
            repository="bok1c4/portfolio-workspace",
            commit=commit,
            path=f"docs/doc{n}.md",
            text=f"# Document {n}\n\n## Part\n\nWords of passage number {n}.\n",
            synthetic=synthetic,
        )
        passages.extend(chunker.chunk(source))
    return passages


@dataclass
class _Usage:
    input_tokens: int
    output_tokens: int
    allowance_amount: float | None
    allowance_measure: str = "workers_ai.unit"


@dataclass
class _Embeddings:
    vectors: tuple
    usage: _Usage
    provider: str = "workers-ai"
    model: str = MODEL


class ScriptedEmbed:
    """Stands in for `models.embed`: records every call, costs `units` a call."""

    def __init__(self, units: float | None = 10.0, fail_on_call: int | None = None, error=None):
        self.calls: list[list[str]] = []
        self.units = units
        self.fail_on_call = fail_on_call
        self.error = error

    def __call__(self, texts):
        if self.fail_on_call == len(self.calls) + 1:
            raise self.error
        self.calls.append(list(texts))
        vectors = tuple((float(len(text)), 1.0, 0.0) for text in texts)
        return _Embeddings(vectors=vectors, usage=_Usage(len(texts) * 20, 0, self.units))

    @property
    def texts(self) -> list[str]:
        return [text for call in self.calls for text in call]


def _update(store, passages, embed, **changes):
    options = {
        "maximum_units": 500,
        "units_per_million_tokens": RATE,
        "now": NOW,
        "batch_size": 4,
        "allow_synthetic": False,
    }
    options.update(changes)
    return updater.update_index(store, passages, embed=embed, **options)


# --- R-018: the version that is written -------------------------------------


def test_r018_an_update_completes_the_version_computed_from_the_passages():
    store, passages, embed = InMemoryStore(), _passages(3), ScriptedEmbed()
    report = _update(store, passages, embed)
    assert report.version == chunker.index_version(passages, MODEL)
    assert store.version_is_complete(report.version) is True
    found = store.search_by_text(report.version, "passage number", limit=10)
    assert sorted(p.passage_hash for p in found) == sorted(p.passage_hash for p in passages)


def test_r018_the_text_that_is_embedded_is_the_passage_under_its_heading_trail():
    store, passages, embed = InMemoryStore(), _passages(1), ScriptedEmbed()
    _update(store, passages, embed)
    assert embed.texts == [passages[0].embedded_text]


def test_r018_an_update_with_no_passages_is_refused():
    with pytest.raises(ValueError):
        _update(InMemoryStore(), [], ScriptedEmbed())


# --- R-019: only what changed is embedded -----------------------------------


def test_r019_an_index_that_matches_the_source_material_makes_no_embedding_call():
    store, passages = InMemoryStore(), _passages(5)
    _update(store, passages, ScriptedEmbed())
    again = ScriptedEmbed()
    report = _update(store, passages, again)
    assert again.calls == []
    assert report.units_used == 0
    assert report.calls == []


def test_r019_only_the_passages_of_a_changed_source_are_embedded():
    store = InMemoryStore()
    _update(store, _passages(5), ScriptedEmbed())
    changed = _passages(4) + _passages(1, start=9)  # document 5 gave way to document 9
    embed = ScriptedEmbed()
    report = _update(store, changed, embed)
    assert embed.texts == [changed[-1].embedded_text]
    assert store.version_is_complete(report.version) is True


def test_r019_the_same_documents_at_a_new_commit_need_no_embedding():
    store = InMemoryStore()
    _update(store, _passages(5), ScriptedEmbed())
    embed = ScriptedEmbed()
    report = _update(store, _passages(5, commit="b" * 40), embed)
    assert embed.calls == []
    assert store.version_is_complete(report.version) is True


def test_r019_texts_are_embedded_in_batches_and_the_same_text_only_once():
    store, embed = InMemoryStore(), ScriptedEmbed()
    passages = _passages(10)
    _update(store, passages + passages[:3], embed, batch_size=4)
    assert [len(call) for call in embed.calls] == [4, 4, 2]
    assert len(set(embed.texts)) == 10


# --- R-019: an update's maximum ---------------------------------------------


def test_r019_an_update_that_has_used_its_maximum_stops_and_fails():
    store, embed = InMemoryStore(), ScriptedEmbed(units=10.0)
    passages = _passages(12)
    with pytest.raises(updater.MaximumReached) as stopped:
        _update(store, passages, embed, maximum_units=20, batch_size=4)
    # Two batches of 10 units reach 20; the third is not started.
    assert len(embed.calls) == 2
    assert stopped.value.units_used == 20
    version = chunker.index_version(passages, MODEL)
    assert store.version_is_complete(version) is False


def test_r019_what_a_stopped_update_embedded_is_kept_so_the_next_needs_less():
    store, passages = InMemoryStore(), _passages(12)
    with pytest.raises(updater.MaximumReached):
        _update(store, passages, ScriptedEmbed(units=10.0), maximum_units=20, batch_size=4)
    assert len(store.text_hashes_without_embedding(MODEL, [p.text_hash for p in passages])) == 4
    embed = ScriptedEmbed(units=10.0)
    report = _update(store, passages, embed, maximum_units=20, batch_size=4)
    assert [len(call) for call in embed.calls] == [4]
    assert report.units_used == 10
    assert store.version_is_complete(report.version) is True


def test_r019_an_update_whose_last_batch_reaches_the_maximum_still_completes():
    store, passages = InMemoryStore(), _passages(8)
    report = _update(store, passages, ScriptedEmbed(units=10.0), maximum_units=20, batch_size=4)
    assert report.units_used == 20
    assert store.version_is_complete(report.version) is True


def test_r019_an_update_passes_its_maximum_by_one_batch_at_most():
    # The maximum is checked before each batch, because a batch's cost is
    # known only after its call. A known bound, stated here so it is no
    # surprise: the batch that crosses the maximum is made and counted, and
    # no batch after it is started.
    store, embed = InMemoryStore(), ScriptedEmbed(units=10.0)
    passages = _passages(12)
    with pytest.raises(updater.MaximumReached) as stopped:
        _update(store, passages, embed, maximum_units=15, batch_size=4)
    assert len(embed.calls) == 2
    assert stopped.value.units_used == 20  # 15, passed by less than one batch of 10
    assert store.version_is_complete(chunker.index_version(passages, MODEL)) is False


def test_r019_a_last_batch_that_passes_the_maximum_still_completes():
    # R-019: "when it would embed more, then it stops". Nothing is left to
    # embed after the last batch, so the version is completed.
    store, passages = InMemoryStore(), _passages(8)
    report = _update(store, passages, ScriptedEmbed(units=10.0), maximum_units=15, batch_size=4)
    assert report.units_used == 20
    assert store.version_is_complete(report.version) is True


def test_r019_where_no_usage_is_reported_the_update_counts_its_own_estimate():
    store, passages, embed = InMemoryStore(), _passages(4), ScriptedEmbed(units=None)
    report = _update(store, passages, embed, batch_size=4)
    characters = sum(len(p.embedded_text) for p in passages)
    assert report.units_used == pytest.approx(characters / 4 * RATE / 1_000_000)
    # The call is still reported as the library gave it, with no amount.
    assert report.calls[0]["allowance_amount"] is None


def test_r019_an_update_reports_every_call_it_made_as_the_library_reported_it():
    store, passages, embed = InMemoryStore(), _passages(6), ScriptedEmbed(units=2.5)
    report = _update(store, passages, embed, batch_size=4)
    assert report.calls == [
        {
            "kind": "embedding",
            "provider": "workers-ai",
            "model": MODEL,
            "fell_back": False,
            "input_tokens": 80,
            "output_tokens": 0,
            "allowance_amount": 2.5,
            "allowance_measure": "workers_ai.unit",
        },
        {
            "kind": "embedding",
            "provider": "workers-ai",
            "model": MODEL,
            "fell_back": False,
            "input_tokens": 40,
            "output_tokens": 0,
            "allowance_amount": 2.5,
            "allowance_measure": "workers_ai.unit",
        },
    ]
    assert report.units_used == 5.0


# --- R-019 and C-009: a refusal or a fault ----------------------------------


@pytest.mark.parametrize(
    "error",
    [
        models.LimitReached("refused", limit="daily"),
        models.NoCapacity("no capacity"),
        models.ModelFault("fault"),
    ],
)
def test_r019_a_refusal_or_fault_stops_the_update_and_is_passed_on_unchanged(error):
    store, passages = InMemoryStore(), _passages(12)
    embed = ScriptedEmbed(fail_on_call=2, error=error)
    with pytest.raises(type(error)) as raised:
        _update(store, passages, embed, batch_size=4)
    assert raised.value is error
    # It does not call again in that run (C-009, rule C009-18), the version is
    # not complete, and the first batch is kept.
    assert len(embed.calls) == 1
    assert store.version_is_complete(chunker.index_version(passages, MODEL)) is False
    assert len(store.text_hashes_without_embedding(MODEL, [p.text_hash for p in passages])) == 8


# --- R-017: synthetic passages ----------------------------------------------


def test_r017_an_update_that_may_not_hold_synthetic_passages_refuses_them():
    store, embed = InMemoryStore(), ScriptedEmbed()
    with pytest.raises(ValueError):
        _update(store, _passages(2) + _passages(1, synthetic=True, start=7), embed)
    assert embed.calls == []


def test_r017_in_development_synthetic_passages_are_written_and_leave_the_version_alone():
    store, real = InMemoryStore(), _passages(2)
    planted = _passages(1, synthetic=True, start=7)
    report = _update(store, real + planted, ScriptedEmbed(), allow_synthetic=True)
    assert report.version == chunker.index_version(real, MODEL)
    found = store.search_by_text(report.version, "passage number", limit=10)
    assert planted[0] in found


# --- one update at a time ----------------------------------------------------


def test_r019_a_second_update_while_one_is_running_is_refused():
    store, passages = InMemoryStore(), _passages(4)

    class EmbedThatStartsAnotherUpdate(ScriptedEmbed):
        def __call__(self, texts):
            with pytest.raises(updater.UpdateInProgress):
                _update(store, passages, ScriptedEmbed())
            return super().__call__(texts)

    report = _update(store, passages, EmbedThatStartsAnotherUpdate())
    assert store.version_is_complete(report.version) is True
    # The lock is free again afterwards, also after an update that failed.
    with pytest.raises(models.NoCapacity):
        _update(
            store,
            _passages(4, start=20),
            ScriptedEmbed(fail_on_call=1, error=models.NoCapacity("no capacity")),
        )
    _update(store, _passages(4, start=20), ScriptedEmbed())


def test_r018_an_update_does_all_its_work_on_one_opened_store():
    # The Postgres store holds one connection, the writer role's, while it
    # is open; the update's lock belongs to that connection (C-011, rules
    # C011-11 and C011-14).
    inner = InMemoryStore()
    events: list[str] = []

    class Watched:
        def __init__(self):
            self.open = False

        @contextmanager
        def opened(self):
            events.append("open")
            self.open = True
            try:
                yield self
            finally:
                self.open = False
                events.append("close")

        def __getattr__(self, name):
            if not self.open:
                events.append(f"{name} while closed")
            return getattr(inner, name)

    report = _update(Watched(), _passages(3), ScriptedEmbed())
    assert inner.version_is_complete(report.version)
    assert events == ["open", "close"]


# --- through platform's library, against platform's fakes (C-009) -----------

BIG_SHARE = {"share.workers-ai": 100_000}


# --- R-047: old index versions are removed -----------------------------------

DAY = timedelta(days=1)


def _version_a_day(store, count: int, first_day: datetime, embed=None) -> list[str]:
    """`count` updates of one passage each, a day apart; the versions in order."""
    embed = embed or ScriptedEmbed()
    versions = []
    for n in range(count):
        report = _update(store, _passages(1, start=100 + n), embed, now=first_day + n * DAY)
        versions.append(report.version)
    return versions


def _held(store) -> set[str]:
    return {record.version for record in store.versions()}


def test_r047_only_the_five_most_recently_completed_versions_remain():
    store = InMemoryStore()
    old = _version_a_day(store, 7, NOW - 30 * DAY)
    report = _update(store, _passages(2), ScriptedEmbed(), now=NOW)
    assert _held(store) == {report.version, *old[-4:]}


def test_r047_five_versions_or_fewer_are_all_kept():
    store = InMemoryStore()
    old = _version_a_day(store, 4, NOW - 30 * DAY)
    report = _update(store, _passages(2), ScriptedEmbed(), now=NOW)
    assert _held(store) == {report.version, *old}


def test_r047_a_version_completed_in_the_last_24_hours_remains_whatever_its_place():
    store = InMemoryStore()
    # Seven versions an hour apart, the last of them an hour ago.
    embed, recent = ScriptedEmbed(), []
    for n in range(7):
        at = NOW - timedelta(hours=7 - n)
        recent.append(_update(store, _passages(1, start=100 + n), embed, now=at).version)
    report = _update(store, _passages(2), embed, now=NOW)
    assert _held(store) == {report.version, *recent}


def test_r047_a_version_completed_just_over_24_hours_ago_has_no_such_protection():
    store, embed = InMemoryStore(), ScriptedEmbed()
    first = _update(store, _passages(1, start=50), embed, now=NOW - timedelta(hours=24, minutes=1))
    second = _update(store, _passages(1, start=51), embed, now=NOW - timedelta(hours=24))
    for n in range(4):
        _update(store, _passages(1, start=60 + n), embed, now=NOW - timedelta(hours=4 - n))
    report = _update(store, _passages(2), embed, now=NOW)
    held = _held(store)
    # Seven versions: the newest five by place, and `second` by its hour.
    assert first.version not in held
    assert second.version in held and report.version in held and len(held) == 6


def test_r047_a_version_a_ready_check_used_in_the_last_7_days_remains():
    store, embed = InMemoryStore(), ScriptedEmbed()
    old = _version_a_day(store, 5, NOW - 30 * DAY, embed)
    store.record_use(old[0], (NOW - 7 * DAY).date())
    store.record_use(old[1], (NOW - 8 * DAY).date())
    between = _update(store, _passages(1, start=200), embed, now=NOW - 2 * DAY)
    # Both were used within 7 days of that update, so six versions remain.
    assert _held(store) == {between.version, *old}
    report = _update(store, _passages(2), embed, now=NOW)
    # The newest five by place, and the oldest by its use 7 days ago. The
    # one used 8 days ago is gone.
    assert _held(store) == {report.version, between.version, *old[2:], old[0]}


def test_r047_what_only_a_removed_version_used_is_gone_and_the_rest_is_whole():
    store, embed = InMemoryStore(), ScriptedEmbed()
    old = _version_a_day(store, 6, NOW - 30 * DAY, embed)
    gone = _passages(1, start=100)  # the passage of the oldest version
    report = _update(store, _passages(2), embed, now=NOW)
    assert old[0] not in _held(store)
    assert store.text_hashes_without_embedding(MODEL, [gone[0].text_hash]) == {gone[0].text_hash}
    assert len(store.search_by_text(report.version, "passage number", limit=10)) == 2
    assert len(store.search_by_text(old[-1], "passage number", limit=10)) == 1


def test_r047_an_update_that_stops_at_its_maximum_removes_no_version():
    store = InMemoryStore()
    old = _version_a_day(store, 7, NOW - 30 * DAY)
    assert _held(store) == set(old[-5:])
    store.write_version("left-over", MODEL, _passages(1, start=100))
    before = _held(store)
    with pytest.raises(updater.MaximumReached):
        _update(store, _passages(12, start=300), ScriptedEmbed(), maximum_units=10)
    assert _held(store) == before


def test_r047_an_update_that_fails_removes_no_version():
    store = InMemoryStore()
    _version_a_day(store, 5, NOW - 30 * DAY)
    store.write_version("left-over", MODEL, _passages(1, start=100))
    before = _held(store)
    with pytest.raises(models.ModelFault):
        _update(
            store,
            _passages(3, start=300),
            ScriptedEmbed(fail_on_call=1, error=models.ModelFault("fault")),
        )
    assert _held(store) == before


def test_r047_an_update_with_nothing_to_complete_removes_no_version():
    # R-047 removes "after it has completed a version"; a version that is
    # already complete is not completed again.
    store, embed = InMemoryStore(), ScriptedEmbed()
    old = _version_a_day(store, 5, NOW - 30 * DAY, embed)
    store.write_version("left-over", MODEL, _passages(1, start=100))
    _update(store, _passages(1, start=104), embed, now=NOW)
    assert _held(store) == {*old, "left-over"}


def test_r047_a_version_that_was_never_completed_is_removed_with_the_old_ones():
    # It is none of the versions R-047 keeps, and no other update can be
    # writing it: this update holds the store.
    store, embed = InMemoryStore(), ScriptedEmbed()
    store.write_version("left-over", MODEL, _passages(1, start=100))
    report = _update(store, _passages(2), embed, now=NOW)
    assert _held(store) == {report.version}


def test_r047_removal_happens_while_the_update_holds_the_store():
    seen = []

    class Watching(InMemoryStore):
        def remove_versions(self, versions):
            with pytest.raises(updater.UpdateInProgress):
                with self.exclusive():
                    pass
            seen.append(sorted(versions))
            super().remove_versions(versions)

    store = Watching()
    old = _version_a_day(store, 6, NOW - 30 * DAY)
    assert seen == [[old[0]]]


def test_r019_through_platforms_library_an_update_embeds_and_completes():
    store, passages = InMemoryStore(), _passages(6)
    with ModelAccessFakes("development", limits=BIG_SHARE) as fakes:
        report = _update(store, passages, models.embed, batch_size=4)
        requests = fakes.gateway.embed_requests()
    assert len(requests) == 2
    assert store.version_is_complete(report.version) is True
    assert [call["kind"] for call in report.calls] == ["embedding", "embedding"]
    assert all(call["model"].endswith("bge-m3") for call in report.calls)
    assert report.units_used > 0


def test_r019_through_platforms_library_a_spent_share_stops_the_update_with_its_refusal():
    store, passages = InMemoryStore(), _passages(6)
    with ModelAccessFakes("development", limits={"share.workers-ai": 0}) as fakes:
        with pytest.raises(models.LimitReached) as raised:
            _update(store, passages, models.embed, batch_size=4)
        assert fakes.gateway.embed_requests() == []
    assert raised.value.limit == "daily"
    assert store.version_is_complete(chunker.index_version(passages, MODEL)) is False


def test_r029_the_updater_embeds_through_platforms_library_by_default():
    assert updater.update_index.__kwdefaults__["embed"] is models.embed


# --- what the report says (the release command's report, S-68) -------------------


def test_r019_the_report_counts_the_texts_embedded():
    store, embed = InMemoryStore(), ScriptedEmbed()
    report = _update(store, _passages(3), embed)
    assert report.embedded == len(embed.texts) == 3
    again = _update(store, _passages(3), ScriptedEmbed())
    assert again.embedded == 0


def test_r047_the_report_names_the_versions_removed():
    store = InMemoryStore()
    old = NOW - timedelta(days=10)
    first = [
        _update(store, _passages(1, start=n), ScriptedEmbed(), now=old + timedelta(minutes=n))
        for n in range(6)
    ]
    report = _update(store, _passages(1, start=100), ScriptedEmbed())
    assert sorted(report.removed) == sorted(r.version for r in first[:2])
    assert _update(store, _passages(1, start=100), ScriptedEmbed()).removed == ()
