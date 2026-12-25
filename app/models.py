import pickle
import numpy as np

# The order in which the model was trained.
FEATURES = [
    "Age",
    "Sex",
    "ChestPainType",
    "Cholesterol",
    "FastingBS",
    "MaxHR",
    "ExerciseAngina",
    "Oldpeak",
    "ST_Slope",
]


def load_preprocessors() -> tuple:
    """
    Load the fitted encoders and scalers from disk.
    Returns:
        tuple: One LabelEncoder per text column and one scaler per number column,
            each in a dictionary with the column name as the key
    """
    with open("./models/preprocessors.pkl", "rb") as f:
        encoders, scalers = pickle.load(f)
    return encoders, scalers


def load_model() -> object:
    """
    Load the pre-trained model from disk.
    Returns:
        sklearn.pipeline.Pipeline: Pre-trained model for prediction
    """
    with open("./models/model_and_data.pkl", "rb") as model_file:
        model, data = pickle.load(model_file)
    return model


def preprocess_input_data(
    input_data: list, encoders: dict, scalers: dict
) -> np.ndarray:
    """
    Prepare input data in the same way as the training data.
    Args:
        input_data (list): One value for each of FEATURES, in that order.
        encoders (dict): Fitted LabelEncoder for each text column.
        scalers (dict): Fitted scaler for each number column that was scaled.
    Returns:
        np.ndarray: Processed input data for model prediction.
    Raises:
        ValueError: If a value is not one that the model knows.
    """
    processed = []
    for feature, value in zip(FEATURES, input_data, strict=True):
        if feature in encoders:
            known = list(encoders[feature].classes_)
            if value not in known:
                raise ValueError(f"{feature} must be one of {', '.join(known)}")
            value = encoders[feature].transform([value])[0]
        else:
            if isinstance(value, str) or not np.isfinite(value):
                raise ValueError(f"{feature} must be a number")
            if feature in scalers:
                value = scalers[feature].transform([[value]])[0][0]
            elif value not in (0, 1):  # FastingBS
                raise ValueError(f"{feature} must be 0 or 1")
        processed.append(value)

    return np.array(processed, dtype=float).reshape(1, -1)


def predict_risk(input_data: list) -> int:
    """
    Make a prediction using the pre-trained model and pre-processors.
    Args:
        input_data (list): List of input features for prediction.
    Returns:
        int: 1 for a risk of heart disease, otherwise 0
    """
    model = load_model()
    encoders, scalers = load_preprocessors()

    prediction = model.predict(preprocess_input_data(input_data, encoders, scalers))
    return int(prediction[0])
