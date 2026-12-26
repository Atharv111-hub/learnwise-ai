from src.preprocessing import prepare
from src.clustering import train
from src.recommendation import fit, evaluate
import joblib
from threadpoolctl import threadpool_limits

if __name__ == "__main__":
    with threadpool_limits(1):
        d = prepare()
        joblib.dump(train(), "models/segments.joblib")
        model = fit(d)
        joblib.dump(model, "models/content.joblib", compress=3)
        print(
            evaluate(d[d["sample"] == "Programming"], model).to_csv(
                "reports/benchmark.csv", index=False
            )
        )
