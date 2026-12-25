import numpy as np
import pandas as pd
import pytest
from app import create_app
from app.models import (
    FEATURES,
    load_model,
    load_preprocessors,
    predict_risk,
    preprocess_input_data,
)

PATIENT = {
    "Age": 55,
    "Sex": "M",
    "ChestPainType": "ASY",
    "Cholesterol": 200,
    "FastingBS": 0,
    "MaxHR": 120,
    "ExerciseAngina": "Y",
    "Oldpeak": 1.2,
    "ST_Slope": "Flat",
}


@pytest.fixture(scope="module")
def data():
    """The records that the model was built from."""
    return pd.read_csv("data/heart.csv")


def prepare(row):
    return preprocess_input_data(list(row), *load_preprocessors())[0]


def test_input_is_prepared_like_the_training_data(data):
    """Every column gets its own encoder or scaler, as in the notebook."""
    prepared = np.array([prepare(row) for row in data[FEATURES].values.tolist()])

    for column, feature in enumerate(FEATURES):
        values = prepared[:, column]
        if feature in ("Age", "Cholesterol", "MaxHR"):
            assert values.mean() == pytest.approx(0, abs=1e-9)
            assert values.std() == pytest.approx(1)
        elif feature == "Oldpeak":
            assert (values.min(), values.max()) == (0, 1)
        elif feature == "FastingBS":
            assert list(values) == list(data[feature])
        else:
            assert list(values) == list(data[feature].astype("category").cat.codes)


def test_model_tells_patients_apart(data):
    """The app once answered "no risk" for every single record."""
    prepared = np.array([prepare(row) for row in data[FEATURES].values.tolist()])
    accuracy = (load_model().predict(prepared) == data["HeartDisease"]).mean()

    assert accuracy > 0.8


@pytest.mark.parametrize(
    "feature, other", [("Sex", "F"), ("ChestPainType", "ATA"), ("ExerciseAngina", "N"), ("ST_Slope", "Up")]
)
def test_text_answers_count(feature, other):
    """Each choice in the form reaches the model."""
    assert (prepare(PATIENT.values()) != prepare({**PATIENT, feature: other}.values())).any()


def test_predictions():
    healthy = {**PATIENT, "Age": 35, "Sex": "F", "ChestPainType": "ATA", "MaxHR": 175}
    healthy.update(ExerciseAngina="N", Oldpeak=0, ST_Slope="Up")

    assert predict_risk(list(PATIENT.values())) == 1
    assert predict_risk(list(healthy.values())) == 0


def test_form_offers_only_known_choices():
    """The form and the encoders use the same words."""
    page = create_app(testing=True).test_client().get("/predict").get_data(as_text=True)
    encoders, _ = load_preprocessors()

    for feature in set(encoders) & set(FEATURES):
        for choice in encoders[feature].classes_:
            assert f'value="{choice}"' in page
