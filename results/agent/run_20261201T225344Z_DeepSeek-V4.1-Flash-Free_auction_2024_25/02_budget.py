import pandas as pd
import numpy as np
import scipy
print("scipy", scipy.__version__)
from scipy.optimize import milp, LinearConstraint, Bounds
print("milp available")

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")
quota = {"P": 3, "D": 8, "C": 8, "A": 6}

def max_squad_cost(df):
    return sum(df[df.role == r].nlargest(k, "qt_i")["qt_i"].sum() for r, k in quota.items())

print("\nMax legal squad cost (top-priced within role):")
for s, g in hist.groupby("season"):
    print(f"  {s}: {max_squad_cost(g)}  (n={len(g)})")
print(f"  2024_25 auction: {max_squad_cost(auc)}")

print("\nCheapest legal squad cost (for reference):")
def min_squad_cost(df):
    return sum(df[df.role == r].nsmallest(k, "qt_i")["qt_i"].sum() for r, k in quota.items())
for s, g in hist.groupby("season"):
    print(f"  {s}: {min_squad_cost(g)}")
print(f"  2024_25 auction: {min_squad_cost(auc)}")

print("\nNumber of players per role vs quota:")
for s, g in hist.groupby("season"):
    print(f"  {s}: " + ", ".join(f"{r}={len(g[g.role==r])}" for r in quota))
print("  2024_25: " + ", ".join(f"{r}={len(auc[auc.role==r])}" for r in quota))
