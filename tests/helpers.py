def assert_valid_abstract_dstt(payload: dict) -> None:
    assert sorted(payload.keys()) == ["abstract_dstt", "meta"]
    assert sorted(payload["meta"].keys()) == ["detail", "model", "status", "version"]
    assert sorted(payload["abstract_dstt"].keys()) == ["segments"]

    segments = payload["abstract_dstt"]["segments"]
    assert isinstance(segments, list)
    assert segments
