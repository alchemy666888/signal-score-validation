from config import load_assets, load_config


def test_configuration_is_valid():
    config = load_config()
    weights = config["weights"]["signal_score_weights"]
    assert abs(sum(weights.values()) - 1.0) < 1e-9
    assert len(load_assets()) == 13
