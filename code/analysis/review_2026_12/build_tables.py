"""Reconstruct the review cohorts from archived run and hop records."""

from refine import build

if __name__ == "__main__":
    for cohort, pattern in [("r16", "t0v16-*"), ("r24", "t0v24a-*")]:
        build(pattern).to_csv(f"{cohort}.csv.gz", index=False)
