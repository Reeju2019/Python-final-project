from unittest.mock import patch

import pytest
from app import create_app

FORM = {
    "Age": "55",
    "Sex": "M",
    "ChestPainType": "ASY",
    "Cholesterol": "200",
    "FastingBS": "0",
    "MaxHR": "120",
    "ExerciseAngina": "Y",
    "Oldpeak": "1.2",
    "ST_Slope": "Flat",
}


@pytest.fixture
def client():
    """Fixture to create a test client for the Flask app."""
    app = create_app(testing=True)
    return app.test_client()


@pytest.mark.parametrize("prediction, shown", [(1, b"True"), (0, b"False")])
def test_output_shows_prediction(client, prediction, shown):
    """The result page shows what the model predicted."""
    with patch("app.views.predict_risk", return_value=prediction) as predict_risk:
        response = client.post("/output", data=FORM)

    assert response.status_code == 200
    assert shown in response.data
    predict_risk.assert_called_once_with([55, "M", "ASY", 200, 0, 120, "Y", 1.2, "Flat"])


def test_output_missing_values(client):
    """A missing value is an error."""
    data = {key: value for key, value in FORM.items() if key != "ChestPainType"}
    response = client.post("/output", data=data)

    assert response.status_code == 400
    assert response.get_json() == {"error": "Missing value for ChestPainType parameter"}


@pytest.mark.parametrize(
    "key, value",
    [("Sex", "1"), ("ChestPainType", "2"), ("FastingBS", "140"), ("Age", "old"), ("Age", "nan")],
)
def test_output_unknown_values(client, key, value):
    """A value the model does not know is an error, and never a silent guess."""
    response = client.post("/output", data={**FORM, key: value})

    assert response.status_code == 400
    assert key in response.get_json()["error"]
