"""
FORECASTING (SRS FR-6..FR-9)

For now simple baseline forecasters (FR-8). A GNN (FR-7, e.g. STGCN) will be added later with the same interface:
    forecaster.predict(history) -> {segment_id: speed one control period ahead (km/h)}
history: {segment_id: [period mean speeds, newest last]}
"""


class Persistence:
    """Tomorrow like today: forecast = last measurement."""
    name = "persistence"

    def predict(self, history):
        return {s: h[-1] for s, h in history.items() if h}


class DampedTrend:
    """Forecaster of the earlier demo: v = v_last + w * (v_last - v_prev), clipped to [0, upper]."""
    name = "damped_trend"

    def __init__(self, weight=0.5, upper=82):
        self.w, self.upper = weight, upper

    def predict(self, history):
        out = {}
        for s, h in history.items():
            if not h:
                continue
            v = h[-1] if len(h) == 1 else h[-1] + self.w * (h[-1] - h[-2])
            out[s] = max(0.0, min(self.upper, v))
        return out
