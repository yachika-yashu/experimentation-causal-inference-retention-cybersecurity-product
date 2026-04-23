import subprocess
import sys


SCRIPTS = [
    "src/simulate_product_telemetry.py",
    "src/extract_raw_data.py",
    "src/build_user_mart.py",
    "src/data_quality_checks.py",
    "src/score_churn_model.py",
    "src/build_reporting_tables.py",
]


def main():
    for script in SCRIPTS:
        print(f"\nRunning: {script}")
        subprocess.run([sys.executable, script], check=True)
    print("\nFull pipeline completed successfully.")


if __name__ == "__main__":
    main()
