from spvs_check.controls import CHECK_REGISTRY, CONTROL_METADATA, not_automatable_req_ids


def test_all_85_level1_controls_loaded():
    assert len(CONTROL_METADATA) == 85


def test_every_implemented_check_has_metadata():
    for req_id in CHECK_REGISTRY:
        assert req_id in CONTROL_METADATA, f"{req_id} has a check but no metadata row"


def test_not_automatable_plus_implemented_equals_total():
    assert len(not_automatable_req_ids()) + len(CHECK_REGISTRY) == len(CONTROL_METADATA)


def test_operate_stage_has_no_implemented_checks():
    operate_ids = {r for r, m in CONTROL_METADATA.items() if m["stage"] == "Operate"}
    assert operate_ids and operate_ids.isdisjoint(CHECK_REGISTRY)
