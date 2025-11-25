class RiskAssessor:
    def __init__(self, thresholds=None, weights=None):
        self.thresholds = thresholds or {"low": 0.25, "medium": 0.5, "high": 0.75}
        self.weights = weights or {"prob": 0.7, "anom": 0.3}
    def score(self, prob, anomaly=0.0):
        r = self.weights["prob"] * float(prob) + self.weights["anom"] * float(anomaly)
        return max(0.0, min(1.0, r)) * 100.0
    def level(self, prob):
        if prob < self.thresholds["low"]:
            return "Low"
        if prob < self.thresholds["medium"]:
            return "Medium"
        if prob < self.thresholds["high"]:
            return "High"
        return "Critical"
    def interval(self, prob):
        p = float(prob)
        return [max(0.0, p - 0.05), min(1.0, p + 0.05)]