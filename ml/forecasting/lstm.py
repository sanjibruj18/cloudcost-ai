"""LSTM forecaster with the same interface as the other models.

One-step-ahead evaluation: the network is trained on the training period only. To predict
day t it looks at the ACTUAL costs of the `window` days before t (taken from the training
tail and from the lag_1 column of the rows it is given), plus the weekday and month of
day t. The cost of day t itself is never used. This is the same information the Linear
Regression and SARIMA models receive, so the comparison is fair.

Early stopping: inside fit(), the last 15% of the training samples are held back, and
training stops when the error on that part stops improving. The test period is never seen.
"""
import os

# These settings must be made BEFORE TensorFlow is imported.
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")   # more repeatable numbers
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")    # hide routine info messages

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import tensorflow as tf  # noqa: E402

from ml.forecasting.models import TARGET  # noqa: E402

tf.config.experimental.enable_op_determinism()

N_CALENDAR = 17        # 6 weekday columns (Tuesday..Sunday) + 11 month columns (February..December)
MIN_SAMPLES = 30       # training samples needed on top of the window


def calendar_matrix(day_of_week, month) -> np.ndarray:
    """0/1 indicator columns for weekday and month (Monday and January are the reference)."""
    weekday = np.asarray(day_of_week)
    months = np.asarray(month)
    columns = [(weekday == d) for d in range(1, 7)] + [(months == m) for m in range(2, 13)]
    return np.column_stack(columns).astype(np.float32)


def make_windows(values: np.ndarray, window: int, count: int) -> np.ndarray:
    """`count` windows of `window` consecutive values, shape (count, window, 1)."""
    windows = np.stack([values[i:i + window] for i in range(count)]).astype(np.float32)
    return windows[:, :, None]


class LstmForecaster:
    """A small LSTM that predicts the next day's cost from the previous `window` days."""

    def __init__(self, window=14, units=16, name=None, seed=42, max_epochs=200,
                 patience=15, validation_fraction=0.15, batch_size=32):
        if window < 2:
            raise ValueError("window must be at least 2.")
        if units < 1:
            raise ValueError("units must be at least 1.")
        if not 0 < validation_fraction < 0.5:
            raise ValueError("validation_fraction must be between 0 and 0.5.")
        if max_epochs < 1 or patience < 1 or batch_size < 1:
            raise ValueError("max_epochs, patience and batch_size must be at least 1.")
        self.window = window
        self.units = units
        self.name = name or f"lstm_{units}"
        self.seed = seed
        self.max_epochs = max_epochs
        self.patience = patience
        self.validation_fraction = validation_fraction
        self.batch_size = batch_size
        self._model = None
        self._tail = None
        self._last_date = None
        self._last_value = None
        self.mean_ = None
        self.std_ = None
        self.n_fit_samples = 0
        self.n_holdout_samples = 0
        self.epochs_run = None
        self.best_epoch = None
        self.holdout_mae_usd = None

    def _build(self):
        past = tf.keras.layers.Input(shape=(self.window, 1), name="past_costs")
        calendar = tf.keras.layers.Input(shape=(N_CALENDAR,), name="calendar")
        x = tf.keras.layers.LSTM(self.units)(past)
        x = tf.keras.layers.Concatenate()([x, calendar])
        x = tf.keras.layers.Dense(8, activation="relu")(x)
        output = tf.keras.layers.Dense(1)(x)
        model = tf.keras.Model([past, calendar], output)
        model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=0.005), loss="mae")
        return model

    def fit(self, train: pd.DataFrame) -> "LstmForecaster":
        if TARGET not in train.columns:
            raise ValueError(f"The training table needs the target column '{TARGET}'.")
        missing = [c for c in ("date", "day_of_week", "month") if c not in train.columns]
        if missing:
            raise ValueError(f"Missing column(s): {', '.join(missing)}")
        values = train[TARGET].to_numpy(dtype=float)
        if len(values) < self.window + MIN_SAMPLES:
            raise ValueError(f"At least {self.window + MIN_SAMPLES} training rows are required.")

        # scaling uses the training data only
        self.mean_ = float(values.mean())
        self.std_ = float(values.std()) or 1.0
        scaled = (values - self.mean_) / self.std_

        count = len(values) - self.window
        x_past = make_windows(scaled, self.window, count)
        x_calendar = calendar_matrix(train["day_of_week"].to_numpy()[self.window:],
                                     train["month"].to_numpy()[self.window:])
        y = scaled[self.window:].astype(np.float32)

        # the LAST part of the samples is held back for early stopping (chronological, no shuffling across it)
        n_holdout = max(1, int(round(count * self.validation_fraction)))
        n_fit = count - n_holdout
        self.n_fit_samples, self.n_holdout_samples = n_fit, n_holdout

        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(self.seed)
        model = self._build()
        stop = tf.keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=self.patience, restore_best_weights=True)
        history = model.fit(
            [x_past[:n_fit], x_calendar[:n_fit]], y[:n_fit],
            validation_data=([x_past[n_fit:], x_calendar[n_fit:]], y[n_fit:]),
            epochs=self.max_epochs, batch_size=self.batch_size,
            shuffle=True, callbacks=[stop], verbose=0,
        )
        val_loss = history.history["val_loss"]
        self.epochs_run = len(val_loss)
        self.best_epoch = int(np.argmin(val_loss)) + 1
        self.holdout_mae_usd = float(min(val_loss)) * self.std_

        self._model = model
        self._tail = values[-self.window:].copy()
        self._last_date = pd.Timestamp(train["date"].iloc[-1])
        self._last_value = float(values[-1])
        return self

    def _check_follows_training(self, features: pd.DataFrame) -> None:
        message = "The rows to predict must be consecutive days that directly follow the training period."
        if len(features) == 0:
            raise ValueError(message)
        dates = pd.to_datetime(features["date"]).reset_index(drop=True)
        if dates.iloc[0] != self._last_date + pd.Timedelta(days=1):
            raise ValueError(message)
        if len(dates) > 1 and not (dates.diff().dropna() == pd.Timedelta(days=1)).all():
            raise ValueError(message)
        if not np.isclose(float(features["lag_1"].iloc[0]), self._last_value):
            raise ValueError(message)

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        if self._model is None:
            raise RuntimeError("Call fit() before predict().")
        missing = [c for c in ("date", "lag_1", "day_of_week", "month") if c not in features.columns]
        if missing:
            raise ValueError(f"Missing column(s): {', '.join(missing)}")
        self._check_follows_training(features)
        n = len(features)
        # lag_1 of row i is the actual cost of the day before row i. The first row's window is the
        # stored training tail; row i's window ends with lag_1[i]. The last row's own cost is never needed.
        known = features["lag_1"].to_numpy(dtype=float)[1:]
        history = np.concatenate([self._tail, known])
        scaled = (history - self.mean_) / self.std_
        x_past = make_windows(scaled, self.window, n)
        x_calendar = calendar_matrix(features["day_of_week"].to_numpy(), features["month"].to_numpy())
        output = self._model.predict([x_past, x_calendar], batch_size=256, verbose=0)
        return output.reshape(-1).astype(float) * self.std_ + self.mean_

    def summary_row(self) -> dict:
        """Settings and training information for reports."""
        if self._model is None:
            raise RuntimeError("Call fit() before summary_row().")
        return {
            "model": self.name,
            "window": self.window,
            "units": self.units,
            "epochs_run": self.epochs_run,
            "best_epoch": self.best_epoch,
            "holdout_mae_usd": self.holdout_mae_usd,
        }


def candidate_lstm_models() -> dict:
    """LSTM candidates: two sizes, chosen between on the validation slice."""
    return {
        "lstm_16": LstmForecaster(window=14, units=16, name="lstm_16"),
        "lstm_32": LstmForecaster(window=14, units=32, name="lstm_32"),
    }