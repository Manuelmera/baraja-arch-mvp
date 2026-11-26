from fastapi.testclient import TestClient
from src.bootstrap import create_app
from src.plugins.rules.apuntado.plugin import ReglaApuntadoPlugin
from src.plugins.rules.clasica.plugin import ReglaClasicaPlugin


def test_clasica_valid_close_4_3_3():
    plugin = ReglaClasicaPlugin()
    hand = [
        "1-P", "1-C", "1-D", "1-T",
        "5-P", "6-P", "7-P",
        "13-P", "13-C", "13-D",
        "9-T",
    ]
    res = plugin.validate_close({"hand": hand})
    assert res.valid is True
    assert len(res.combinations) == 3


def test_apuntado_edge_case_5_points_rejected_and_4_points_accepted():
    plugin = ReglaApuntadoPlugin()
    base_ternas = [
        "2-P", "2-C", "2-D",
        "8-P", "8-C", "8-D",
        "10-P", "11-P", "12-P",
    ]
    invalid_hand = base_ternas + ["5-T", "6-D"]
    res_invalid = plugin.validate_close({"hand": invalid_hand})
    assert res_invalid.valid is False

    valid_hand = base_ternas + ["4-T", "9-D"]
    res_valid = plugin.validate_close({"hand": valid_hand})
    assert res_valid.valid is True
    assert res_valid.leftover_points == 4


def test_apuntado_victory_at_101_points():
    plugin = ReglaApuntadoPlugin()
    res_active = plugin.evaluate_victory({"accumulated_scores": {"u1": 45, "u2": 100}})
    assert res_active.finished is False

    res_over = plugin.evaluate_victory({"accumulated_scores": {"u1": 45, "u2": 101}})
    assert res_over.finished is True
    assert res_over.winner_id == "u1"


def test_api_optimistic_version_conflict(tmp_path):
    db_file = tmp_path / "test_game.db"
    app = create_app(db_url=f"sqlite:///{db_file}")
    client = TestClient(app)

    g = client.post("/games", json={"mode": "CLASICA", "bet": 500, "host_id": "u1", "host_name": "Ana"}).json()
    sid = g["id"]
    client.post(f"/games/{sid}/join", json={"player_id": "u2", "player_name": "Luis"})
    started = client.post(f"/games/{sid}/start").json()

    first_card = started["hands"]["u1"][0]
    ver = started["version"]

    r1 = client.post(f"/games/{sid}/discard", json={"player_id": "u1", "card_id": first_card, "observed_version": ver})
    assert r1.status_code == 200

    r2 = client.post(f"/games/{sid}/discard", json={"player_id": "u1", "card_id": first_card, "observed_version": ver})
    assert r2.status_code == 409
